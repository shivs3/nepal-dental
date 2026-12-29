"""
Public directory data: places, treatments, prices, where each fact came from,
what clinics and patients send us, and the editable parts of the website.

Clinics, dentists and articles stay in their own apps and link to these models.
"""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from utils.models import SEOExtraFields, TimestampedModel


class SEOFields(SEOExtraFields):
    meta_title = models.CharField(max_length=200, blank=True, help_text='Blank = generated.')
    meta_description = models.CharField(max_length=300, blank=True, help_text='Blank = generated.')
    noindex = models.BooleanField(default=False, help_text='Ask search engines not to list this page.')

    class Meta:
        abstract = True


# --------------------------------------------------------------------------- places


class Location(SEOFields, TimestampedModel):
    KINDS = [('province', 'Province'), ('district', 'District'), ('city', 'City'), ('area', 'Area')]

    name = models.CharField(max_length=120)
    name_ne = models.CharField('name (Nepali)', max_length=120, blank=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    kind = models.CharField(max_length=10, choices=KINDS, default='city')
    parent = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, related_name='children')
    aliases = models.JSONField(default=list, blank=True, help_text='Other spellings people search for.')
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    radius_km = models.DecimalField(
        max_digits=5, decimal_places=1, default=6,
        help_text='Used to assign clinics to this place by coordinates.',
    )
    intro = models.TextField(blank=True, help_text='Useful local information. Markdown.')
    is_published = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.name)
        super().save(*args, **kwargs)

    def tree_ids(self, parents=None):
        """This place and everything inside it. Pass `parents` ({pk: parent pk}) when asking for many places."""
        if parents is None:
            parents = dict(Location.objects.values_list('pk', 'parent_id'))
        ids, frontier = {self.pk}, {self.pk}
        while frontier:
            frontier = {pk for pk, parent in parents.items() if parent in frontier} - ids
            ids |= frontier
        return ids


# --------------------------------------------------------------------------- treatments


class Treatment(SEOFields, TimestampedModel):
    name = models.CharField(max_length=150)
    name_ne = models.CharField('name (Nepali)', max_length=150, blank=True)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    category = models.CharField(max_length=30, default='other', help_text='Matches the clinic service category.')
    aliases = models.JSONField(default=list, blank=True, help_text='Other names people search for.')
    summary = models.CharField(max_length=400, blank=True)
    content = models.TextField(blank=True, help_text='Markdown.')
    references = models.JSONField(
        default=list, blank=True, help_text='List of {"title": ..., "publisher": ..., "url": ...}.',
    )
    medically_reviewed_by = models.ForeignKey(
        'dentists.Dentist', on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_treatments',
    )
    medically_reviewed_at = models.DateField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = self.slug or slugify(self.name)
        super().save(*args, **kwargs)


class TreatmentPrice(TimestampedModel):
    """One price, for one treatment, at one clinic, with its evidence."""

    PRICE_TYPES = [
        ('fixed', 'Fixed price'), ('range', 'Price range'),
        ('from', 'Starting from'), ('up_to', 'Up to'),
    ]
    SOURCE_TYPES = [
        ('clinic_website', "Clinic's website"),
        ('clinic_direct', 'Given to us by the clinic'),
        ('clinic_social', "Clinic's official social page"),
        ('third_party', 'Third-party publication'),
    ]

    clinic = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, related_name='treatment_prices')
    treatment = models.ForeignKey(Treatment, on_delete=models.PROTECT, related_name='prices')
    label = models.CharField(max_length=200, blank=True, help_text='E.g. "Metal braces, both jaws"')
    price_type = models.CharField(max_length=10, choices=PRICE_TYPES, default='fixed')
    price_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default='NPR')
    unit = models.CharField(max_length=60, blank=True, help_text='E.g. "per tooth"')
    conditions = models.CharField(max_length=400, blank=True)
    consultation_included = models.BooleanField(null=True, blank=True, help_text='Leave unknown if not stated.')
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES)
    source_url = models.URLField(max_length=500, blank=True)
    is_confirmed = models.BooleanField(
        default=False, help_text='The clinic itself confirmed this price. Otherwise it is shown as an estimate.',
    )
    verified_on = models.DateField(help_text='The day someone last checked this price at its source.')
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ['treatment__order', 'price_min']
        indexes = [models.Index(fields=['treatment', 'is_published', 'price_min'], name='price_search_idx')]

    def __str__(self):
        return f'{self.clinic} - {self.treatment}'

    def clean(self):
        errors = {}
        low, high = self.price_min, self.price_max
        if self.price_type in ('fixed', 'from') and low is None:
            errors['price_min'] = 'Enter the price.'
        if self.price_type == 'up_to' and high is None:
            errors['price_max'] = 'Enter the maximum price.'
        if self.price_type == 'range' and (low is None or high is None):
            errors['price_max'] = 'A range needs both a minimum and a maximum.'
        if low is not None and low <= 0:
            errors['price_min'] = 'The price must be more than zero.'
        if low is not None and high is not None and high < low:
            errors['price_max'] = 'The maximum is lower than the minimum.'
        if self.source_type != 'clinic_direct' and not self.source_url:
            errors['source_url'] = 'Give the page this price was published on.'
        if self.source_type == 'third_party' and self.is_confirmed:
            errors['is_confirmed'] = 'A third-party price cannot be marked as confirmed by the clinic.'
        if self.verified_on and self.verified_on > timezone.localdate():
            errors['verified_on'] = 'This date is in the future.'
        if errors:
            raise ValidationError(errors)


