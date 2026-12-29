from datetime import datetime, timedelta
from django.utils import timezone
from rest_framework import serializers
from apps.accounts.models import User
from .models import Appointment, AppointmentSlot, WaitlistEntry


class PatientBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'full_name', 'phone', 'email']

    def get_full_name(self, obj):
        return obj.full_name


class DentistBriefSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    full_name = serializers.SerializerMethodField()
    specialization = serializers.CharField(source='specialization', default='')

    def get_full_name(self, obj):
        return obj.full_name


class ClinicBriefSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    address = serializers.CharField(default='')


class ServiceBriefSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)


class AppointmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = [
            'dentist', 'clinic', 'service',
            'appointment_date', 'appointment_time', 'duration_minutes',
            'notes', 'chief_complaint', 'is_emergency',
        ]

    def validate(self, data):
        dentist = data.get('dentist')
        clinic, service = data.get('clinic'), data.get('service')
        if not (clinic.is_public and clinic.owner_id and clinic.accepts_online_requests):
            raise serializers.ValidationError(
                'This clinic does not take online bookings here. Send it an appointment request instead.'
            )
        if dentist.clinic_id != clinic.pk:
            raise serializers.ValidationError('This dentist does not work at the chosen clinic.')
        if service and service.clinic_id != clinic.pk:
            raise serializers.ValidationError('This service is not offered by the chosen clinic.')
        # The price comes from the clinic's own service, never from the visitor.
        data['amount'] = (service.price_min if service else None) or 0
        appointment_date = data.get('appointment_date')
        appointment_time = data.get('appointment_time')
        duration = data.get('duration_minutes', 30)

        if appointment_date < timezone.localdate():
            raise serializers.ValidationError('Appointment date cannot be in the past.')

        # Calculate end time
        start_dt = datetime.combine(appointment_date, appointment_time)
        end_dt = start_dt + timedelta(minutes=duration)
        data['end_time'] = end_dt.time()

        # Check for conflicting appointments
        conflicts = Appointment.objects.filter(
            dentist=dentist,
            appointment_date=appointment_date,
            status__in=['pending', 'confirmed', 'in_progress'],
        ).exclude(
            end_time__lte=appointment_time,
        ).exclude(
            appointment_time__gte=end_dt.time(),
        )
        if conflicts.exists():
            raise serializers.ValidationError(
                'The dentist already has an appointment during this time slot.'
            )

        # Check slot availability if slots are generated
        slot = AppointmentSlot.objects.filter(
            dentist=dentist,
            date=appointment_date,
            start_time=appointment_time,
            is_booked=False,
            is_blocked=False,
        ).first()
        if AppointmentSlot.objects.filter(dentist=dentist, date=appointment_date).exists() and not slot:
            raise serializers.ValidationError(
                'This time slot is not available. Please choose another time.'
            )

        data['_slot'] = slot
        return data

    def create(self, validated_data):
        slot = validated_data.pop('_slot', None)
        request = self.context.get('request')
        validated_data['patient'] = request.user

        appointment = Appointment.objects.create(**validated_data)

        if slot:
            slot.is_booked = True
            slot.appointment = appointment
            slot.save(update_fields=['is_booked', 'appointment'])

        return appointment


class AppointmentListSerializer(serializers.ModelSerializer):
    patient = PatientBriefSerializer(read_only=True)
    dentist_name = serializers.SerializerMethodField()
    clinic_name = serializers.SerializerMethodField()
    service_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_display = serializers.CharField(
        source='get_payment_status_display', read_only=True
    )

    class Meta:
        model = Appointment
        fields = [
            'id', 'booking_reference', 'patient', 'dentist_name', 'clinic_name',
            'service_name', 'appointment_date', 'appointment_time', 'end_time',
            'duration_minutes', 'status', 'status_display', 'is_emergency',
            'amount', 'payment_status', 'payment_status_display', 'created_at',
        ]

    def get_dentist_name(self, obj):
        if obj.dentist and hasattr(obj.dentist, 'user'):
            return obj.dentist.full_name
        return str(obj.dentist)

    def get_clinic_name(self, obj):
        return obj.clinic.name if obj.clinic else ''

    def get_service_name(self, obj):
        return obj.service.name if obj.service else ''


