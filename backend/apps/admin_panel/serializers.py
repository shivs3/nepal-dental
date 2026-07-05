from rest_framework import serializers
from apps.accounts.models import User
from apps.clinics.models import Clinic
from apps.reviews.models import Review
from .models import SystemSetting


class AdminUserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'full_name', 'phone', 'role', 'is_active',
            'is_verified', 'created_at', 'last_login',
        ]
        read_only_fields = ['id', 'email', 'created_at', 'last_login']


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['role', 'is_active', 'is_verified']


class AdminClinicSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    owner_name = serializers.CharField(source='owner.full_name', read_only=True)

    class Meta:
        model = Clinic
        fields = [
            'id', 'name', 'slug', 'city', 'district', 'owner_email', 'owner_name',
            'verification_status', 'is_verified', 'is_active', 'average_rating',
            'total_appointments', 'total_reviews', 'created_at',
        ]


class AdminReviewSerializer(serializers.ModelSerializer):
    patient_email = serializers.EmailField(source='patient.email', read_only=True)
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'patient_email', 'clinic_name', 'rating', 'title',
            'body', 'is_approved', 'created_at',
        ]


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ['key', 'value', 'description', 'updated_at']
        read_only_fields = ['updated_at']