# --------------------------------------------------------------------------- evidence


class DataSource(TimestampedModel):
    """Where a listing's facts came from. A clinic can have several."""

    TYPES = [
        ('openstreetmap', 'OpenStreetMap'), ('clinic_website', "Clinic's website"),
        ('clinic_direct', 'Clinic'), ('directory', 'Public directory'),
        ('government', 'Government or council register'), ('import', 'File import'), ('other', 'Other'),
    ]

    clinic = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, related_name='data_sources')
    source_type = models.CharField(max_length=20, choices=TYPES)
    external_id = models.CharField(max_length=120, blank=True)
    url = models.URLField(max_length=500, blank=True)
    licence = models.CharField(max_length=120, blank=True)
    raw = models.JSONField(default=dict, blank=True, help_text='The record as collected.')
    collected_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-collected_at']
        constraints = [
            models.UniqueConstraint(
                fields=['source_type', 'external_id'], condition=~models.Q(external_id=''),
                name='unique_external_record',
            ),
        ]

    def __str__(self):
        return f'{self.get_source_type_display()} {self.external_id or self.url}'.strip()


class VerificationHistory(models.Model):
    METHODS = [
        ('phone', 'Phone call'), ('visit', 'Visit'), ('documents', 'Documents'),
        ('website', "Clinic's website"), ('owner', 'Clinic owner'), ('system', 'Changed in admin or API'),
    ]

    clinic = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, related_name='verification_history')
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20)
    method = models.CharField(max_length=20, choices=METHODS, default='system')
    note = models.TextField(blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'verification history'

    def __str__(self):
        return f'{self.clinic}: {self.old_status or "-"} -> {self.new_status}'


class DuplicateCandidate(TimestampedModel):
    STATUSES = [('open', 'To check'), ('merged', 'Merged'), ('distinct', 'Different clinics')]

    clinic = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, related_name='duplicate_of')
    other = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, related_name='duplicated_by')
    score = models.PositiveSmallIntegerField()
    reasons = models.JSONField(default=list)
    status = models.CharField(max_length=10, choices=STATUSES, default='open')

    class Meta:
        ordering = ['status', '-score']
        constraints = [models.UniqueConstraint(fields=['clinic', 'other'], name='unique_duplicate_pair')]

    def __str__(self):
        return f'{self.clinic} / {self.other} ({self.score})'


# --------------------------------------------------------------------------- incoming


