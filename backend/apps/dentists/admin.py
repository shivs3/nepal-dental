from django.contrib import admin
from .models import Dentist, DentistAvailability, DentistLeave


class DentistAvailabilityInline(admin.TabularInline):
    model = DentistAvailability
    extra = 0
    fields = ('day_of_week', 'start_time', 'end_time', 'is_available', 'slot_duration_minutes')


class DentistLeaveInline(admin.TabularInline):
    model = DentistLeave
    extra = 0
    fields = ('start_date', 'end_date', 'reason', 'is_approved')


@admin.register(Dentist)
class DentistAdmin(admin.ModelAdmin):
    list_display = (
        'full_name', 'user', 'clinic', 'gender',
        'experience_years', 'is_available', 'is_verified', 'is_active',
        'average_rating', 'total_reviews', 'created_at',
    )
    list_filter = ('gender', 'is_available', 'is_verified', 'is_active')
    search_fields = ('full_name', 'user__email', 'nmcn_number', 'clinic__name')
    readonly_fields = ('id', 'average_rating', 'total_reviews', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    inlines = [DentistAvailabilityInline, DentistLeaveInline]

    fieldsets = (
        ('Identity', {'fields': ('id', 'user', 'clinic', 'full_name', 'gender', 'profile_photo')}),
        ('Professional', {'fields': ('bio', 'specializations', 'qualifications', 'experience_years', 'nmcn_number', 'languages_spoken', 'consultation_fee')}),
        ('Status', {'fields': ('is_available', 'is_verified', 'is_active', 'deleted_at')}),
        ('Stats', {'fields': ('average_rating', 'total_reviews')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['mark_verified', 'mark_unavailable', 'mark_available']

    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True)
        self.message_user(request, 'Selected dentists marked as verified.')
    mark_verified.short_description = 'Mark selected dentists as verified'

    def mark_unavailable(self, request, queryset):
        queryset.update(is_available=False)
        self.message_user(request, 'Selected dentists marked unavailable.')
    mark_unavailable.short_description = 'Mark as unavailable'

    def mark_available(self, request, queryset):
        queryset.update(is_available=True)
        self.message_user(request, 'Selected dentists marked available.')
    mark_available.short_description = 'Mark as available'


@admin.register(DentistAvailability)
class DentistAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('dentist', 'day_of_week', 'start_time', 'end_time', 'is_available', 'slot_duration_minutes')
    list_filter = ('day_of_week', 'is_available')
    search_fields = ('dentist__full_name',)
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(DentistLeave)
class DentistLeaveAdmin(admin.ModelAdmin):
    list_display = ('dentist', 'start_date', 'end_date', 'is_approved', 'created_at')
    list_filter = ('is_approved',)
    search_fields = ('dentist__full_name', 'reason')
    readonly_fields = ('id', 'created_at', 'updated_at')

    actions = ['approve_leaves']

    def approve_leaves(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, 'Selected leaves approved.')
    approve_leaves.short_description = 'Approve selected leaves'
