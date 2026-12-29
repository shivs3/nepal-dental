import re

from django.utils import timezone
from rest_framework import serializers

from apps.clinics.models import NEPAL_DISTRICTS, NEPAL_PROVINCES, Clinic

from .models import (
    FAQ, AppointmentRequest, Banner, ClinicSubmission, Location, SiteConfiguration, StaticPage, Testimonial,
    Treatment, TreatmentPrice,
)
from .phones import to_e164


def reviewer(obj):
    if not (obj.medically_reviewed_by and obj.medically_reviewed_at):
        return None
    dentist = obj.medically_reviewed_by
    return {'name': dentist.full_name, 'slug': dentist.slug, 'date': obj.medically_reviewed_at}


def seo(obj, context):
    """What an editor typed for search engines and social sharing. Blank = the page writes its own."""
    request, image = context.get('request'), obj.social_image
    return {
        'title': obj.meta_title, 'description': obj.meta_description, 'canonical': obj.canonical_url,
        'og_title': obj.og_title, 'og_description': obj.og_description, 'noindex': obj.noindex,
        'image': (request.build_absolute_uri(image.url) if request else image.url) if image else None,
    }


class SEOMixin(serializers.Serializer):
    seo = serializers.SerializerMethodField()

    def get_seo(self, obj):
        return seo(obj, self.context)


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ['id', 'question', 'answer']


class LocationSerializer(serializers.ModelSerializer):
    parent = serializers.SlugRelatedField(slug_field='slug', read_only=True)
    parent_name = serializers.CharField(source='parent.name', read_only=True, default=None)
    clinic_count = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = ['name', 'name_ne', 'slug', 'kind', 'parent', 'parent_name', 'latitude', 'longitude', 'clinic_count']

    def get_clinic_count(self, obj):
        return self.context.get('counts', {}).get(obj.pk, 0)


class LocationDetailSerializer(SEOMixin, LocationSerializer):
    faqs = serializers.SerializerMethodField()

    class Meta(LocationSerializer.Meta):
        fields = LocationSerializer.Meta.fields + ['intro', 'seo', 'faqs']

    def get_faqs(self, obj):
        return FAQSerializer(obj.faqs.filter(is_published=True), many=True).data


class TreatmentSerializer(serializers.ModelSerializer):
    clinic_count = serializers.IntegerField(read_only=True, default=0)
    price_stats = serializers.SerializerMethodField()

    class Meta:
        model = Treatment
        fields = ['name', 'name_ne', 'slug', 'category', 'summary', 'clinic_count', 'price_stats']

    def get_price_stats(self, obj):
        return self.context.get('price_stats', {}).get(obj.pk)


class TreatmentDetailSerializer(SEOMixin, TreatmentSerializer):
    faqs = serializers.SerializerMethodField()
    medical_review = serializers.SerializerMethodField()

    class Meta(TreatmentSerializer.Meta):
        fields = TreatmentSerializer.Meta.fields + [
            'content', 'references', 'medical_review', 'faqs', 'seo', 'updated_at',
        ]

    def get_faqs(self, obj):
        return FAQSerializer(obj.faqs.filter(is_published=True), many=True).data

    def get_medical_review(self, obj):
        return reviewer(obj)


class TreatmentPriceSerializer(serializers.ModelSerializer):
    treatment = serializers.CharField(source='treatment.name')
    treatment_slug = serializers.CharField(source='treatment.slug')
    clinic_name = serializers.CharField(source='clinic.name')
    clinic_slug = serializers.CharField(source='clinic.slug')
    clinic_city = serializers.CharField(source='clinic.city')
    source_label = serializers.CharField(source='get_source_type_display')

    class Meta:
        model = TreatmentPrice
        fields = [
            'id', 'treatment', 'treatment_slug', 'clinic_name', 'clinic_slug', 'clinic_city', 'label', 'price_type',
            'price_min', 'price_max', 'currency', 'unit', 'conditions', 'consultation_included',
            'source_type', 'source_label', 'source_url', 'is_confirmed', 'verified_on',
        ]


class PhoneField(serializers.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=30, **kwargs)

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        if not value:
            return value
        number = to_e164(value)
        if not number:
            raise serializers.ValidationError('Enter a valid phone number, for example 9841234567.')
        return number


class HoneypotMixin(serializers.Serializer):
    # Hidden in the form; only bots fill it in.
    company_fax = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate(self, attrs):
        if attrs.pop('company_fax', ''):
            raise serializers.ValidationError('This submission could not be accepted.')
        return super().validate(attrs)


class AppointmentRequestSerializer(HoneypotMixin, serializers.ModelSerializer):
    clinic = serializers.SlugRelatedField(slug_field='slug', queryset=Clinic.objects.public())
    treatment = serializers.SlugRelatedField(
        slug_field='slug', queryset=Treatment.objects.filter(is_published=True), required=False, allow_null=True,
    )
    phone = PhoneField()
    consent = serializers.BooleanField(write_only=True)

    class Meta:
        model = AppointmentRequest
        fields = [
            'clinic', 'treatment', 'service_text', 'name', 'phone', 'email', 'preferred_date', 'preferred_time',
            'message', 'consent', 'company_fax',
        ]
        extra_kwargs = {'message': {'max_length': 1000}, 'name': {'min_length': 2}}

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError('Please accept the privacy notice so we can store your request.')
        return value

    def validate_preferred_date(self, value):
        if value and value < timezone.localdate():
            raise serializers.ValidationError('Choose today or a later date.')
        return value

    def create(self, validated_data):
        validated_data.pop('consent')
        return super().create({**validated_data, 'consent_at': timezone.now()})


