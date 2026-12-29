from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action, display

from utils.admin_mixins import SEO_FIELDSET, ApprovalMixin, ListField, RowsField, SEOAccessMixin

from . import tabular
from .admin_import import ImportExportMixin
from .dedupe import MergeError, merge
from .models import (
    FAQ, AppointmentRequest, Banner, ClinicSubmission, DataSource, DuplicateCandidate, HomepageSection, Location,
    Redirect, SiteConfiguration, StaticPage, Testimonial, Treatment, TreatmentPrice, VerificationHistory,
)
from .submissions import SubmissionError, approve, reject

CELL = 'style="padding:4px 16px 4px 0;vertical-align:top;text-align:left"'


def table(headings, rows):
    """A small read-only HTML table. Every value is escaped."""
    from django.utils.safestring import mark_safe
    cell = mark_safe(CELL)
    head = format_html_join('', '<th {}>{}</th>', ((cell, h) for h in headings))
    body = format_html_join('', '<tr>{}</tr>', (
        (format_html_join('', '<td {}>{}</td>', ((cell, '-' if v in (None, '', [], {}) else v) for v in row)),)
        for row in rows
    ))
    return format_html('<table><thead><tr>{}</tr></thead><tbody>{}</tbody></table>', head, body)


class PublishPermissionMixin:
    def has_publish_permission(self, request, obj=None):
        return request.user.has_perm('clinics.publish_clinic')


class ReadOnlyMixin:
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------------------------------- places and treatments


class LocationForm(forms.ModelForm):
    aliases = ListField(help_text='Other spellings people search for, separated by commas.')

    class Meta:
        model = Location
        fields = '__all__'


@admin.register(Location)
class LocationAdmin(SEOAccessMixin, ModelAdmin):
    form = LocationForm
    list_display = ('name', 'kind', 'parent', 'is_published', 'order')
    list_filter = ('kind', 'is_published')
    search_fields = ('name', 'name_ne', 'slug', 'aliases')
    list_select_related = ('parent',)
    autocomplete_fields = ('parent',)
    prepopulated_fields = {'slug': ('name',)}
    fieldsets = (
        (None, {'fields': ('name', 'name_ne', 'kind', 'parent', 'aliases', 'intro')}),
        ('Map', {'fields': ('latitude', 'longitude', 'radius_km')}),
        ('Publishing', {'fields': ('is_published', 'order')}),
        SEO_FIELDSET,
    )


class FAQInline(TabularInline):
    model = FAQ
    extra = 0
    fields = ('question', 'answer', 'is_published', 'order')


class TreatmentForm(forms.ModelForm):
    aliases = ListField(help_text='Other names people search for, separated by commas.')
    references = RowsField(('title', 'publisher', 'url'))

    class Meta:
        model = Treatment
        fields = '__all__'


@admin.register(Treatment)
class TreatmentAdmin(SEOAccessMixin, ModelAdmin):
    form = TreatmentForm
    list_display = ('name', 'category', 'is_published', 'medically_reviewed_at', 'order')
    list_filter = ('is_published', 'category')
    search_fields = ('name', 'name_ne', 'slug', 'aliases')
    autocomplete_fields = ('medically_reviewed_by',)
    prepopulated_fields = {'slug': ('name',)}
    inlines = [FAQInline]
    actions = ['publish', 'unpublish']
    fieldsets = (
        (None, {'fields': ('name', 'name_ne', 'category', 'aliases', 'summary', 'content', 'references')}),
        ('Medical review', {
            'fields': ('medically_reviewed_by', 'medically_reviewed_at'),
            'description': 'Fill in only after a dentist has actually read and approved this text.',
        }),
        ('Publishing', {'fields': ('is_published', 'order')}),
        SEO_FIELDSET,
    )

    @admin.action(description='Publish', permissions=['change'])
    def publish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=True)} published.')

    @admin.action(description='Unpublish', permissions=['change'])
    def unpublish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=False)} unpublished.')


@admin.register(TreatmentPrice)
class TreatmentPriceAdmin(PublishPermissionMixin, ApprovalMixin, ImportExportMixin, ModelAdmin):
    approval_fields = ('is_published',)
    list_display = (
        'clinic', 'treatment', 'label', 'price_type', 'price_min', 'price_max', 'is_confirmed', 'verified_on', 'is_published',
    )
    list_filter = ('is_published', 'is_confirmed', 'source_type', 'treatment')
    search_fields = ('clinic__name', 'treatment__name', 'label')
    list_select_related = ('clinic', 'treatment')
    autocomplete_fields = ('clinic', 'treatment')
    date_hierarchy = 'verified_on'
    actions = ['publish', 'unpublish', 'checked_today', 'export_csv', 'export_xlsx']
    import_columns = tabular.PRICE_COLUMNS
    import_help = (
        'One price per row. "clinic" and "treatment" are slugs. Dates look like 2026-01-31. '
        'New and changed prices wait for approval.'
    )
    import_rows = staticmethod(tabular.import_prices)
    export_rows = staticmethod(tabular.export_prices)

    @admin.action(description='Publish', permissions=['publish'])
    def publish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=True)} price(s) published.')

    @admin.action(description='Unpublish', permissions=['publish'])
    def unpublish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=False)} price(s) unpublished.')

    @admin.action(description='I checked these at their source today', permissions=['change'])
    def checked_today(self, request, queryset):
        self.message_user(request, f'{queryset.update(verified_on=timezone.localdate())} price(s) marked as checked today.')