class ClinicSubmission(TimestampedModel):
    """Something a clinic sent us. Nothing here is public until an administrator approves it."""

    KINDS = [
        ('new', 'New clinic'), ('claim', 'Claim listing'),
        ('update', 'Update details'), ('removal', 'Remove listing'),
    ]
    STATUSES = [('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=10, choices=KINDS)
    clinic = models.ForeignKey(
        'clinics.Clinic', on_delete=models.SET_NULL, null=True, blank=True, related_name='submissions',
    )
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    contact_name = models.CharField(max_length=150)
    contact_role = models.CharField(max_length=100, blank=True)
    contact_phone = models.CharField(max_length=20)
    contact_email = models.EmailField(blank=True)
    payload = models.JSONField(default=dict, blank=True, help_text='The proposed clinic details.')
    message = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default='pending')
    review_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', 'created_at'], name='submission_queue_idx')]

    def __str__(self):
        return f'{self.get_kind_display()}: {self.clinic or self.payload.get("name", "")}'


class AppointmentRequest(TimestampedModel):
    """
    A visitor asking a clinic for an appointment. It is a request, not a booking:
    confirmed platform bookings live in appointments.Appointment.
    """

    STATUSES = [
        ('new', 'New'), ('contacted', 'Clinic contacted'), ('confirmed', 'Confirmed by clinic'),
        ('declined', 'Declined'), ('closed', 'Closed'), ('spam', 'Spam'),
    ]
    CHANNELS = [
        ('whatsapp', 'WhatsApp'), ('email', 'Email'), ('phone', 'Phone'),
        ('booking_url', "Clinic's booking page"), ('platform', 'NepalDental'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=12, unique=True, editable=False)
    clinic = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, related_name='appointment_requests')
    treatment = models.ForeignKey(Treatment, on_delete=models.SET_NULL, null=True, blank=True)
    service_text = models.CharField(max_length=150, blank=True)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    preferred_date = models.DateField(null=True, blank=True)
    preferred_time = models.CharField(max_length=40, blank=True)
    message = models.TextField(blank=True)
    consent_at = models.DateTimeField(help_text='When the person accepted the privacy notice.')
    channel = models.CharField(max_length=15, choices=CHANNELS, default='platform')
    status = models.CharField(max_length=10, choices=STATUSES, default='new')
    admin_note = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', 'created_at'], name='request_queue_idx')]

    def __str__(self):
        return f'{self.reference} - {self.clinic}'

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f'ND-{uuid.uuid4().hex[:8].upper()}'
        super().save(*args, **kwargs)


# --------------------------------------------------------------------------- website content


class FAQ(TimestampedModel):
    question = models.CharField(max_length=300)
    answer = models.TextField(help_text='Markdown.')
    # At most one of these. None = a general question.
    treatment = models.ForeignKey(Treatment, on_delete=models.CASCADE, null=True, blank=True, related_name='faqs')
    clinic = models.ForeignKey('clinics.Clinic', on_delete=models.CASCADE, null=True, blank=True, related_name='faqs')
    location = models.ForeignKey(Location, on_delete=models.CASCADE, null=True, blank=True, related_name='faqs')
    article = models.ForeignKey('blog.BlogPost', on_delete=models.CASCADE, null=True, blank=True, related_name='faqs')
    is_published = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'FAQ'

    def __str__(self):
        return self.question

    def clean(self):
        if sum(bool(x) for x in (self.treatment_id, self.clinic_id, self.location_id, self.article_id)) > 1:
            raise ValidationError('Attach the question to one page only.')


class StaticPage(SEOFields, TimestampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=120, unique=True, help_text='about, contact, privacy, terms, disclaimer ...')
    content = models.TextField(help_text='Markdown.')
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ['slug']

    def __str__(self):
        return self.title


class HomepageSection(models.Model):
    KEYS = [
        ('hero', 'Hero and search'), ('banner', 'Banner'), ('treatments', 'Popular treatments'),
        ('nearby', 'Clinics near you'), ('featured', 'Featured clinics'), ('locations', 'Browse by location'),
        ('costs', 'Treatment costs'), ('how', 'How it works'), ('dentists', 'Dentists'),
        ('articles', 'Dental health articles'), ('testimonials', 'Testimonials'),
        ('clinics_cta', 'For clinics'), ('faqs', 'Questions and answers'),
    ]
    key = models.CharField(max_length=20, choices=KEYS, unique=True)
    heading = models.CharField(max_length=200, blank=True, help_text='Blank = the built-in heading.')
    text = models.CharField(max_length=400, blank=True)
    is_visible = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.get_key_display()


class Banner(TimestampedModel):
    text = models.CharField(max_length=300)
    link_url = models.CharField(max_length=300, blank=True)
    link_text = models.CharField(max_length=60, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class Testimonial(TimestampedModel):
    name = models.CharField(max_length=120)
    detail = models.CharField(max_length=150, blank=True)
    quote = models.TextField()
    consent_note = models.CharField(
        max_length=255, help_text='When and how this real person agreed to be quoted. Not shown publicly.',
    )
    is_published = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name


class SiteConfiguration(models.Model):
    """One row. Site-wide contact details, SEO defaults and analytics IDs."""

    default_meta_title = models.CharField(max_length=200, blank=True)
    default_meta_description = models.CharField(max_length=300, blank=True)
    og_image = models.ImageField(upload_to='site/', null=True, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_address = models.CharField(max_length=300, blank=True)
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    ga4_measurement_id = models.CharField(
        'GA4 measurement ID', max_length=30, blank=True, validators=[RegexValidator(r'^G-[A-Z0-9]+$', 'Looks like G-XXXXXXX.')],
    )
    gtm_container_id = models.CharField(
        'GTM container ID', max_length=30, blank=True, validators=[RegexValidator(r'^GTM-[A-Z0-9]+$', 'Looks like GTM-XXXXXXX.')],
    )
    google_site_verification = models.CharField(max_length=120, blank=True)

    class Meta:
        verbose_name = verbose_name_plural = 'site configuration'
        permissions = [('edit_seo', 'Can edit the SEO fields of any page')]

    def __str__(self):
        return 'Site configuration'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class Redirect(models.Model):
    old_path = models.CharField(max_length=300, unique=True, help_text='Starts with /')
    new_path = models.CharField(max_length=300, help_text='Starts with /')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['old_path']

    def __str__(self):
        return f'{self.old_path} -> {self.new_path}'

    def clean(self):
        for field in ('old_path', 'new_path'):
            value = getattr(self, field)
            if not value.startswith('/') or value.startswith('//'):
                raise ValidationError({field: 'Use a path on this site, starting with a single /.'})
        if self.old_path.rstrip('/') == self.new_path.rstrip('/'):
            raise ValidationError('A page cannot redirect to itself.')
