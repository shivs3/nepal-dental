from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import EmergencyRequest, EmergencyClinic


@admin.register(EmergencyRequest)
class EmergencyRequestAdmin(ModelAdmin):
    list_display = (
        'patient_name', 'patient_phone', 'display_urgency', 'display_status',
        'assigned_clinic', 'assigned_dentist', 'created_at',
    )
    list_filter = ('urgency_level', 'status')
    search_fields = ('patient_name', 'patient_phone', 'description', 'location_text', 'patient__email')
    readonly_fields = ('id', 'created_at', 'updated_at', 'resolved_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'

    fieldsets = (
        (_('Patient'), {'fields': ('id', 'patient', 'patient_name', 'patient_phone')}),
        (_('Emergency Details'), {'fields': ('description', 'urgency_level', 'status')}),
        (_('Location'), {'fields': ('location_text', 'latitude', 'longitude')}),
        (_('Assignment'), {'fields': ('assigned_clinic', 'assigned_dentist')}),
        (_('Resolution'), {'fields': ('resolution_notes', 'resolved_at')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['mark_assigned', 'mark_in_progress', 'mark_resolved']

    @display(description=_('Urgency'), label={
        'critical': 'danger',
        'high': 'warning',
        'medium': 'info',
    })
    def display_urgency(self, obj):
        return obj.urgency_level

    @display(description=_('Status'), label={
        'pending': 'warning',
        'assigned': 'info',
        'in_progress': 'info',
        'resolved': 'success',
    })
    def display_status(self, obj):
        return obj.status

    def mark_assigned(self, request, queryset):
        queryset.filter(status='pending').update(status='assigned')
        self.message_user(request, f'{queryset.count()} request(s) marked as assigned.')
    mark_assigned.short_description = 'Mark as assigned'

    def mark_in_progress(self, request, queryset):
        queryset.filter(status='assigned').update(status='in_progress')
        self.message_user(request, f'{queryset.count()} request(s) marked in progress.')
    mark_in_progress.short_description = 'Mark as in progress'

    def mark_resolved(self, request, queryset):
        from django.utils import timezone
        queryset.exclude(status='resolved').update(status='resolved', resolved_at=timezone.now())
        self.message_user(request, f'{queryset.count()} request(s) marked resolved.')
    mark_resolved.short_description = 'Mark as resolved'


@admin.register(EmergencyClinic)
class EmergencyClinicAdmin(ModelAdmin):
    list_display = ('clinic', 'emergency_phone', 'display_24h', 'response_time_minutes')
    search_fields = ('clinic__name', 'emergency_phone')

    @display(description=_('24 Hours'), boolean=True)
    def display_24h(self, obj):
        return obj.is_24_hours

    fieldsets = (
        (_('Clinic'), {'fields': ('clinic',)}),
        (_('Emergency Contact'), {'fields': ('emergency_phone', 'is_24_hours', 'response_time_minutes')}),
        (_('Services'), {'fields': ('emergency_services',)}),
    )
