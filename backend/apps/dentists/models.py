import uuid
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from utils.models import TimestampedModel


DAY_OF_WEEK_CHOICES = [
    (0, 'Monday'),
    (1, 'Tuesday'),
    (2, 'Wednesday'),
    (3, 'Thursday'),
    (4, 'Friday'),
    (5, 'Saturday'),
    (6, 'Sunday'),
]

GENDER_CHOICES = [
    ('male', 'Male'),
    ('female', 'Female'),
    ('other', 'Other'),
]

DENTIST_SPECIALIZATION_CHOICES = [
    'General Dentistry',
    'Orthodontics',
    'Oral Surgery',
    'Periodontics',
    'Endodontics',
    'Pediatric Dentistry',
    'Prosthodontics',
    'Cosmetic Dentistry',
    'Implantology',
    'Oral Radiology',
]


class DentistQuerySet(models.QuerySet):
    def public(self):
        return self.filter(is_active=True, is_published=True, deleted_at__isnull=True)


class Dentist(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='dentist_profile',
        limit_choices_to={'role': 'dentist'},
    )
    clinic = models.ForeignKey(
        'clinics.Clinic',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='dentists',
    )

    # Profile
    full_name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, null=True, blank=True)
    bio = models.TextField(blank=True)
    profile_photo = models.ImageField(upload_to='dentists/photos/', null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)

    # Professional
    specializations = models.JSONField(
        default=list,
        blank=True,
        help_text='List of specialization strings e.g. ["Orthodontics", "Implantology"]',
    )
    qualifications = models.JSONField(
        default=list,
        blank=True,
        help_text='List of {degree, institution, year} dicts.',
    )
    experience_years = models.PositiveSmallIntegerField(default=0)
    source_url = models.URLField(
        max_length=500, blank=True, help_text='Where the qualifications were published.',
    )
    nmcn_number = models.CharField(
        max_length=50, blank=True,
        help_text='Nepal Medical Council Registration Number',
    )
    languages_spoken = models.JSONField(
        default=list,
        blank=True,
        help_text='E.g. ["Nepali", "English", "Hindi"]',
    )
    consultation_fee = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True,
        help_text='Fee in NPR',
    )

    # Status
    is_available = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_published = models.BooleanField(default=False, help_text='Approved for public display.')
    deleted_at = models.DateTimeField(null=True, blank=True)

    # Ratings (denormalized)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_reviews = models.PositiveIntegerField(default=0)

    objects = DentistQuerySet.as_manager()

    class Meta:
        db_table = 'dentists_dentists'
        ordering = ['-average_rating', 'full_name']
        indexes = [
            models.Index(fields=['clinic', 'is_available', 'is_active']),
            models.Index(fields=['average_rating']),
        ]

    def __str__(self):
        return f'Dr. {self.full_name}'

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.full_name) or 'dentist'
            slug, n = base, 1
            while Dentist.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                n += 1
                slug = f'{base}-{n}'
            self.slug = slug
            if kwargs.get('update_fields'):
                kwargs['update_fields'] = {*kwargs['update_fields'], 'slug'}
        super().save(*args, **kwargs)

    def soft_delete(self):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['deleted_at', 'is_active'])


class DentistAvailability(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dentist = models.ForeignKey(Dentist, on_delete=models.CASCADE, related_name='availabilities')
    day_of_week = models.SmallIntegerField(choices=DAY_OF_WEEK_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    slot_duration_minutes = models.PositiveSmallIntegerField(default=30)

    class Meta:
        db_table = 'dentists_availability'
        unique_together = ('dentist', 'day_of_week')
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        day = dict(DAY_OF_WEEK_CHOICES).get(self.day_of_week, str(self.day_of_week))
        return f'{self.dentist.full_name} — {day} {self.start_time}-{self.end_time}'

    def get_slots(self):
        """Return list of (start, end) time tuples for all slots in this block."""
        from datetime import datetime, timedelta
        slots = []
        current = datetime.combine(datetime.today(), self.start_time)
        end = datetime.combine(datetime.today(), self.end_time)
        delta = timedelta(minutes=self.slot_duration_minutes)
        while current + delta <= end:
            slots.append((current.time(), (current + delta).time()))
            current += delta
        return slots


class DentistLeave(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dentist = models.ForeignKey(Dentist, on_delete=models.CASCADE, related_name='leaves')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=500, blank=True)
    is_approved = models.BooleanField(default=False)

    class Meta:
        db_table = 'dentists_leaves'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.dentist.full_name} leave {self.start_date} to {self.end_date}'

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.end_date < self.start_date:
            raise ValidationError('end_date must be on or after start_date.')