class AppointmentDetailSerializer(serializers.ModelSerializer):
    patient = PatientBriefSerializer(read_only=True)
    dentist_name = serializers.SerializerMethodField()
    dentist_id = serializers.UUIDField(source='dentist.id', read_only=True)
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    clinic_address = serializers.SerializerMethodField()
    service_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_display = serializers.CharField(
        source='get_payment_status_display', read_only=True
    )
    cancelled_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            'id', 'booking_reference', 'patient', 'dentist_id', 'dentist_name',
            'clinic_name', 'clinic_address', 'service_name',
            'appointment_date', 'appointment_time', 'end_time', 'duration_minutes',
            'status', 'status_display', 'notes', 'dentist_notes', 'chief_complaint',
            'cancellation_reason', 'cancelled_by_name', 'cancelled_at',
            'reminder_sent_24h', 'reminder_sent_1h', 'is_emergency',
            'amount', 'payment_status', 'payment_status_display',
            'created_at', 'updated_at',
        ]

    def get_dentist_name(self, obj):
        if obj.dentist and hasattr(obj.dentist, 'user'):
            return obj.dentist.full_name
        return str(obj.dentist)

    def get_clinic_address(self, obj):
        if obj.clinic:
            return obj.clinic.address or obj.clinic.city or ''
        return ''

    def get_service_name(self, obj):
        return obj.service.name if obj.service else ''

    def get_cancelled_by_name(self, obj):
        if obj.cancelled_by:
            return obj.cancelled_by.full_name
        return None


class AppointmentUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = ['status', 'dentist_notes', 'payment_status', 'amount']

    def validate(self, data):
        request = self.context.get('request')
        if request and request.user.role == 'patient' and not request.user.is_platform_admin and set(data) - {'status'}:
            raise serializers.ValidationError('Patients can only cancel appointments.')
        return data

    def validate_status(self, value):
        allowed = ['confirmed', 'in_progress', 'completed', 'no_show']
        request = self.context.get('request')
        if request and request.user.role == 'patient' and value not in ['cancelled']:
            raise serializers.ValidationError('Patients can only cancel appointments.')
        return value


class SlotAvailabilitySerializer(serializers.Serializer):
    dentist_id = serializers.UUIDField()
    date = serializers.DateField()

    def validate_date(self, value):
        if value < timezone.now().date():
            raise serializers.ValidationError('Date cannot be in the past.')
        return value


class AppointmentSlotSerializer(serializers.ModelSerializer):
    is_available = serializers.BooleanField(read_only=True)

    class Meta:
        model = AppointmentSlot
        fields = ['id', 'date', 'start_time', 'end_time', 'is_booked', 'is_blocked', 'is_available']


class WaitlistSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    dentist_name = serializers.SerializerMethodField()

    class Meta:
        model = WaitlistEntry
        fields = [
            'id', 'patient', 'patient_name', 'clinic', 'clinic_name',
            'dentist', 'dentist_name', 'preferred_date',
            'preferred_time_start', 'preferred_time_end', 'is_notified', 'created_at',
        ]
        read_only_fields = ['patient', 'is_notified', 'created_at']

    def get_patient_name(self, obj):
        return obj.patient.full_name if obj.patient else ''

    def get_dentist_name(self, obj):
        if obj.dentist and hasattr(obj.dentist, 'user'):
            return obj.dentist.full_name
        return ''

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['patient'] = request.user
        return super().create(validated_data)


class AppointmentCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default='')


class AppointmentRescheduleSerializer(serializers.Serializer):
    appointment_date = serializers.DateField()
    appointment_time = serializers.TimeField()
    duration_minutes = serializers.IntegerField(default=30)

    def validate_appointment_date(self, value):
        if value < timezone.now().date():
            raise serializers.ValidationError('Date cannot be in the past.')
        return value
