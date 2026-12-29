from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone
from datetime import datetime, timedelta
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.models import User
from utils.permissions import IsPatient, IsClinicOwner, IsAdminUser


def _starts_at(appt):
    return timezone.make_aware(datetime.combine(appt.appointment_date, appt.appointment_time))


def _serialize_appointment(appt):
    """Convert appointment model instance to dict for dashboard."""
    clinic = getattr(appt, 'clinic', None)
    dentist = getattr(appt, 'dentist', None)
    service = getattr(appt, 'service', None)

    clinic_name = clinic.name if clinic else None
    dentist_name = dentist.full_name if dentist else None
    service_name = service.name if service else None

    return {
        'id': appt.id,
        'clinic_name': clinic_name,
        'dentist_name': dentist_name,
        'scheduled_at': _starts_at(appt),
        'status': getattr(appt, 'status', ''),
        'service_name': service_name,
    }


class PatientDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        now = timezone.localtime()
        started = Q(appointment_date__lt=now.date()) | Q(appointment_date=now.date(), appointment_time__lt=now.time())

        data = {
            'upcoming_appointments': [],
            'recent_appointments': [],
            'saved_clinics': [],
            'total_appointments': 0,
            'pending_reviews': 0,
            'medical_history_count': 0,
        }

        try:
            from apps.appointments.models import Appointment
            appt_qs = Appointment.objects.filter(patient=user).select_related(
                'clinic', 'dentist__user', 'service'
            )

            upcoming = appt_qs.filter(status__in=['confirmed', 'pending']).exclude(started).order_by(
                'appointment_date', 'appointment_time')[:3]

            recent = appt_qs.filter(started).order_by('-appointment_date', '-appointment_time')[:5]

            data['upcoming_appointments'] = [_serialize_appointment(a) for a in upcoming]
            data['recent_appointments'] = [_serialize_appointment(a) for a in recent]
            data['total_appointments'] = appt_qs.count()
        except Exception:
            pass

        try:
            from apps.reviews.models import Review
            data['pending_reviews'] = Review.objects.filter(
                patient=user, is_approved=False
            ).count()
        except Exception:
            pass

        try:
            from apps.accounts.models import AuditLog
            data['medical_history_count'] = AuditLog.objects.filter(
                user=user, action='medical_record_added'
            ).count()
        except Exception:
            pass

        return Response({'success': True, 'data': data})


class ClinicDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # An owner may have several clinics: ?clinic=<slug> picks one, otherwise the first.
        from apps.clinics.models import Clinic
        clinics = Clinic.objects.filter(owner=user, is_active=True, deleted_at__isnull=True).order_by('created_at')
        if request.query_params.get('clinic'):
            clinics = clinics.filter(slug=request.query_params['clinic'])
        clinic = clinics.first()
        if clinic is None:
            return Response(
                {'success': False, 'error': 'No clinic associated with this account.'},
                status=403,
            )

        now = timezone.localtime()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        thirty_days_ago = now - timedelta(days=30)

        data = {
            'clinic': {'name': clinic.name, 'slug': clinic.slug},
            'today_appointments': 0,
            'pending_appointments': 0,
            'this_month_revenue': None,
            'total_patients': 0,
            'average_rating': None,
            'pending_reviews': 0,
            'recent_appointments': [],
            'revenue_chart_data': [],
            'appointment_stats_by_status': [],
        }

        try:
            from apps.appointments.models import Appointment
            clinic_appts = Appointment.objects.filter(clinic=clinic)

            data['today_appointments'] = clinic_appts.filter(
                appointment_date=timezone.localdate(),
            ).count()

            data['pending_appointments'] = clinic_appts.filter(status='pending').count()
            data['total_patients'] = clinic_appts.values('patient').distinct().count()

            # Appointment stats by status
            status_stats = (
                clinic_appts.values('status')
                .annotate(count=Count('id'))
                .order_by('status')
            )
            data['appointment_stats_by_status'] = list(status_stats)

            # Recent appointments
            recent = clinic_appts.select_related(
                'patient', 'dentist__user', 'service'
            ).order_by('-appointment_date', '-appointment_time')[:10]
            data['recent_appointments'] = [
                {**_serialize_appointment(a), 'patient_name': a.patient.full_name} for a in recent
            ]
        except Exception:
            pass

        try:
            from apps.payments.models import Payment
            month_revenue = Payment.objects.filter(
                clinic=clinic,
                payment_status='completed',
                created_at__gte=month_start,
            ).aggregate(total=Sum('amount'))['total']
            data['this_month_revenue'] = month_revenue

            # Daily revenue for last 30 days
            daily = (
                Payment.objects.filter(
                    clinic=clinic,
                    payment_status='completed',
                    created_at__gte=thirty_days_ago,
                )
                .annotate(date=TruncDate('created_at'))
                .values('date')
                .annotate(revenue=Sum('amount'))
                .order_by('date')
            )
            data['revenue_chart_data'] = [
                {'date': row['date'], 'revenue': row['revenue']} for row in daily
            ]
        except Exception:
            pass

        try:
            from apps.reviews.models import Review
            review_agg = Review.objects.filter(clinic=clinic, is_approved=True).aggregate(
                avg_rating=Avg('rating')
            )
            data['average_rating'] = (
                round(float(review_agg['avg_rating']), 1)
                if review_agg['avg_rating'] else None
            )
            data['pending_reviews'] = Review.objects.filter(
                clinic=clinic, is_approved=False
            ).count()
        except Exception:
            pass

        return Response({'success': True, 'data': data})


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_platform_admin:
            return Response({'success': False, 'error': 'Admin access required.'}, status=403)

        now = timezone.localtime()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        six_months_ago = now - timedelta(days=180)

        data = {
            'total_users': 0,
            'total_clinics': 0,
            'total_appointments': 0,
            'total_revenue': None,
            'pending_verifications': 0,
            'today_registrations': 0,
            'monthly_growth_data': [],
            'top_clinics': [],
            'recent_activities': [],
        }

        data['total_users'] = User.objects.filter(is_active=True).count()
        data['today_registrations'] = User.objects.filter(
            created_at__gte=today_start
        ).count()

        try:
            from apps.clinics.models import Clinic
            data['total_clinics'] = Clinic.objects.filter(is_active=True).count()
            data['pending_verifications'] = Clinic.objects.filter(
                is_active=True, is_verified=False
            ).count()
        except Exception:
            pass

        try:
            from apps.appointments.models import Appointment
            data['total_appointments'] = Appointment.objects.count()
        except Exception:
            pass

        try:
            from apps.payments.models import Payment
            revenue_agg = Payment.objects.filter(payment_status='completed').aggregate(
                total=Sum('amount')
            )
            data['total_revenue'] = revenue_agg['total']

            # Monthly growth - last 6 months
            monthly_revenue = (
                Payment.objects.filter(
                    payment_status='completed',
                    created_at__gte=six_months_ago,
                )
                .annotate(month=TruncMonth('created_at'))
                .values('month')
                .annotate(revenue=Sum('amount'))
                .order_by('month')
            )
            revenue_by_month = {r['month'].strftime('%Y-%m'): r['revenue'] for r in monthly_revenue}

            monthly_users = (
                User.objects.filter(created_at__gte=six_months_ago)
                .annotate(month=TruncMonth('created_at'))
                .values('month')
                .annotate(users=Count('id'))
                .order_by('month')
            )
            users_by_month = {r['month'].strftime('%Y-%m'): r['users'] for r in monthly_users}

            from apps.appointments.models import Appointment
            monthly_appts = (
                Appointment.objects.filter(created_at__gte=six_months_ago)
                .annotate(month=TruncMonth('created_at'))
                .values('month')
                .annotate(appointments=Count('id'))
                .order_by('month')
            )
            appts_by_month = {r['month'].strftime('%Y-%m'): r['appointments'] for r in monthly_appts}

            all_months = sorted(set(
                list(revenue_by_month.keys()) + list(users_by_month.keys()) + list(appts_by_month.keys())
            ))
            data['monthly_growth_data'] = [
                {
                    'month': m,
                    'users': users_by_month.get(m, 0),
                    'appointments': appts_by_month.get(m, 0),
                    'revenue': revenue_by_month.get(m),
                }
                for m in all_months
            ]

            # Top clinics by revenue
            from apps.clinics.models import Clinic
            top_clinic_ids = (
                Payment.objects.filter(payment_status='completed')
                .values('clinic')
                .annotate(total_revenue=Sum('amount'))
                .order_by('-total_revenue')[:10]
            )
            top_clinic_map = {str(r['clinic']): r['total_revenue'] for r in top_clinic_ids}
            clinic_ids = [r['clinic'] for r in top_clinic_ids if r['clinic']]
            clinics = Clinic.objects.filter(id__in=clinic_ids).annotate(
                total_appointments=Count('appointments')
            )
            top_clinics = []
            for c in clinics:
                top_clinics.append({
                    'id': c.id,
                    'name': c.name,
                    'city': getattr(c, 'city', None),
                    'total_revenue': top_clinic_map.get(str(c.id)),
                    'total_appointments': c.total_appointments,
                    'average_rating': float(getattr(c, 'average_rating', 0) or 0),
                })
            data['top_clinics'] = sorted(
                top_clinics, key=lambda x: x['total_revenue'] or 0, reverse=True
            )
        except Exception:
            pass

        try:
            from apps.accounts.models import AuditLog
            recent_logs = AuditLog.objects.select_related('user').order_by('-created_at')[:20]
            data['recent_activities'] = [
                {
                    'user': log.user.full_name if log.user else 'System',
                    'action': log.action,
                    'resource_type': log.resource_type,
                    'resource_id': log.resource_id,
                    'created_at': log.created_at.isoformat(),
                }
                for log in recent_logs
            ]
        except Exception:
            pass

        return Response({'success': True, 'data': data})
