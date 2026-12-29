from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from .models import UserProfile, MedicalHistory, PatientDocument


@admin.register(UserProfile)
class UserProfileAdmin(ModelAdmin):
    list_display = ('user', 'gender', 'blood_group', 'city', 'insurance_provider', 'created_at')
    list_filter = ('gender', 'blood_group', 'city')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'emergency_contact_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    filter_horizontal = ('saved_clinics',)
    date_hierarchy = 'created_at'

    fieldsets = (
        (_('User'), {'fields': ('id', 'user')}),
        (_('Personal'), {'fields': ('date_of_birth', 'gender', 'blood_group')}),
        (_('Medical'), {'fields': ('allergies', 'medical_conditions')}),
        (_('Emergency Contact'), {'fields': ('emergency_contact_name', 'emergency_contact_phone')}),
        (_('Location'), {'fields': ('address', 'city')}),
        (_('Insurance'), {'fields': ('insurance_provider', 'insurance_number')}),
        (_('Saved Clinics'), {'fields': ('saved_clinics',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(MedicalHistory)
class MedicalHistoryAdmin(ModelAdmin):
    list_display = ('user', 'title', 'date', 'doctor_name', 'clinic_name', 'is_active', 'created_at')
    list_filter = ('is_active', 'date')
    search_fields = ('user__email', 'title', 'doctor_name', 'clinic_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'date'


@admin.register(PatientDocument)
class PatientDocumentAdmin(ModelAdmin):
    list_display = ('user', 'title', 'document_type', 'uploaded_at', 'is_active')
    list_filter = ('document_type', 'is_active')
    search_fields = ('user__email', 'title')
    readonly_fields = ('id', 'uploaded_at', 'created_at', 'updated_at')