# --------------------------------------------------------------------------- evidence


@admin.register(DataSource)
class DataSourceAdmin(ModelAdmin):
    list_display = ('clinic', 'source_type', 'external_id', 'url', 'collected_at')
    list_filter = ('source_type',)
    search_fields = ('clinic__name', 'external_id', 'url')
    list_select_related = ('clinic',)
    autocomplete_fields = ('clinic',)
    readonly_fields = ('raw',)


@admin.register(VerificationHistory)
class VerificationHistoryAdmin(ReadOnlyMixin, ModelAdmin):
    list_display = ('clinic', 'old_status', 'new_status', 'method', 'changed_by', 'created_at')
    list_filter = ('new_status', 'method')
    search_fields = ('clinic__name', 'note')
    list_select_related = ('clinic', 'changed_by')
    date_hierarchy = 'created_at'


@admin.register(DuplicateCandidate)
class DuplicateCandidateAdmin(PublishPermissionMixin, ModelAdmin):
    list_display = ('clinic', 'other', 'score', 'display_reasons', 'status')
    list_filter = ('status',)
    search_fields = ('clinic__name', 'other__name')
    list_select_related = ('clinic', 'other')
    readonly_fields = ('comparison', 'score', 'display_reasons', 'status')
    fields = readonly_fields
    actions_submit_line = ['keep_first', 'keep_second', 'not_duplicates']

    def has_add_permission(self, request):
        return False

    @display(description='Reasons')
    def display_reasons(self, obj):
        return ', '.join(obj.reasons)

    @display(description='Listings')
    def comparison(self, obj):
        names = ('name', 'address', 'municipality', 'district', 'phone', 'phone_alt', 'email', 'website', 'latitude',
                 'longitude', 'owner', 'verification_status', 'publication_status', 'total_reviews')
        link = [format_html('<a href="{}">Open</a>', reverse('admin:clinics_clinic_change', args=[c.pk]))
                for c in (obj.clinic, obj.other)]
        return table(('', 'First', 'Second'), [
            *((n.replace('_', ' '), getattr(obj.clinic, n), getattr(obj.other, n)) for n in names), ('', *link),
        ])

    def _merge(self, request, obj, keep, drop):
        if obj.status != 'open':
            return self.message_user(request, 'This pair was already settled.', messages.ERROR)
        try:
            merge(keep, drop, request.user)
        except MergeError as exc:
            return self.message_user(request, str(exc), messages.ERROR)
        self.message_user(request, f'Kept "{keep}" and hid the other listing. Its address now redirects.')

    @action(description='Merge, keep the first', permissions=['publish'])
    def keep_first(self, request, obj):
        self._merge(request, obj, obj.clinic, obj.other)

    @action(description='Merge, keep the second', permissions=['publish'])
    def keep_second(self, request, obj):
        self._merge(request, obj, obj.other, obj.clinic)

    @action(description='These are different clinics', permissions=['publish'])
    def not_duplicates(self, request, obj):
        if obj.status == 'open':
            obj.status = 'distinct'
            obj.save(update_fields=['status', 'updated_at'])


# --------------------------------------------------------------------------- incoming


@admin.register(ClinicSubmission)
class ClinicSubmissionAdmin(PublishPermissionMixin, ModelAdmin):
    list_display = ('__str__', 'kind', 'contact_name', 'contact_phone', 'display_status', 'created_at')
    list_filter = ('status', 'kind')
    search_fields = ('contact_name', 'contact_phone', 'contact_email', 'clinic__name', 'payload')
    list_select_related = ('clinic',)
    date_hierarchy = 'created_at'
    actions_submit_line = ['approve_submission', 'reject_submission']
    fieldsets = (
        (None, {'fields': ('kind', 'display_status', 'clinic', 'proposed', 'message')}),
        ('Who sent it', {
            'fields': ('contact_name', 'contact_role', 'contact_phone', 'contact_email', 'submitted_by', 'created_at'),
            'description': 'Before approving a claim, call the number already on the listing or see a registration document. '
                           'Anyone can fill in this form.',
        }),
        ('Decision', {'fields': ('review_note', 'reviewed_by', 'reviewed_at')}),
    )

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [f for _, options in self.fieldsets for f in options['fields'] if f != 'review_note']

    @display(description='Status', label={'Pending': 'warning', 'Approved': 'success', 'Rejected': 'danger'})
    def display_status(self, obj):
        return obj.get_status_display()

    @display(description='Proposed details')
    def proposed(self, obj):
        if not obj.payload:
            return '-'
        return table(('Field', 'On the site now', 'Proposed'), [
            (name.replace('_', ' '), getattr(obj.clinic, name, '') if obj.clinic else '', value)
            for name, value in obj.payload.items()
        ])

    @action(description='Approve', permissions=['publish'])
    def approve_submission(self, request, obj):
        try:
            clinic = approve(obj, request.user, obj.review_note)
        except SubmissionError as exc:
            return self.message_user(request, str(exc), messages.ERROR)
        self.message_user(request, f'Approved. "{clinic}" has been updated.')

    @action(description='Reject', permissions=['publish'])
    def reject_submission(self, request, obj):
        try:
            reject(obj, request.user, obj.review_note)
        except SubmissionError as exc:
            return self.message_user(request, str(exc), messages.ERROR)
        self.message_user(request, 'Rejected. Nothing on the site changed.')


