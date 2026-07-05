import uuid
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from utils.models import TimestampedModel


NEPAL_DISTRICTS = [
    ('kathmandu', 'Kathmandu'),
    ('lalitpur', 'Lalitpur'),
    ('bhaktapur', 'Bhaktapur'),
    ('kaski', 'Kaski (Pokhara)'),
    ('morang', 'Morang (Biratnagar)'),
    ('parsa', 'Parsa (Birgunj)'),
    ('rupandehi', 'Rupandehi (Butwal)'),
    ('sunsari', 'Sunsari (Dharan)'),
    ('chitwan', 'Chitwan (Bharatpur)'),
    ('other', 'Other'),
]

VERIFICATION_STATUS = [
    ('pending', 'Pending'),
    ('verified', 'Verified'),
    ('rejected', 'Rejected'),
]

SERVICE_CATEGORIES = [
    ('cleaning', 'Cleaning'),
    ('filling', 'Filling'),
    ('extraction', 'Extraction'),
    ('rootcanal', 'Root Canal'),
    ('braces', 'Braces / Orthodontics'),
    ('implant', 'Dental Implant'),
    ('whitening', 'Teeth Whitening'),
    ('xray', 'X-Ray'),
    ('other', 'Other'),
]

DEFAULT_OPENING_HOURS = {
    day: {'open': '09:00', 'close': '18:00', 'is_closed': day in ('sat', 'sun')}
    for day in ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
}


class Clinic(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_clinics',
        limit_choices_to={'role': 'clinic_owner'},
    )

    # Identity
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    description = models.TextField(blank=True)

    # Location
    address = models.TextField()
    city = models.CharField(max_length=100)
    district = models.CharField(max_length=50, choices=NEPAL_DISTRICTS, default='kathmandu')
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    # Contact
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)

    # Media
    logo = models.ImageField(upload_to='clinics/logos/', null=True, blank=True)
    cover_image = models.ImageField(upload_to='clinics/covers/', null=True, blank=True)

    # Verification
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_STATUS, default='pending')

    # Details
    established_year = models.PositiveSmallIntegerField(null=True, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)

    # Schedule — {mon: {open, close, is_closed}, ...}
    opening_hours = models.JSONField(default=dict, blank=True)

    # Specializations and services
    services_offered = models.JSONField(default=list, blank=True, help_text='List of service category keys.')
    specializations = models.JSONField(default=list, blank=True, help_text='E.g. ["orthodontics", "implantology"]')

    # Ratings (denormalized — updated by Celery task)
    total_reviews = models.PositiveIntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_appointments = models.PositiveIntegerField(default=0)

    # Facilities
    accepts_insurance = models.BooleanField(default=False)
    parking_available = models.BooleanField(default=False)
    is_emergency_available = models.BooleanField(default=False)
    emergency_hours_start = models.TimeField(null=True, blank=True)
    emergency_hours_end = models.TimeField(null=True, blank=True)

    # Payment
    khalti_merchant_id = models.CharField(max_length=100, blank=True)
    esewa_merchant_code = models.CharField(max_length=100, blank=True)
    bank_details = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'clinics_clinics'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['district', 'is_active', 'is_verified']),
            models.Index(fields=['average_rating']),
            models.Index(fields=['is_emergency_available']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Clinic.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        if not self.opening_hours:
            self.opening_hours = DEFAULT_OPENING_HOURS.copy()
        super().save(*args, **kwargs)

    def soft_delete(self):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['deleted_at', 'is_active'])

    @property
    def is_open_now(self):
        from django.utils import timezone as tz
        import datetime
        now = tz.localtime(tz.now())
        day_key = now.strftime('%a').lower()
        hours = self.opening_hours.get(day_key, {})
        if hours.get('is_closed'):
            return False
        try:
            open_t = datetime.time.fromisoformat(hours['open'])
            close_t = datetime.time.fromisoformat(hours['close'])
            return open_t <= now.time() <= close_t
        except (KeyError, ValueError):
            return False


class ClinicService(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=SERVICE_CATEGORIES, default='other')
    price_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text='Price in NPR')
    price_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text='Price in NPR')
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'clinics_services'
        ordering = ['category', 'name']

    def __str__(self):
        return f'{self.clinic.name} — {self.name}'


class ClinicGallery(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField(upload_to='clinics/gallery/')
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'clinics_gallery'
        ordering = ['order', '-created_at']

    def __str__(self):
        return f'{self.clinic.name} gallery #{self.order}'


class ClinicAmenity(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='amenities')
    amenity_name = models.CharField(max_length=150)
    icon = models.CharField(max_length=50, blank=True, help_text='Icon class or name (e.g. FontAwesome key)')

    class Meta:
        db_table = 'clinics_amenities'

    def __str__(self):
        return f'{self.clinic.name} — {self.amenity_name}'


CLINIC_DOC_TYPE_CHOICES = [
    ('registration', 'Registration Certificate'),
    ('tax', 'Tax Clearance'),
    ('council', 'Dental Council Affiliation'),
    ('insurance', 'Clinic Insurance'),
    ('other', 'Other'),
]


class ClinicVerificationDocument(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='verification_documents')
    document_type = models.CharField(max_length=30, choices=CLINIC_DOC_TYPE_CHOICES)
    file = models.FileField(upload_to='clinics/verification/%Y/%m/')
    notes = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='verified_clinic_docs',
    )

    class Meta:
        db_table = 'clinics_verification_documents'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f'{self.clinic.name} — {self.document_type}'