class OwnerAppointmentRequestSerializer(serializers.ModelSerializer):
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    treatment_name = serializers.CharField(source='treatment.name', read_only=True, default=None)

    class Meta:
        model = AppointmentRequest
        fields = [
            'id', 'reference', 'clinic_name', 'treatment_name', 'service_text', 'name', 'phone', 'email',
            'preferred_date', 'preferred_time', 'message', 'status', 'created_at',
        ]
        read_only_fields = [f for f in fields if f != 'status']

    def validate_status(self, value):
        if value not in ('contacted', 'confirmed', 'declined', 'closed'):
            raise serializers.ValidationError('Choose contacted, confirmed, declined or closed.')
        return value


class ClinicPayloadSerializer(serializers.Serializer):
    """The clinic details a clinic may propose. Anything else sent is ignored."""

    name = serializers.CharField(max_length=255, required=False)
    name_ne = serializers.CharField(max_length=255, required=False, allow_blank=True)
    description = serializers.CharField(max_length=3000, required=False, allow_blank=True)
    address = serializers.CharField(max_length=500, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    area = serializers.CharField(max_length=120, required=False, allow_blank=True)
    municipality = serializers.CharField(max_length=120, required=False, allow_blank=True)
    ward = serializers.CharField(max_length=10, required=False, allow_blank=True)
    district = serializers.ChoiceField(choices=NEPAL_DISTRICTS, required=False)
    province = serializers.ChoiceField(choices=NEPAL_PROVINCES, required=False, allow_blank=True)
    phone = PhoneField(required=False, allow_blank=True)
    phone_alt = PhoneField(required=False, allow_blank=True)
    whatsapp = PhoneField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    website = serializers.URLField(max_length=200, required=False, allow_blank=True)
    facebook_url = serializers.URLField(max_length=200, required=False, allow_blank=True)
    instagram_url = serializers.URLField(max_length=200, required=False, allow_blank=True)
    booking_url = serializers.URLField(max_length=200, required=False, allow_blank=True)
    latitude = serializers.DecimalField(max_digits=10, decimal_places=7, min_value=26, max_value=31, required=False, allow_null=True)
    longitude = serializers.DecimalField(max_digits=10, decimal_places=7, min_value=80, max_value=89, required=False, allow_null=True)
    established_year = serializers.IntegerField(min_value=1900, max_value=2100, required=False, allow_null=True)
    registration_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    opening_hours = serializers.JSONField(required=False)
    emergency_hours_start = serializers.TimeField(required=False, allow_null=True)
    emergency_hours_end = serializers.TimeField(required=False, allow_null=True)
    specializations = serializers.ListField(child=serializers.CharField(max_length=80), max_length=20, required=False)
    services_offered = serializers.ListField(child=serializers.CharField(max_length=30), max_length=20, required=False)
    is_emergency_available = serializers.BooleanField(required=False)
    parking_available = serializers.BooleanField(required=False)
    accepts_insurance = serializers.BooleanField(required=False)
    accepts_online_requests = serializers.BooleanField(required=False)
    treatments = serializers.SlugRelatedField(
        slug_field='slug', queryset=Treatment.objects.all(), many=True, required=False,
    )

    def validate_opening_hours(self, value):
        from apps.clinics.hours import DAYS
        if not isinstance(value, dict):
            raise serializers.ValidationError('Send hours for each day.')
        clean = {}
        for day, hours in value.items():
            if day not in DAYS or not isinstance(hours, dict):
                raise serializers.ValidationError('Unknown day.')
            if hours.get('is_closed'):
                clean[day] = {'is_closed': True}
                continue
            times = [str(hours.get('open', '')), str(hours.get('close', ''))]
            if not all(re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', t) for t in times):
                raise serializers.ValidationError('Use times such as 09:00.')
            clean[day] = {'open': times[0], 'close': times[1], 'is_closed': False}
        return clean


class ClinicSubmissionSerializer(HoneypotMixin, serializers.ModelSerializer):
    clinic = serializers.SlugRelatedField(
        slug_field='slug', queryset=Clinic.objects.filter(is_active=True, deleted_at__isnull=True),
        required=False, allow_null=True,
    )
    contact_phone = PhoneField()
    details = serializers.DictField(required=False, write_only=True)

    class Meta:
        model = ClinicSubmission
        fields = [
            'id', 'kind', 'clinic', 'contact_name', 'contact_role', 'contact_phone', 'contact_email', 'details',
            'message', 'status', 'created_at', 'company_fax',
        ]
        read_only_fields = ['id', 'status', 'created_at']
        extra_kwargs = {'message': {'max_length': 2000}}

    def validate(self, attrs):
        attrs = super().validate(attrs)
        details = ClinicPayloadSerializer(data=attrs.pop('details', {}))
        if not details.is_valid():
            raise serializers.ValidationError({'details': details.errors})
        payload = details.data
        # .data drops absent fields' defaults but keeps what was sent.
        payload = {k: v for k, v in payload.items() if k in details.validated_data}
        if attrs['kind'] == 'new':
            attrs['clinic'] = None
            missing = {k: ['This field is required.'] for k in ('name', 'city', 'phone') if not payload.get(k)}
            if missing:
                raise serializers.ValidationError({'details': missing})
        elif not attrs.get('clinic'):
            raise serializers.ValidationError({'clinic': 'Choose the clinic this is about.'})
        attrs['payload'] = payload
        return attrs


class StaticPageSerializer(SEOMixin, serializers.ModelSerializer):
    class Meta:
        model = StaticPage
        fields = ['title', 'slug', 'content', 'seo', 'updated_at']


class SiteConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteConfiguration
        exclude = ['id']


class BannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banner
        fields = ['id', 'text', 'link_url', 'link_text']


class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = ['id', 'name', 'detail', 'quote']
