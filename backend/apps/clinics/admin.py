from django.contrib import admin
from .models import Clinic, ClinicService, ClinicGallery, ClinicAmenity, ClinicVerificationDocument


class ClinicServiceInline(admin.TabularInline):
    model = ClinicService
    extra = 0
    fields = ('name', 'category', 'price_min', 'price_max', 'duration_minutes', 'is_active')


class ClinicGalleryInline(admin.TabularInline):
    model = ClinicGallery
    extra = 0
    fields = ('image', 'caption', 'is_primary', 'order')


class ClinicAmenityInline(admin.TabularInline):
    model = ClinicAmenity
    extra = 0
    fields = ('amenity_name', 'icon')


@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'owner', 'city', 'district',
        'is_verified', 'verification_status', 'is_active',
        'is_emergency_available', 'average_rating', 'total_reviews',
        'created_at',
    )
    list_filter = ('district', 'is_verified', 'verification_status', 'is_active', 'is_emergency_available', 'accepts_insurance')
    search_fields = ('name', 'owner__email', 'phone', 'registration_number', 'city')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('id', 'average_rating', 'total_reviews', 'total_appointments', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    inlines = [ClinicServiceInline, ClinicGalleryInline, ClinicAmenityInline]

    fieldsets = (
        ('Identity', {'fields': ('id', 'name', 'slug', 'description', 'owner')}),
        ('Location', {'fields': ('address', 'city', 'district', 'latitude', 'longitude')}),
        ('Contact', {'fields': ('phone', 'email', 'website')}),
        ('Media', {'fields': ('logo', 'cover_image')}),
        ('Status', {'fields': ('is_active', 'is_verified', 'verification_status', 'deleted_at')}),
        ('Details', {'fields': ('established_year', 'registration_number', 'opening_hours', 'services_offered', 'specializations')}),
        ('Facilities', {'fields': ('accepts_insurance', 'parking_available', 'is_emergency_available', 'emergency_hours_start', 'emergency_hours_end')}),
        ('Payments', {'fields': ('khalti_merchant_id', 'esewa_merchant_code', 'bank_details')}),
        ('Stats', {'fields': ('average_rating', 'total_reviews', 'total_appointments')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['mark_verified', 'mark_rejected']

    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True, verification_status='verified')
        self.message_user(request, 'Selected clinics marked as verified.')
    mark_verified.short_description = 'Mark selected clinics as verified'

    def mark_rejected(self, request, queryset):
        queryset.update(is_verified=False, verification_status='rejected')
        self.message_user(request, 'Selected clinics marked as rejected.')
    mark_rejected.short_description = 'Mark selected clinics as rejected'


@admin.register(ClinicService)
class ClinicServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'clinic', 'category', 'price_min', 'price_max', 'duration_minutes', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'clinic__name')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(ClinicGallery)
class ClinicGalleryAdmin(admin.ModelAdmin):
    list_display = ('clinic', 'caption', 'is_primary', 'order', 'created_at')
    list_filter = ('is_primary',)
    search_fields = ('clinic__name', 'caption')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(ClinicVerificationDocument)
class ClinicVerificationDocumentAdmin(admin.ModelAdmin):
    list_display = ('clinic', 'document_type', 'uploaded_at', 'verified_at', 'verified_by')
    list_filter = ('document_type',)
    search_fields = ('clinic__name',)
    readonly_fields = ('id', 'uploaded_at', 'created_at', 'updated_at')
