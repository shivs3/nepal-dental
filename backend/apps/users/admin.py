from django.contrib import admin
from .models import UserProfile, MedicalHistory, PatientDocument


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'gender', 'blood_group', 'city', 'created_at')
    list_filter = ('gender', 'blood_group', 'city')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'emergency_contact_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    filter_horizontal = ('saved_clinics',)

    fieldsets = (
        ('User', {'fields': ('id', 'user')}),
        ('Personal', {'fields': ('date_of_birth', 'gender', 'blood_group')}),
        ('Medical', {'fields': ('allergies', 'medical_conditions')}),
        ('Emergency Contact', {'fields': ('emergency_contact_name', 'emergency_contact_phone')}),
        ('Location', {'fields': ('address', 'city')}),
        ('Insurance', {'fields': ('insurance_provider', 'insurance_number')}),
        ('Saved Clinics', {'fields': ('saved_clinics',)}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(MedicalHistory)
class MedicalHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'date', 'doctor_name', 'clinic_name', 'is_active', 'created_at')
    list_filter = ('is_active', 'date')
    search_fields = ('user__email', 'title', 'doctor_name', 'clinic_name')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(PatientDocument)
class PatientDocumentAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'document_type', 'uploaded_at', 'is_active')
    list_filter = ('document_type', 'is_active')
    search_fields = ('user__email', 'title')
    readonly_fields = ('id', 'uploaded_at', 'created_at', 'updated_at')
