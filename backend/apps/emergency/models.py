import uuid
from django.db import models
from django.utils import timezone
from utils.models import TimestampedModel
from apps.accounts.models import User


class EmergencyRequest(TimestampedModel):
    URGENCY_CHOICES = [
        ('critical', 'Critical'),
        ('high', 'High'),
        ('medium', 'Medium'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='emergency_requests',
    )
    patient_name = models.CharField(max_length=200)
    patient_phone = models.CharField(max_length=20)
    description = models.TextField()
    location_text = models.CharField(max_length=500, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    urgency_level = models.CharField(max_length=10, choices=URGENCY_CHOICES, default='high')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    assigned_clinic = models.ForeignKey(
        'clinics.Clinic', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='assigned_emergencies',
    )
    assigned_dentist = models.ForeignKey(
        'dentists.Dentist', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='assigned_emergencies',
    )
    resolution_notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'emergency_requests'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'urgency_level']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'Emergency [{self.urgency_level}] - {self.patient_name} ({self.status})'

    def resolve(self, notes=''):
        self.status = 'resolved'
        self.resolution_notes = notes
        self.resolved_at = timezone.now()
        self.save(update_fields=['status', 'resolution_notes', 'resolved_at'])


class EmergencyClinic(models.Model):
    clinic = models.OneToOneField(
        'clinics.Clinic', on_delete=models.CASCADE,
        related_name='emergency_profile',
    )
    emergency_phone = models.CharField(max_length=20)
    is_24_hours = models.BooleanField(default=False)
    emergency_services = models.JSONField(default=list, blank=True)
    response_time_minutes = models.PositiveIntegerField(default=30)

    class Meta:
        db_table = 'emergency_clinics'

    def __str__(self):
        return f'Emergency: {self.clinic.name} (24h: {self.is_24_hours})'
