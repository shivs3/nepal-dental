from datetime import datetime, timedelta
from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_appointment_reminders(self, minutes_before: int = 60):
    """
    Query appointments due for reminder and send email/SMS notifications.
    minutes_before: 60 for 1-hour reminder, 1440 for 24-hour reminder.
    """
    from apps.appointments.models import Appointment

    # Appointment dates and times are stored as clinic wall-clock time. The job runs every half
    # hour and looks back an hour, so one missed run loses nothing; the flag stops repeats.
    latest = timezone.localtime() + timedelta(minutes=minutes_before)
    earliest = latest - timedelta(hours=1)

    is_24h = minutes_before == 1440
    reminder_field = 'reminder_sent_24h' if is_24h else 'reminder_sent_1h'
    appointments = Appointment.objects.filter(
        appointment_date__range=(earliest.date(), latest.date()),
        status__in=['confirmed', 'pending'],
        **{reminder_field: False},
    ).select_related('patient', 'dentist', 'clinic')

    sent_count = 0
    for appointment in appointments:
        try:
            starts = timezone.make_aware(datetime.combine(appointment.appointment_date, appointment.appointment_time))
            if not earliest < starts <= latest:
                continue

            dentist_name = appointment.dentist.full_name
            label = '24 hours' if is_24h else '1 hour'

            subject = f'NepalDental Reminder: Appointment in {label}'
            message = (
                f'Dear {appointment.patient.first_name},\n\n'
                f'This is a reminder that you have a dental appointment in about {label}.\n'
                f'{"" if appointment.status == "confirmed" else "The clinic has not confirmed it yet: please call before you travel."}\n'
                f'Details:\n'
                f'  Booking Ref: {appointment.booking_reference}\n'
                f'  Dentist: Dr. {dentist_name}\n'
                f'  Clinic: {appointment.clinic.name}\n'
                f'  Date: {appointment.appointment_date}\n'
                f'  Time: {appointment.appointment_time.strftime("%I:%M %p")}\n\n'
                f'Please arrive 10 minutes early.\n\n'
                f'NepalDental — Your Smile, Our Priority'
            )

            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [appointment.patient.email],
                fail_silently=False,
            )

            # Update reminder flag
            if is_24h:
                appointment.reminder_sent_24h = True
                appointment.save(update_fields=['reminder_sent_24h'])
            else:
                appointment.reminder_sent_1h = True
                appointment.save(update_fields=['reminder_sent_1h'])

            sent_count += 1
            logger.info(f'Reminder sent for appointment {appointment.booking_reference}')
        except Exception as exc:
            logger.error(f'Failed to send reminder for {appointment.id}: {exc}')

    return f'Sent {sent_count} reminders (minutes_before={minutes_before})'


