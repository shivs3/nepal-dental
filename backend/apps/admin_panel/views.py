import logging
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from utils.permissions import IsAdminUser
from apps.accounts.models import User
from apps.clinics.models import Clinic
from apps.appointments.models import Appointment
from apps.payments.models import Payment
from apps.reviews.models import Review
from apps.clinics.tasks import send_clinic_verification_email
from .models import SystemSetting
from .serializers import (
    AdminUserSerializer, AdminUserUpdateSerializer,
    AdminClinicSerializer, AdminReviewSerializer, SystemSettingSerializer,
)

logger = logging.getLogger(__name__)


class AdminUserManagementViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    serializer_class = AdminUserSerializer
    filterset_fields = ['role', 'is_active', 'is_verified']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering_fields = ['created_at', 'email', 'role']
    ordering = ['-created_at']

    def get_queryset(self):
        return User.objects.all()

    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return AdminUserUpdateSerializer
        return AdminUserSerializer

    @action(detail=True, methods=['post'], url_path='ban')
    def ban_user(self, request, pk=None):
        user = self.get_object()
        if user.is_staff or user.is_platform_admin:
            return Response({'success': False, 'message': 'Cannot ban staff users.'}, status=400)
        user.is_active = False
        user.save(update_fields=['is_active'])
        return Response({'success': True, 'message': f'{user.email} has been banned.'})

    @action(detail=True, methods=['post'], url_path='unban')
    def unban_user(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save(update_fields=['is_active'])
        return Response({'success': True, 'message': f'{user.email} has been unbanned.'})


class AdminClinicManagementViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    serializer_class = AdminClinicSerializer
    filterset_fields = ['verification_status', 'is_verified', 'is_active', 'city']
    search_fields = ['name', 'city', 'owner__email']
    ordering = ['-created_at']

    def get_queryset(self):
        return Clinic.objects.select_related('owner').all()

    @action(detail=True, methods=['post'], url_path='verify')
    def verify_clinic(self, request, pk=None):
        clinic = self.get_object()
        clinic.verification_status = 'verified'
        clinic._changed_by = request.user
        clinic.is_verified = True
        clinic.save(update_fields=['verification_status', 'is_verified'])
        send_clinic_verification_email.delay(str(clinic.id), 'verified')
        return Response({'success': True, 'message': f'{clinic.name} verified.'})

    @action(detail=True, methods=['post'], url_path='reject')
    def reject_clinic(self, request, pk=None):
        clinic = self.get_object()
        reason = request.data.get('reason', '')
        clinic.verification_status = 'rejected'
        clinic._changed_by, clinic._verification_note = request.user, reason
        clinic.is_verified = False
        clinic.save(update_fields=['verification_status', 'is_verified'])
        send_clinic_verification_email.delay(str(clinic.id), 'rejected')
        return Response({'success': True, 'message': f'{clinic.name} rejected.'})

    @action(detail=True, methods=['post'], url_path='feature')
    def feature_clinic(self, request, pk=None):
        clinic = self.get_object()
        clinic.is_featured = not clinic.is_featured
        clinic.save(update_fields=['is_featured', 'updated_at'])
        state = 'featured' if clinic.is_featured else 'no longer featured'
        return Response({'success': True, 'message': f'{clinic.name} is {state}.'})


class AdminAnalyticsView(viewsets.ViewSet):
    permission_classes = [IsAdminUser]

    def list(self, request):
        now = timezone.now()
        thirty_days_ago = now - timedelta(days=30)

        total_users = User.objects.count()
        total_clinics = Clinic.objects.filter(is_verified=True).count()
        total_appointments = Appointment.objects.count()
        total_revenue = Payment.objects.filter(
            payment_status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0

        today_registrations = User.objects.filter(
            created_at__date=now.date()
        ).count()

        pending_verifications = Clinic.objects.filter(
            verification_status='pending'
        ).count()

        monthly_data = []
        for i in range(30):
            day = (now - timedelta(days=29 - i)).date()
            revenue = Payment.objects.filter(
                payment_status='completed', paid_at__date=day
            ).aggregate(total=Sum('amount'))['total'] or 0
            bookings = Appointment.objects.filter(appointment_date=day).count()
            monthly_data.append({
                'date': str(day),
                'revenue': float(revenue),
                'bookings': bookings,
            })

        top_clinics = (
            Clinic.objects.filter(is_verified=True)
            .annotate(
                month_revenue=Sum(
                    'appointments__payment__amount',
                    filter=Q(appointments__payment__payment_status='completed',
                             appointments__appointment_date__gte=thirty_days_ago.date()),
                )
            )
            .order_by('-month_revenue')[:10]
            .values('id', 'name', 'city', 'average_rating', 'month_revenue')
        )

        return Response({
            'success': True,
            'data': {
                'total_users': total_users,
                'total_clinics': total_clinics,
                'total_appointments': total_appointments,
                'total_revenue': float(total_revenue),
                'today_registrations': today_registrations,
                'pending_verifications': pending_verifications,
                'monthly_data': monthly_data,
                'top_clinics': list(top_clinics),
            },
        })


class AdminReviewModerationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    serializer_class = AdminReviewSerializer
    filterset_fields = ['is_approved', 'rating']
    ordering = ['-created_at']

    def get_queryset(self):
        return Review.objects.select_related('patient', 'clinic').all()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        review = self.get_object()
        review.is_approved = True
        review.save(update_fields=['is_approved'])
        return Response({'success': True, 'message': 'Review approved.'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        review = self.get_object()
        review.is_approved = False
        review.save(update_fields=['is_approved'])
        return Response({'success': True, 'message': 'Review rejected.'})


class AdminSystemSettingsView(viewsets.ViewSet):
    permission_classes = [IsAdminUser]

    def list(self, request):
        settings = SystemSetting.objects.all()
        serializer = SystemSettingSerializer(settings, many=True)
        return Response({'success': True, 'data': serializer.data})

    def create(self, request):
        serializer = SystemSettingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        key = serializer.validated_data['key']
        value = serializer.validated_data['value']
        SystemSetting.set(key, value, user=request.user,
                          description=serializer.validated_data.get('description', ''))
        return Response({'success': True, 'message': 'Setting saved.'})
