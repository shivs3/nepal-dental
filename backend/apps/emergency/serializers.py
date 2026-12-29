from rest_framework import serializers
from .models import EmergencyRequest, EmergencyClinic


class EmergencyRequestSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    urgency_display = serializers.CharField(source='get_urgency_level_display', read_only=True)
    assigned_clinic_name = serializers.SerializerMethodField()
    assigned_dentist_name = serializers.SerializerMethodField()

    class Meta:
        model = EmergencyRequest
        fields = [
            'id', 'patient_name', 'patient_phone', 'description',
            'location_text', 'latitude', 'longitude',
            'urgency_level', 'urgency_display',
            'status', 'status_display',
            'assigned_clinic', 'assigned_clinic_name',
            'assigned_dentist', 'assigned_dentist_name',
            'resolution_notes', 'created_at', 'resolved_at',
        ]
        read_only_fields = [
            'id', 'status', 'status_display', 'urgency_display',
            'assigned_clinic', 'assigned_clinic_name',
            'assigned_dentist', 'assigned_dentist_name',
            'resolution_notes', 'created_at', 'resolved_at',
        ]

    def get_assigned_clinic_name(self, obj):
        if obj.assigned_clinic:
            return obj.assigned_clinic.name
        return None

    def get_assigned_dentist_name(self, obj):
        if obj.assigned_dentist and hasattr(obj.assigned_dentist, 'user'):
            return obj.assigned_dentist.full_name
        return None


class EmergencyRequestUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyRequest
        fields = ['status', 'assigned_clinic', 'assigned_dentist', 'resolution_notes']


class EmergencyClinicSerializer(serializers.ModelSerializer):
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    clinic_id = serializers.UUIDField(source='clinic.id', read_only=True)
    clinic_slug = serializers.CharField(source='clinic.slug', read_only=True)
    clinic_city = serializers.CharField(source='clinic.city', read_only=True)
    clinic_address = serializers.CharField(source='clinic.address', read_only=True)
    clinic_phone = serializers.CharField(source='clinic.phone', read_only=True)
    clinic_average_rating = serializers.FloatField(source='clinic.average_rating', read_only=True)
    distance_km = serializers.FloatField(read_only=True, required=False, default=None)

    class Meta:
        model = EmergencyClinic
        fields = [
            'id', 'clinic_id', 'clinic_slug', 'clinic_name', 'clinic_city', 'clinic_address', 'clinic_phone',
            'clinic_average_rating',
            'emergency_phone', 'is_24_hours', 'emergency_services',
            'response_time_minutes', 'distance_km',
        ]
