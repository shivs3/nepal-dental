import uuid
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from utils.models import SEOExtraFields, TimestampedModel
from utils.private_files import private_storage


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
    ('unverified', 'Unverified'),
    ('pending', 'Pending review'),
    ('partially_verified', 'Partially verified'),
    ('verified', 'Verified'),
    ('needs_update', 'Needs update'),
    ('inactive', 'Inactive'),
    ('rejected', 'Rejected'),
]

# Whether the listing is visible to the public. Independent of verification: an
# unverified listing can be published, and is then labelled as unverified.
PUBLICATION_STATUS = [
    ('draft', 'Draft'),
    ('pending_review', 'Pending review'),
    ('published', 'Published'),
    ('rejected', 'Rejected'),
]

NEPAL_PROVINCES = [
    ('koshi', 'Koshi'),
    ('madhesh', 'Madhesh'),
    ('bagmati', 'Bagmati'),
    ('gandaki', 'Gandaki'),
    ('lumbini', 'Lumbini'),
    ('karnali', 'Karnali'),
    ('sudurpashchim', 'Sudurpashchim'),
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

WEEKDAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')


class ClinicQuerySet(models.QuerySet):
    def public(self):
        """Listings any visitor may see."""
        return self.filter(
            is_active=True, deleted_at__isnull=True, publication_status='published',
        ).exclude(verification_status='inactive')


class Clinic(SEOExtraFields, TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Empty for listings our researchers added that no clinic has claimed yet.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='owned_clinics',
        limit_choices_to={'role': 'clinic_owner'},
    )

    # Identity
    name = models.CharField(max_length=255)
    name_ne = models.CharField('name (Nepali)', max_length=255, blank=True)
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    description = models.TextField(blank=True)

    # Location
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=50, choices=NEPAL_DISTRICTS, default='kathmandu')
    province = models.CharField(max_length=20, choices=NEPAL_PROVINCES, blank=True)
    municipality = models.CharField(max_length=120, blank=True)
    ward = models.CharField(max_length=10, blank=True)
    area = models.CharField(max_length=120, blank=True, help_text='Neighbourhood, e.g. Baneshwor')
    postal_code = models.CharField(max_length=10, blank=True)
    location = models.ForeignKey(
        'directory.Location', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='clinics', help_text='City or area page this clinic belongs to.',
    )
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    # Contact
    phone = models.CharField(max_length=20, blank=True)
    phone_alt = models.CharField('second phone', max_length=20, blank=True)
    whatsapp = models.CharField(
        max_length=20, blank=True,
        help_text='Only a number the clinic itself uses on WhatsApp. Do not copy the phone number here.',
    )
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    google_maps_url = models.URLField(max_length=500, blank=True)
    booking_url = models.URLField(blank=True, help_text="The clinic's own online booking page.")
    accepts_online_requests = models.BooleanField(
        default=False,
        help_text='The clinic has agreed to receive requests sent through NepalDental.',
    )

    # Media
    logo = models.ImageField(upload_to='clinics/logos/', null=True, blank=True)
    cover_image = models.ImageField(upload_to='clinics/covers/', null=True, blank=True)

    # Verification
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_STATUS, default='unverified')
    last_verified_at = models.DateTimeField(null=True, blank=True)
    publication_status = models.CharField(max_length=20, choices=PUBLICATION_STATUS, default='pending_review')
    is_featured = models.BooleanField(default=False)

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

    # SEO (blank = generated from the listing)
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.CharField(max_length=300, blank=True)
    noindex = models.BooleanField(default=False)

    objects = ClinicQuerySet.as_manager()

    class Meta:
        db_table = 'clinics_clinics'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['district', 'is_active', 'is_verified']),
            models.Index(fields=['average_rating']),
            models.Index(fields=['is_emergency_available']),
            models.Index(fields=['publication_status', 'is_active'], name='clinic_public_idx'),
            models.Index(fields=['latitude', 'longitude'], name='clinic_geo_idx'),
            models.Index(fields=['phone'], name='clinic_phone_idx'),
        ]
        permissions = [
            ('verify_clinic', 'Can set the verification status of clinics'),
            ('publish_clinic', 'Can publish clinics and approve their services, prices, images and dentists'),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or 'clinic'
            city_slug = slugify(self.city)
            if city_slug and city_slug not in base_slug:
                base_slug = f'{base_slug}-{city_slug}'
            slug = base_slug
            counter = 1
            while Clinic.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        self.is_verified = self.verification_status == 'verified'
        if kwargs.get('update_fields') and 'verification_status' in kwargs['update_fields']:
            kwargs['update_fields'] = {*kwargs['update_fields'], 'is_verified'}
        super().save(*args, **kwargs)

    def soft_delete(self):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['deleted_at', 'is_active'])

    @property
    def is_public(self):
        """The same rule as ClinicQuerySet.public()."""
        return (
            self.is_active and self.deleted_at is None and self.publication_status == 'published'
            and self.verification_status != 'inactive'
        )

    @property
    def is_open_now(self):
        """True or False, or None when the clinic's hours are not known."""
        from .hours import is_open_at
        return is_open_at(self.opening_hours)


class ClinicService(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=SERVICE_CATEGORIES, default='other')
    treatment = models.ForeignKey(
        'directory.Treatment', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='clinic_services',
    )
    is_confirmed = models.BooleanField(
        default=False, help_text='We have evidence the clinic offers this. Only confirmed services match treatment searches.',
    )
    source_url = models.URLField(max_length=500, blank=True)
    is_approved = models.BooleanField(default=True, help_text='Approved for public display.')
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
    purpose = models.CharField(
        max_length=10, choices=[('photo', 'Photo'), ('logo', 'Proposed logo'), ('cover', 'Proposed cover image')],
        default='photo', help_text='Proposed logos and covers replace the current one when approved.',
    )
    is_approved = models.BooleanField(default=True, help_text='Approved for public display.')
    rights_note = models.CharField(
        max_length=255, blank=True, help_text='Who supplied the image and on what permission.',
    )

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
    file = models.FileField(upload_to='clinics/verification/%Y/%m/', storage=private_storage)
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