@admin.register(AppointmentRequest)
class AppointmentRequestAdmin(ModelAdmin):
    list_display = ('reference', 'clinic', 'treatment', 'name', 'preferred_date', 'channel', 'display_status', 'created_at')
    list_filter = ('status', 'channel')
    search_fields = ('reference', 'name', 'phone', 'clinic__name')
    list_select_related = ('clinic', 'treatment')
    date_hierarchy = 'created_at'
    actions = ['mark_contacted', 'mark_spam']
    fieldsets = (
        (None, {
            'fields': ('reference', 'clinic', 'treatment', 'service_text', 'preferred_date', 'preferred_time', 'message'),
            'description': 'This is a request. It is an appointment only when the clinic has confirmed it.',
        }),
        ('Visitor', {'fields': ('name', 'phone', 'email', 'consent_at')}),
        ('Follow-up', {'fields': ('channel', 'status', 'admin_note', 'created_at')}),
    )

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [f for _, o in self.fieldsets for f in o['fields'] if f not in ('status', 'admin_note')]

    @display(description='Status', label={'New': 'warning', 'Confirmed by clinic': 'success', 'Spam': 'danger'})
    def display_status(self, obj):
        return obj.get_status_display()

    @admin.action(description='Mark as clinic contacted', permissions=['change'])
    def mark_contacted(self, request, queryset):
        self.message_user(request, f'{queryset.filter(status="new").update(status="contacted")} updated.')

    @admin.action(description='Mark as spam', permissions=['change'])
    def mark_spam(self, request, queryset):
        self.message_user(request, f'{queryset.update(status="spam")} updated.')


# --------------------------------------------------------------------------- website content


@admin.register(FAQ)
class FAQAdmin(ModelAdmin):
    list_display = ('question', 'treatment', 'location', 'clinic', 'article', 'is_published', 'order')
    list_filter = ('is_published', 'treatment')
    search_fields = ('question', 'answer')
    list_select_related = ('treatment', 'location', 'clinic', 'article')
    autocomplete_fields = ('treatment', 'location', 'clinic', 'article')


@admin.register(StaticPage)
class StaticPageAdmin(SEOAccessMixin, ModelAdmin):
    list_display = ('title', 'slug', 'is_published', 'updated_at')
    list_filter = ('is_published',)
    search_fields = ('title', 'content')
    prepopulated_fields = {'slug': ('title',)}
    fieldsets = ((None, {'fields': ('title', 'content', 'is_published')}), SEO_FIELDSET)


@admin.register(HomepageSection)
class HomepageSectionAdmin(ModelAdmin):
    list_display = ('__str__', 'heading', 'is_visible', 'order')
    list_editable = ('is_visible', 'order')
    readonly_fields = ('key',)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Banner)
class BannerAdmin(ModelAdmin):
    list_display = ('text', 'is_active', 'starts_at', 'ends_at')
    list_filter = ('is_active',)


@admin.register(Testimonial)
class TestimonialAdmin(ModelAdmin):
    list_display = ('name', 'detail', 'is_published', 'order')
    list_filter = ('is_published',)


@admin.register(SiteConfiguration)
class SiteConfigurationAdmin(ModelAdmin):
    fieldsets = (
        ('Contact details', {'fields': ('contact_email', 'contact_phone', 'contact_address', 'facebook_url', 'instagram_url')}),
        ('Search engines', {'fields': ('default_meta_title', 'default_meta_description', 'og_image', 'google_site_verification')}),
        ('Analytics', {
            'fields': ('ga4_measurement_id', 'gtm_container_id'),
            'description': 'Loaded only for visitors who accept analytics. Use one of the two, or visits are counted twice.',
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_permission(request):
            raise PermissionDenied
        return redirect('admin:directory_siteconfiguration_change', SiteConfiguration.load().pk)


@admin.register(Redirect)
class RedirectAdmin(ModelAdmin):
    list_display = ('old_path', 'new_path', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('old_path', 'new_path')
