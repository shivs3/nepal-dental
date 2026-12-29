from django import forms
from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from utils.admin_mixins import ApprovalMixin, ListField, RowsField

from .models import Dentist, DentistAvailability, DentistLeave


class DentistAvailabilityInline(TabularInline):
    model = DentistAvailability
    extra = 0
    fields = ('day_of_week', 'start_time', 'end_time', 'is_available', 'slot_duration_minutes')


class DentistLeaveInline(TabularInline):
    model = DentistLeave
    extra = 0
    fields = ('start_date', 'end_date', 'reason', 'is_approved')


class DentistForm(forms.ModelForm):
    specializations = ListField()
    languages_spoken = ListField()
    qualifications = RowsField(('degree', 'institution', 'year'))

    class Meta:
        model = Dentist
        fields = '__all__'


@admin.register(Dentist)
class DentistAdmin(ApprovalMixin, ModelAdmin):
    form = DentistForm
    approval_fields = ('is_published', 'is_verified')
    list_display = (
        'full_name', 'user', 'clinic', 'gender',
        'experience_years', 'display_available', 'display_verified', 'is_published', 'is_active',
        'average_rating', 'total_reviews', 'created_at',
    )
    list_filter = ('is_published', 'gender', 'is_available', 'is_verified', 'is_active')
    list_select_related = ('user', 'clinic')
    raw_id_fields = ('user',)
    autocomplete_fields = ('clinic',)
    search_fields = ('full_name', 'user__email', 'nmcn_number', 'clinic__name')
    readonly_fields = ('id', 'average_rating', 'total_reviews', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    inlines = [DentistAvailabilityInline, DentistLeaveInline]
    date_hierarchy = 'created_at'

    fieldsets = (
        (_('Identity'), {'fields': ('id', 'user', 'clinic', 'full_name', 'slug', 'gender', 'profile_photo')}),
        (_('Professional'), {'fields': ('bio', 'specializations', 'qualifications', 'experience_years', 'nmcn_number', 'languages_spoken', 'consultation_fee', 'source_url'),
                               'description': 'Enter only what the dentist, the clinic or the council has published. Never guess.'}),
        (_('Status'), {'fields': ('is_published', 'is_available', 'is_verified', 'is_active', 'deleted_at')}),
        (_('Stats'), {'fields': ('average_rating', 'total_reviews')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['publish', 'unpublish', 'mark_verified', 'mark_available', 'mark_unavailable']

    def has_publish_permission(self, request):
        return request.user.has_perm('clinics.publish_clinic')

    @admin.action(description='Approve and publish', permissions=['publish'])
    def publish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=True)} dentist(s) published.')

    @admin.action(description='Unpublish', permissions=['publish'])
    def unpublish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=False)} dentist(s) unpublished.')

    @display(description=_('Available'), boolean=True)
    def display_available(self, obj):
        return obj.is_available

    @display(description=_('Verified'), boolean=True)
    def display_verified(self, obj):
        return obj.is_verified

    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True)
        self.message_user(request, f'{queryset.count()} dentist(s) marked as verified.')
    mark_verified.short_description = 'Mark as verified'
    mark_verified.allowed_permissions = ['publish']

    def mark_available(self, request, queryset):
        queryset.update(is_available=True)
        self.message_user(request, f'{queryset.count()} dentist(s) marked available.')
    mark_available.short_description = 'Mark as available'
    mark_available.allowed_permissions = ['change']

    def mark_unavailable(self, request, queryset):
        queryset.update(is_available=False)
        self.message_user(request, f'{queryset.count()} dentist(s) marked unavailable.')
    mark_unavailable.short_description = 'Mark as unavailable'
    mark_unavailable.allowed_permissions = ['change']


@admin.register(DentistAvailability)
class DentistAvailabilityAdmin(ModelAdmin):
    list_display = ('dentist', 'day_of_week', 'start_time', 'end_time', 'is_available', 'slot_duration_minutes')
    list_filter = ('day_of_week', 'is_available')
    search_fields = ('dentist__full_name',)
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(DentistLeave)
class DentistLeaveAdmin(ModelAdmin):
    list_display = ('dentist', 'start_date', 'end_date', 'display_approved', 'created_at')
    list_filter = ('is_approved',)
    search_fields = ('dentist__full_name', 'reason')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'start_date'

    actions = ['approve_leaves', 'reject_leaves']

    @display(description=_('Approved'), boolean=True)
    def display_approved(self, obj):
        return obj.is_approved

    def approve_leaves(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f'{queryset.count()} leave(s) approved.')
    approve_leaves.short_description = 'Approve selected leaves'
    approve_leaves.allowed_permissions = ['change']

    def reject_leaves(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f'{queryset.count()} leave(s) rejected.')
    reject_leaves.short_description = 'Reject selected leaves'
    reject_leaves.allowed_permissions = ['change']
