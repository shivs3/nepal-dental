from rest_framework import serializers
from apps.directory.models import Treatment
from .models import Clinic, ClinicService, ClinicGallery, ClinicAmenity, ClinicVerificationDocument, SERVICE_CATEGORIES


class ClinicServiceSerializer(serializers.ModelSerializer):
    treatment = serializers.SlugRelatedField(
        slug_field='slug', queryset=Treatment.objects.all(), required=False, allow_null=True,
    )

    class Meta:
        model = ClinicService
        fields = [
            'id', 'name', 'description', 'category',
            'price_min', 'price_max', 'duration_minutes', 'is_active',
            'treatment', 'is_approved', 'created_at',
        ]
        read_only_fields = ['id', 'is_approved', 'created_at']

    def validate(self, attrs):
        low = attrs.get('price_min', getattr(self.instance, 'price_min', None))
        high = attrs.get('price_max', getattr(self.instance, 'price_max', None))
        if low is not None and high is not None and high < low:
            raise serializers.ValidationError({'price_max': 'The maximum is lower than the minimum.'})
        return attrs


class ClinicGallerySerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ClinicGallery
        fields = ['id', 'image', 'image_url', 'caption', 'is_primary', 'order', 'is_approved', 'created_at']
        read_only_fields = ['id', 'image_url', 'is_approved', 'created_at']
        extra_kwargs = {'image': {'write_only': True}}

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image and request:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url if obj.image else None


class ClinicAmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = ClinicAmenity
        fields = ['id', 'amenity_name', 'icon']
        read_only_fields = ['id']


class ClinicVerificationDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClinicVerificationDocument
        fields = ['id', 'document_type', 'file', 'notes', 'uploaded_at', 'verified_at']
        read_only_fields = ['id', 'uploaded_at', 'verified_at']


class ClinicListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for search/listing pages."""
    logo_url = serializers.SerializerMethodField()
    is_open_now = serializers.ReadOnlyField()

    class Meta:
        model = Clinic
        fields = [
            'id', 'name', 'slug', 'city', 'district',
            'phone', 'address',
            'logo_url', 'is_verified',
            'verification_status', 'is_emergency_available',
            'average_rating', 'total_reviews', 'total_appointments',
            'accepts_insurance', 'parking_available',
            'specializations', 'services_offered',
            'is_open_now',
        ]

    def get_logo_url(self, obj):
        request = self.context.get('request')
        if obj.logo and request:
            return request.build_absolute_uri(obj.logo.url)
        return obj.logo.url if obj.logo else None


class ClinicDetailSerializer(serializers.ModelSerializer):
    """Full serializer for the clinic detail page."""
    logo_url = serializers.SerializerMethodField()
    cover_image_url = serializers.SerializerMethodField()
    services = ClinicServiceSerializer(many=True, read_only=True)
    gallery = ClinicGallerySerializer(many=True, read_only=True)
    amenities = ClinicAmenitySerializer(many=True, read_only=True)
    owner_name = serializers.SerializerMethodField()
    is_open_now = serializers.ReadOnlyField()

    class Meta:
        model = Clinic
        fields = [
            'id', 'name', 'slug', 'description',
            'address', 'city', 'district', 'latitude', 'longitude',
            'phone', 'email', 'website',
            'logo_url', 'cover_image_url',
            'is_verified', 'is_active', 'verification_status',
            'established_year', 'registration_number',
            'opening_hours', 'services_offered', 'specializations',
            'total_reviews', 'average_rating', 'total_appointments',
            'accepts_insurance', 'parking_available',
            'is_emergency_available', 'emergency_hours_start', 'emergency_hours_end',
            'owner_name', 'is_open_now',
            'services', 'gallery', 'amenities', 'publication_status',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'slug', 'total_reviews', 'average_rating', 'total_appointments',
            'created_at', 'updated_at',
        ]

    def get_logo_url(self, obj):
        request = self.context.get('request')
        if obj.logo and request:
            return request.build_absolute_uri(obj.logo.url)
        return obj.logo.url if obj.logo else None

    def get_cover_image_url(self, obj):
        request = self.context.get('request')
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        return obj.cover_image.url if obj.cover_image else None

    def get_owner_name(self, obj):
        return obj.owner.full_name if obj.owner else ''


class ClinicCreateUpdateSerializer(serializers.ModelSerializer):
    """Used by clinic owners to create / update their clinic."""

    class Meta:
        model = Clinic
        fields = [
            'name', 'description',
            'name_ne', 'address', 'city', 'area', 'municipality', 'ward', 'district', 'province', 'latitude', 'longitude',
            'phone', 'phone_alt', 'whatsapp', 'email', 'website', 'facebook_url', 'instagram_url', 'booking_url',
            'accepts_online_requests', 'logo', 'cover_image',
            'established_year', 'registration_number',
            'opening_hours', 'services_offered', 'specializations',
            'accepts_insurance', 'parking_available',
            'is_emergency_available', 'emergency_hours_start', 'emergency_hours_end',
            'khalti_merchant_id', 'esewa_merchant_code', 'bank_details',
        ]

    def validate_opening_hours(self, value):
        from apps.directory.serializers import ClinicPayloadSerializer
        return ClinicPayloadSerializer().validate_opening_hours(value)

    def validate_services_offered(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('services_offered must be a list.')
        valid_keys = [key for key, _ in SERVICE_CATEGORIES]
        for item in value:
            if item not in valid_keys:
                raise serializers.ValidationError(f'Invalid service key: {item}. Valid: {valid_keys}')
        return value

    def validate_specializations(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('specializations must be a list of strings.')
        return value
