from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import Appointment, AppointmentSlot, WaitlistEntry


@admin.register(Appointment)
class AppointmentAdmin(ModelAdmin):
    list_display = (
        'booking_reference', 'patient', 'dentist', 'clinic',
        'appointment_date', 'appointment_time', 'display_status',
        'display_payment', 'amount', 'is_emergency',
    )
    list_filter = ('status', 'payment_status', 'is_emergency', 'clinic')
    search_fields = ('booking_reference', 'patient__email', 'patient__first_name', 'dentist__full_name', 'clinic__name')
    readonly_fields = ('id', 'booking_reference', 'created_at', 'updated_at', 'cancelled_at')
    ordering = ('-appointment_date', '-appointment_time')
    date_hierarchy = 'appointment_date'

    fieldsets = (
        (_('Reference'), {'fields': ('id', 'booking_reference')}),
        (_('Parties'), {'fields': ('patient', 'dentist', 'clinic', 'service')}),
        (_('Schedule'), {'fields': ('appointment_date', 'appointment_time', 'end_time', 'duration_minutes')}),
        (_('Status'), {'fields': ('status', 'is_emergency')}),
        (_('Notes'), {'fields': ('notes', 'chief_complaint', 'dentist_notes')}),
        (_('Cancellation'), {'fields': ('cancellation_reason', 'cancelled_by', 'cancelled_at')}),
        (_('Reminders'), {'fields': ('reminder_sent_24h', 'reminder_sent_1h')}),
        (_('Payment'), {'fields': ('amount', 'payment_status')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['confirm_appointments', 'cancel_appointments', 'mark_completed', 'mark_no_show']

    @display(description=_('Status'), label={
        'pending': 'warning',
        'confirmed': 'info',
        'in_progress': 'info',
        'completed': 'success',
        'cancelled': 'danger',
        'no_show': 'danger',
    })
    def display_status(self, obj):
        return obj.status

    @display(description=_('Payment'), label={
        'pending': 'warning',
        'paid': 'success',
        'partial': 'info',
        'refunded': 'danger',
    })
    def display_payment(self, obj):
        return obj.payment_status

    def confirm_appointments(self, request, queryset):
        updated = queryset.filter(status='pending').update(status='confirmed')
        self.message_user(request, f'{updated} appointment(s) confirmed.')
    confirm_appointments.short_description = 'Confirm selected'

    def cancel_appointments(self, request, queryset):
        updated = queryset.exclude(status__in=['completed', 'cancelled']).update(status='cancelled')
        self.message_user(request, f'{updated} appointment(s) cancelled.')
    cancel_appointments.short_description = 'Cancel selected'

    def mark_completed(self, request, queryset):
        updated = queryset.filter(status='in_progress').update(status='completed')
        self.message_user(request, f'{updated} appointment(s) marked completed.')
    mark_completed.short_description = 'Mark as completed'

    def mark_no_show(self, request, queryset):
        updated = queryset.filter(status='confirmed').update(status='no_show')
        self.message_user(request, f'{updated} appointment(s) marked no-show.')
    mark_no_show.short_description = 'Mark as no-show'


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(ModelAdmin):
    list_display = ('dentist', 'date', 'start_time', 'end_time', 'display_booked', 'display_blocked')
    list_filter = ('is_booked', 'is_blocked', 'date')
    search_fields = ('dentist__full_name',)
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'date'

    @display(description=_('Booked'), boolean=True)
    def display_booked(self, obj):
        return obj.is_booked

    @display(description=_('Blocked'), boolean=True)
    def display_blocked(self, obj):
        return obj.is_blocked

    actions = ['unblock_slots']

    def unblock_slots(self, request, queryset):
        queryset.filter(is_blocked=True, is_booked=False).update(is_blocked=False)
        self.message_user(request, 'Selected slots unblocked.')
    unblock_slots.short_description = 'Unblock selected slots'


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(ModelAdmin):
    list_display = ('patient', 'clinic', 'dentist', 'preferred_date', 'preferred_time_start', 'display_notified', 'created_at')
    list_filter = ('is_notified', 'clinic')
    search_fields = ('patient__email', 'patient__first_name', 'clinic__name', 'dentist__full_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'preferred_date'

    @display(description=_('Notified'), boolean=True)
    def display_notified(self, obj):
        return obj.is_notified

    actions = ['mark_notified']

    def mark_notified(self, request, queryset):
        queryset.update(is_notified=True)
        self.message_user(request, f'{queryset.count()} entries marked notified.')
    mark_notified.short_description = 'Mark as notified'
