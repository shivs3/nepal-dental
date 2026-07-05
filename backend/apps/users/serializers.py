from rest_framework import serializers
from apps.accounts.serializers import UserProfileSerializer as AccountUserSerializer
from .models import UserProfile, MedicalHistory, PatientDocument


class UserProfileSerializer(serializers.ModelSerializer):
    user = AccountUserSerializer(read_only=True)
    age = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'date_of_birth', 'age', 'gender', 'blood_group',
            'allergies', 'medical_conditions',
            'emergency_contact_name', 'emergency_contact_phone',
            'address', 'city',
            'insurance_provider', 'insurance_number',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            'date_of_birth', 'gender', 'blood_group',
            'allergies', 'medical_conditions',
            'emergency_contact_name', 'emergency_contact_phone',
            'address', 'city',
            'insurance_provider', 'insurance_number',
        ]

    def validate_allergies(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('allergies must be a list of strings.')
        return value

    def validate_medical_conditions(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('medical_conditions must be a list of strings.')
        return value


class MedicalHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalHistory
        fields = [
            'id', 'title', 'description', 'date', 'document',
            'doctor_name', 'clinic_name', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PatientDocumentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = PatientDocument
        fields = [
            'id', 'document_type', 'file', 'file_url', 'title', 'notes',
            'uploaded_at', 'created_at',
        ]
        read_only_fields = ['id', 'uploaded_at', 'created_at', 'file_url']
        extra_kwargs = {'file': {'write_only': True}}

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url if obj.file else None


class SavedClinicSerializer(serializers.Serializer):
    """Minimal clinic representation for saved-clinics list."""
    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    city = serializers.CharField()
    average_rating = serializers.FloatField()
    is_verified = serializers.BooleanField()
    logo = serializers.SerializerMethodField()

    def get_logo(self, obj):
        request = self.context.get('request')
        if obj.logo and request:
            return request.build_absolute_uri(obj.logo.url)
        return obj.logo.url if obj.logo else None
