from rest_framework import serializers
from .models import Dentist, DentistAvailability, DentistLeave


def public_clinic(dentist):
    """The dentist's clinic, unless its listing is hidden."""
    clinic = dentist.clinic
    return clinic if clinic and clinic.is_public else None


class DentistAvailabilitySerializer(serializers.ModelSerializer):
    day_name = serializers.SerializerMethodField()
    slots = serializers.SerializerMethodField()

    class Meta:
        model = DentistAvailability
        fields = [
            'id', 'day_of_week', 'day_name', 'start_time', 'end_time',
            'is_available', 'slot_duration_minutes', 'slots',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'day_name', 'slots', 'created_at', 'updated_at']

    def get_day_name(self, obj):
        from .models import DAY_OF_WEEK_CHOICES
        return dict(DAY_OF_WEEK_CHOICES).get(obj.day_of_week, '')

    def get_slots(self, obj):
        if not obj.is_available:
            return []
        return [
            {'start': s.strftime('%H:%M'), 'end': e.strftime('%H:%M')}
            for s, e in obj.get_slots()
        ]


class DentistLeaveSerializer(serializers.ModelSerializer):
    class Meta:
        model = DentistLeave
        fields = ['id', 'start_date', 'end_date', 'reason', 'is_approved', 'created_at']
        read_only_fields = ['id', 'is_approved', 'created_at']

    def validate(self, attrs):
        if attrs.get('end_date') and attrs.get('start_date'):
            if attrs['end_date'] < attrs['start_date']:
                raise serializers.ValidationError({'end_date': 'end_date must be on or after start_date.'})
        return attrs


class DentistListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for search/listing pages."""
    profile_photo_url = serializers.SerializerMethodField()
    clinic_name = serializers.SerializerMethodField()
    clinic_city = serializers.SerializerMethodField()
    clinic_slug = serializers.SerializerMethodField()

    class Meta:
        model = Dentist
        fields = [
            'id', 'full_name', 'gender', 'specializations',
            'experience_years', 'consultation_fee',
            'average_rating', 'total_reviews',
            'is_available', 'is_verified',
            'languages_spoken', 'profile_photo_url',
            'clinic_name', 'clinic_slug', 'clinic_city', 'slug', 'qualifications',
        ]

    def get_profile_photo_url(self, obj):
        request = self.context.get('request')
        if obj.profile_photo and request:
            return request.build_absolute_uri(obj.profile_photo.url)
        return obj.profile_photo.url if obj.profile_photo else None

    def get_clinic_name(self, obj):
        clinic = public_clinic(obj)
        return clinic.name if clinic else None

    def get_clinic_city(self, obj):
        clinic = public_clinic(obj)
        return clinic.city if clinic else None

    def get_clinic_slug(self, obj):
        clinic = public_clinic(obj)
        return clinic.slug if clinic else None


class DentistDetailSerializer(serializers.ModelSerializer):
    """Full profile including availabilities and qualifications."""
    profile_photo_url = serializers.SerializerMethodField()
    availabilities = DentistAvailabilitySerializer(many=True, read_only=True)
    clinic_name = serializers.SerializerMethodField()
    clinic_city = serializers.SerializerMethodField()
    clinic_slug = serializers.SerializerMethodField()

    class Meta:
        model = Dentist
        fields = [
            'id', 'full_name', 'bio', 'gender',
            'profile_photo_url',
            'specializations', 'qualifications',
            'experience_years', 'nmcn_number',
            'languages_spoken', 'consultation_fee',
            'is_available', 'is_verified',
            'average_rating', 'total_reviews',
            'clinic_name', 'clinic_slug', 'clinic_city', 'slug', 'is_published', 'source_url',
            'availabilities',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'average_rating', 'total_reviews',
            'is_verified', 'created_at', 'updated_at',
        ]

    def get_profile_photo_url(self, obj):
        request = self.context.get('request')
        if obj.profile_photo and request:
            return request.build_absolute_uri(obj.profile_photo.url)
        return obj.profile_photo.url if obj.profile_photo else None

    def get_clinic_name(self, obj):
        clinic = public_clinic(obj)
        return clinic.name if clinic else None

    def get_clinic_slug(self, obj):
        clinic = public_clinic(obj)
        return clinic.slug if clinic else None

    def get_clinic_city(self, obj):
        clinic = public_clinic(obj)
        return clinic.city if clinic else None


class DentistCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dentist
        fields = [
            'clinic', 'full_name', 'bio', 'gender',
            'profile_photo', 'specializations', 'qualifications',
            'experience_years', 'nmcn_number',
            'languages_spoken', 'consultation_fee', 'is_available',
        ]

    def validate_specializations(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('specializations must be a list of strings.')
        return value

    def validate_qualifications(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('qualifications must be a list of dicts with degree, institution, year.')
        for item in value:
            if not isinstance(item, dict):
                raise serializers.ValidationError('Each qualification must be a dict.')
            for key in ('degree', 'institution', 'year'):
                if key not in item:
                    raise serializers.ValidationError(f'Each qualification must have key: {key}')
        return value

    def validate_languages_spoken(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('languages_spoken must be a list of strings.')
        return value