@shared_task(bind=True, max_retries=3)
def send_appointment_confirmation(self, appointment_id: str):
    """Send confirmation email after booking."""
    from apps.appointments.models import Appointment

    try:
        appointment = Appointment.objects.select_related(
            'patient', 'dentist', 'dentist__user', 'clinic', 'service'
        ).get(id=appointment_id)
    except Appointment.DoesNotExist:
        logger.error(f'Appointment {appointment_id} not found')
        return

    try:
        dentist_name = appointment.dentist.full_name
        service_name = appointment.service.name if appointment.service else 'General Consultation'

        confirmed = appointment.status == 'confirmed'
        subject = f'NepalDental: Appointment {"confirmed" if confirmed else "booking received"} — Ref #{appointment.booking_reference}'
        opening = (
            'Your dental appointment is confirmed.' if confirmed else
            'We have received your booking. It is not confirmed until the clinic confirms it.'
        )
        message = (
            f'Dear {appointment.patient.first_name},\n\n'
            f'{opening}\n\n'
            f'Appointment Details:\n'
            f'  Booking Reference: {appointment.booking_reference}\n'
            f'  Dentist: Dr. {dentist_name}\n'
            f'  Clinic: {appointment.clinic.name}\n'
            f'  Service: {service_name}\n'
            f'  Date: {appointment.appointment_date}\n'
            f'  Time: {appointment.appointment_time.strftime("%I:%M %p")} — {appointment.end_time.strftime("%I:%M %p")}\n'
            f'  Amount: NPR {appointment.amount}\n\n'
            f'Please keep this reference number for your records.\n'
            f'To cancel or reschedule, visit nepaldental.com or call your clinic.\n\n'
            f'NepalDental — Your Smile, Our Priority'
        )

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )
        logger.info(f'Confirmation sent for {appointment.booking_reference}')
    except Exception as exc:
        logger.error(f'Failed to send confirmation for {appointment_id}: {exc}')
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def send_cancellation_notification(self, appointment_id: str):
    """Send cancellation email to patient and clinic."""
    from apps.appointments.models import Appointment

    try:
        appointment = Appointment.objects.select_related(
            'patient', 'dentist', 'dentist__user', 'clinic', 'cancelled_by'
        ).get(id=appointment_id)
    except Appointment.DoesNotExist:
        logger.error(f'Appointment {appointment_id} not found')
        return

    try:
        subject = f'NepalDental: Appointment Cancelled — Ref #{appointment.booking_reference}'
        message = (
            f'Dear {appointment.patient.first_name},\n\n'
            f'Your appointment has been cancelled.\n\n'
            f'Booking Reference: {appointment.booking_reference}\n'
            f'Date: {appointment.appointment_date}\n'
            f'Time: {appointment.appointment_time.strftime("%I:%M %p")}\n'
        )
        if appointment.cancellation_reason:
            message += f'Reason: {appointment.cancellation_reason}\n'
        message += '\nIf you have questions, please contact your clinic.\n\nNepalDental'

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )
        logger.info(f'Cancellation notification sent for {appointment.booking_reference}')
    except Exception as exc:
        logger.error(f'Failed to send cancellation notification: {exc}')
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True)
def generate_appointment_slots(self, dentist_id: str, target_date: str):
    """
    Auto-generate 30-minute slots for a dentist on a given date
    based on their availability schedule.
    """
    from apps.appointments.models import AppointmentSlot

    try:
        from apps.dentists.models import Dentist
        dentist = Dentist.objects.get(id=dentist_id)
    except Exception as exc:
        logger.error(f'Dentist {dentist_id} not found: {exc}')
        return

    try:
        slot_date = datetime.strptime(target_date, '%Y-%m-%d').date()
    except ValueError:
        logger.error(f'Invalid date format: {target_date}')
        return

    # Determine day of week (0=Monday ... 6=Sunday)
    day_of_week = slot_date.weekday()
    day_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    day_name = day_names[day_of_week]

    # Try to get availability from dentist model if it has schedule field
    work_start = datetime.strptime('09:00', '%H:%M').time()
    work_end = datetime.strptime('17:00', '%H:%M').time()

    if hasattr(dentist, 'availability_schedule'):
        schedule = dentist.availability_schedule or {}
        day_schedule = schedule.get(day_name, {})
        if not day_schedule.get('is_working', True):
            logger.info(f'Dentist {dentist_id} is not working on {day_name}')
            return
        if day_schedule.get('start'):
            work_start = datetime.strptime(day_schedule['start'], '%H:%M').time()
        if day_schedule.get('end'):
            work_end = datetime.strptime(day_schedule['end'], '%H:%M').time()

    # Generate 30-minute slots
    slot_duration = timedelta(minutes=30)
    current = datetime.combine(slot_date, work_start)
    end = datetime.combine(slot_date, work_end)

    created = 0
    while current + slot_duration <= end:
        slot_end = current + slot_duration
        _, was_created = AppointmentSlot.objects.get_or_create(
            dentist=dentist,
            date=slot_date,
            start_time=current.time(),
            defaults={
                'end_time': slot_end.time(),
                'is_booked': False,
                'is_blocked': False,
            },
        )
        if was_created:
            created += 1
        current += slot_duration

    logger.info(f'Generated {created} slots for dentist {dentist_id} on {target_date}')
    return f'Created {created} slots'
