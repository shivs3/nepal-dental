import logging
from datetime import datetime, timedelta
from uuid import UUID

from django.db import transaction
from django.utils import timezone
from django.db.models import Q
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from utils.permissions import IsPatient, IsClinicOwner, IsAdminUser, IsDentist
from apps.dentists.models import Dentist
from .models import Appointment, AppointmentSlot, WaitlistEntry
from .serializers import (
    AppointmentCreateSerializer,
    AppointmentListSerializer,
    AppointmentDetailSerializer,
    AppointmentUpdateSerializer,
    AppointmentSlotSerializer,
    WaitlistSerializer,
    AppointmentCancelSerializer,
    AppointmentRescheduleSerializer,
    SlotAvailabilitySerializer,
)

logger = logging.getLogger(__name__)


def is_uuid(value):
    try:
        return bool(UUID(value))
    except ValueError:
        return False


class AppointmentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        qs = Appointment.objects.select_related(
            'patient', 'dentist', 'dentist__user', 'clinic', 'service', 'cancelled_by'
        )
        if user.is_platform_admin:
            return qs.all()
        if user.role == 'clinic_owner':
            return qs.filter(clinic__owner=user)
        if user.role == 'dentist':
            return qs.filter(dentist__user=user)
        # patient
        return qs.filter(patient=user)

    def get_serializer_class(self):
        if self.action == 'create':
            return AppointmentCreateSerializer
        if self.action in ['update', 'partial_update']:
            return AppointmentUpdateSerializer
        if self.action == 'retrieve':
            return AppointmentDetailSerializer
        return AppointmentListSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsPatient()]
        if self.action in ['clinic_appointments']:
            return [IsAuthenticated(), IsClinicOwner()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        with transaction.atomic():
            # One booking per dentist at a time, so two people cannot take the same slot.
            dentist = request.data.get('dentist')
            if isinstance(dentist, str) and is_uuid(dentist):
                Dentist.objects.select_for_update().filter(pk=dentist).first()
            serializer = self.get_serializer(data=request.data, context={'request': request})
            serializer.is_valid(raise_exception=True)
            appointment = serializer.save()

        # Trigger confirmation task asynchronously
        self.email_patient(appointment)

        detail = AppointmentDetailSerializer(appointment, context={'request': request})
        return Response(
            {'success': True, 'data': detail.data, 'message': 'Request sent. It is not confirmed until the clinic accepts it.'},
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = AppointmentDetailSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        # Filters
        appt_status = request.query_params.get('status')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        dentist_id = request.query_params.get('dentist_id')
        clinic_id = request.query_params.get('clinic_id')

        if appt_status:
            queryset = queryset.filter(status=appt_status)
        if date_from:
            queryset = queryset.filter(appointment_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(appointment_date__lte=date_to)
        if dentist_id:
            queryset = queryset.filter(dentist_id=dentist_id)
        if clinic_id:
            queryset = queryset.filter(clinic_id=clinic_id)

        serializer = AppointmentListSerializer(queryset, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data, 'count': queryset.count()})

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = AppointmentUpdateSerializer(
            instance, data=request.data, partial=True, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        was_confirmed = instance.status == 'confirmed'
        appointment = serializer.save()
        if appointment.status == 'confirmed' and not was_confirmed:
            self.email_patient(appointment)
        detail = AppointmentDetailSerializer(appointment, context={'request': request})
        return Response({'success': True, 'data': detail.data})

    @staticmethod
    def email_patient(appointment):
        try:
            from .tasks import send_appointment_confirmation
            send_appointment_confirmation.delay(str(appointment.id))
        except Exception:  # The booking stands even when the job queue is down.
            logger.exception('Could not queue the booking email')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance.can_cancel:
            return Response(
                {'success': False, 'message': 'This appointment cannot be cancelled.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.cancel(cancelled_by=request.user, reason='Cancelled by user')
        AppointmentSlot.objects.filter(appointment=instance).update(is_booked=False, appointment=None)
        return Response({'success': True, 'message': 'Appointment cancelled successfully.'})

    @action(detail=False, methods=['get'], url_path='available-slots')
    def get_available_slots(self, request):
        serializer = SlotAvailabilitySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        dentist_id = serializer.validated_data['dentist_id']
        date = serializer.validated_data['date']

        slots = AppointmentSlot.objects.filter(
            dentist_id=dentist_id,
            date=date,
            is_booked=False,
            is_blocked=False,
        ).order_by('start_time')

        # If no slots exist yet, auto-generate them
        if not slots.exists():
            try:
                from .tasks import generate_appointment_slots
                generate_appointment_slots(str(dentist_id), str(date))
                slots = AppointmentSlot.objects.filter(
                    dentist_id=dentist_id,
                    date=date,
                    is_booked=False,
                    is_blocked=False,
                ).order_by('start_time')
            except Exception:
                pass

        slot_data = AppointmentSlotSerializer(slots, many=True).data
        return Response({'success': True, 'data': slot_data, 'count': slots.count()})

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        if not appointment.can_cancel:
            return Response(
                {'success': False, 'message': 'This appointment cannot be cancelled.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = AppointmentCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get('reason', '')
        appointment.cancel(cancelled_by=request.user, reason=reason)

        # Free up the slot
        AppointmentSlot.objects.filter(appointment=appointment).update(
            is_booked=False, appointment=None
        )

        try:
            from .tasks import send_cancellation_notification
            send_cancellation_notification.delay(str(appointment.id))
        except Exception:
            pass

        return Response({'success': True, 'message': 'Appointment cancelled successfully.'})

    @action(detail=True, methods=['post'], url_path='reschedule')
    def reschedule(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status not in ('pending', 'confirmed'):
            return Response(
                {'success': False, 'message': 'Only pending or confirmed appointments can be rescheduled.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AppointmentRescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_date = serializer.validated_data['appointment_date']
        new_time = serializer.validated_data['appointment_time']
        duration = serializer.validated_data.get('duration_minutes', appointment.duration_minutes)

        # Check for conflicts
        end_dt = datetime.combine(new_date, new_time) + timedelta(minutes=duration)
        conflicts = Appointment.objects.filter(
            dentist=appointment.dentist,
            appointment_date=new_date,
            status__in=['pending', 'confirmed', 'in_progress'],
        ).exclude(pk=appointment.pk).exclude(
            end_time__lte=new_time,
        ).exclude(
            appointment_time__gte=end_dt.time(),
        )
        if conflicts.exists():
            return Response(
                {'success': False, 'message': 'The dentist is not available at this time.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Free old slot
        AppointmentSlot.objects.filter(appointment=appointment).update(
            is_booked=False, appointment=None
        )

        appointment.appointment_date = new_date
        appointment.appointment_time = new_time
        appointment.end_time = end_dt.time()
        appointment.duration_minutes = duration
        # A new time chosen by the patient still needs the clinic's agreement.
        appointment.status = 'pending' if request.user == appointment.patient else 'confirmed'
        appointment.reminder_sent_24h = appointment.reminder_sent_1h = False
        appointment.save(update_fields=[
            'appointment_date', 'appointment_time', 'end_time', 'duration_minutes', 'status',
            'reminder_sent_24h', 'reminder_sent_1h',
        ])
        self.email_patient(appointment)

        # Reserve new slot if it exists
        new_slot = AppointmentSlot.objects.filter(
            dentist=appointment.dentist,
            date=new_date,
            start_time=new_time,
            is_booked=False,
        ).first()
        if new_slot:
            new_slot.is_booked = True
            new_slot.appointment = appointment
            new_slot.save(update_fields=['is_booked', 'appointment'])

        detail = AppointmentDetailSerializer(appointment, context={'request': request})
        return Response({'success': True, 'data': detail.data, 'message': 'Appointment rescheduled.'})

    @action(detail=False, methods=['get'], url_path='my-appointments')
    def my_appointments(self, request):
        if request.user.role != 'patient':
            return Response(
                {'success': False, 'message': 'Only patients can access this endpoint.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        queryset = Appointment.objects.filter(patient=request.user).select_related(
            'dentist', 'dentist__user', 'clinic', 'service'
        ).order_by('-appointment_date', '-appointment_time', 'pk')
        appt_status = request.query_params.get('status')
        if appt_status:
            queryset = queryset.filter(status=appt_status)
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(
            AppointmentListSerializer(page, many=True, context={'request': request}).data)

    @action(detail=False, methods=['get'], url_path='clinic-appointments')
    def clinic_appointments(self, request):
        if request.user.role not in ('clinic_owner', 'admin'):
            return Response(
                {'success': False, 'message': 'Access denied.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        queryset = Appointment.objects.filter(clinic__owner=request.user).select_related(
            'patient', 'dentist', 'dentist__user', 'clinic', 'service'
        )
        date_filter = request.query_params.get('date')
        appt_status = request.query_params.get('status')
        if date_filter:
            queryset = queryset.filter(appointment_date=date_filter)
        if appt_status:
            queryset = queryset.filter(status=appt_status)
        queryset = queryset.order_by('appointment_date', 'appointment_time')
        serializer = AppointmentListSerializer(queryset, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data, 'count': queryset.count()})


class WaitlistViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = WaitlistSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if user.is_platform_admin:
            return WaitlistEntry.objects.select_related('patient', 'clinic', 'dentist').all()
        if user.role == 'clinic_owner':
            return WaitlistEntry.objects.filter(clinic__owner=user).select_related(
                'patient', 'clinic', 'dentist'
            )
        return WaitlistEntry.objects.filter(patient=user).select_related('clinic', 'dentist')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        entry = serializer.save()
        return Response(
            {'success': True, 'data': self.get_serializer(entry).data, 'message': 'Added to waitlist.'},
            status=status.HTTP_201_CREATED,
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response({'success': True, 'data': serializer.data})

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response({'success': True, 'message': 'Removed from waitlist.'})
