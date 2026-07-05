import uuid
import random
import string
from django.db import models
from django.utils import timezone
from utils.models import TimestampedModel


def generate_booking_reference():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


class Appointment(TimestampedModel):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('partial', 'Partial'),
        ('refunded', 'Refunded'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='appointments_as_patient',
        limit_choices_to={'role': 'patient'},
    )
    dentist = models.ForeignKey(
        'dentists.Dentist',
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    clinic = models.ForeignKey(
        'clinics.Clinic',
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    service = models.ForeignKey(
        'clinics.ClinicService',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
    )
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    end_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(default=30)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    booking_reference = models.CharField(max_length=8, unique=True, blank=True)
    notes = models.TextField(blank=True, help_text='Patient notes')
    dentist_notes = models.TextField(blank=True)
    chief_complaint = models.TextField(blank=True)
    cancellation_reason = models.TextField(blank=True)
    cancelled_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_appointments',
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_24h = models.BooleanField(default=False)
    reminder_sent_1h = models.BooleanField(default=False)
    is_emergency = models.BooleanField(default=False)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending'
    )

    class Meta:
        db_table = 'appointments_appointments'
        ordering = ['-appointment_date', '-appointment_time']
        indexes = [
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['dentist', 'appointment_date']),
            models.Index(fields=['clinic', 'appointment_date']),
            models.Index(fields=['booking_reference']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'{self.booking_reference} - {self.patient} with Dr. {self.dentist}'

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            ref = generate_booking_reference()
            while Appointment.objects.filter(booking_reference=ref).exists():
                ref = generate_booking_reference()
            self.booking_reference = ref
        super().save(*args, **kwargs)

    def cancel(self, cancelled_by, reason=''):
        self.status = 'cancelled'
        self.cancelled_by = cancelled_by
        self.cancellation_reason = reason
        self.cancelled_at = timezone.now()
        self.save(update_fields=['status', 'cancelled_by', 'cancellation_reason', 'cancelled_at'])

    @property
    def is_upcoming(self):
        from datetime import datetime
        appt_dt = datetime.combine(self.appointment_date, self.appointment_time)
        now_naive = timezone.now().replace(tzinfo=None)
        return appt_dt > now_naive

    @property
    def can_cancel(self):
        return self.status in ('pending', 'confirmed')


class AppointmentSlot(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dentist = models.ForeignKey(
        'dentists.Dentist',
        on_delete=models.CASCADE,
        related_name='slots',
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='slots',
    )
    is_blocked = models.BooleanField(default=False)

    class Meta:
        db_table = 'appointments_slots'
        ordering = ['date', 'start_time']
        indexes = [
            models.Index(fields=['dentist', 'date']),
            models.Index(fields=['is_booked', 'is_blocked']),
        ]

    def __str__(self):
        return f'{self.dentist} - {self.date} {self.start_time}'

    @property
    def is_available(self):
        return not self.is_booked and not self.is_blocked


class WaitlistEntry(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='waitlist_entries',
        limit_choices_to={'role': 'patient'},
    )
    clinic = models.ForeignKey(
        'clinics.Clinic',
        on_delete=models.CASCADE,
        related_name='waitlist_entries',
    )
    dentist = models.ForeignKey(
        'dentists.Dentist',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='waitlist_entries',
    )
    preferred_date = models.DateField()
    preferred_time_start = models.TimeField()
    preferred_time_end = models.TimeField()
    is_notified = models.BooleanField(default=False)

    class Meta:
        db_table = 'appointments_waitlist'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['patient', 'clinic']),
            models.Index(fields=['is_notified']),
        ]

    def __str__(self):
        return f'Waitlist: {self.patient} at {self.clinic} on {self.preferred_date}'
