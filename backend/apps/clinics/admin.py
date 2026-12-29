from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from unfold.widgets import UnfoldAdminSelectWidget, UnfoldAdminTextInputWidget

from apps.dentists.models import Dentist
from apps.directory import dedupe, tabular
from apps.directory.admin import FAQInline
from apps.directory.admin_import import ImportExportMixin
from apps.directory.models import DataSource, TreatmentPrice, VerificationHistory
from utils.admin_mixins import SEO_FIELDSET, ApprovalMixin, HoursField, ListField, SEOAccessMixin, hold_for_approval

from .approval import approve_clinic_service, approve_image
from .models import Clinic, ClinicAmenity, ClinicGallery, ClinicService, ClinicVerificationDocument


# Changes to these by someone who may not publish wait for approval.
APPROVAL = {ClinicService: ('is_approved',), ClinicGallery: ('is_approved',), TreatmentPrice: ('is_published',)}


class HeldInline(TabularInline):
    """Shows the approval tick box only to people who may publish."""
    extra = 0

    def get_readonly_fields(self, request, obj=None):
        fields = tuple(super().get_readonly_fields(request, obj))
        return fields if request.user.has_perm('clinics.publish_clinic') else fields + APPROVAL[self.model]


class ClinicServiceInline(HeldInline):
    model = ClinicService
    fields = ('name', 'treatment', 'category', 'is_confirmed', 'source_url', 'is_approved', 'is_active')
    autocomplete_fields = ('treatment',)


class TreatmentPriceInline(HeldInline):
    model = TreatmentPrice
    fields = (
        'treatment', 'label', 'price_type', 'price_min', 'price_max', 'unit', 'conditions', 'consultation_included',
        'source_type', 'source_url', 'is_confirmed', 'verified_on', 'is_published',
    )
    autocomplete_fields = ('treatment',)


class ClinicGalleryInline(HeldInline):
    model = ClinicGallery
    fields = ('image', 'caption', 'purpose', 'rights_note', 'is_primary', 'is_approved', 'order')


class ClinicAmenityInline(TabularInline):
    model = ClinicAmenity
    extra = 0
    fields = ('amenity_name', 'icon')


class DentistInline(TabularInline):
    model = Dentist
    extra = 0
    fields = readonly_fields = ('full_name', 'nmcn_number', 'is_published')
    show_change_link = True
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class DataSourceInline(TabularInline):
    model = DataSource
    extra = 0
    fields = ('source_type', 'url', 'licence', 'collected_at')


class VerificationHistoryInline(TabularInline):
    model = VerificationHistory
    extra = 0
    fields = readonly_fields = ('created_at', 'old_status', 'new_status', 'method', 'note', 'changed_by')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class DocumentInline(TabularInline):
    model = ClinicVerificationDocument
    extra = 0
    fields = ('document_type', 'file', 'notes', 'verified_at', 'verified_by')
    readonly_fields = ('verified_at', 'verified_by')


class ClinicForm(forms.ModelForm):
    opening_hours = HoursField()
    services_offered = ListField(help_text='Old category keys, separated by commas. Prefer the services table below.')
    specializations = ListField()
    verification_method = forms.ChoiceField(
        choices=[('', '---------')] + [m for m in VerificationHistory.METHODS if m[0] != 'system'], required=False,
        widget=UnfoldAdminSelectWidget, help_text='How you checked. Needed when you change the verification status.',
    )
    verification_note = forms.CharField(required=False, widget=UnfoldAdminTextInputWidget)

    class Meta:
        model = Clinic
        fields = '__all__'

    def clean(self):
        data = super().clean()
        if (
            'verification_status' in self.changed_data and 'verification_method' in self.fields
            and data.get('verification_status') in ('verified', 'partially_verified')
            and not data.get('verification_method')
        ):
            self.add_error('verification_method', 'Say how you checked this clinic.')
        return data


@admin.register(Clinic)
class ClinicAdmin(SEOAccessMixin, ImportExportMixin, ModelAdmin):
    form = ClinicForm
    list_display = (
        'name', 'municipality', 'district', 'phone', 'display_verification', 'display_publication',
        'is_active', 'average_rating', 'total_reviews', 'last_verified_at', 'created_at',
    )
    list_filter = (
        'publication_status', 'verification_status', 'is_active', 'province', 'district', 'is_featured',
        'accepts_online_requests', 'is_emergency_available', 'accepts_insurance', 'data_sources__source_type',
    )
    search_fields = ('name', 'name_ne', 'slug', 'owner__email', 'phone', 'registration_number', 'city', 'municipality')
    readonly_fields = (
        'id', 'is_verified', 'last_verified_at', 'average_rating', 'total_reviews', 'total_appointments',
        'created_at', 'updated_at',
    )
    autocomplete_fields = ('owner', 'location')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    inlines = [
        ClinicServiceInline, TreatmentPriceInline, ClinicGalleryInline, ClinicAmenityInline, DentistInline, FAQInline,
        DocumentInline, DataSourceInline, VerificationHistoryInline,
    ]
    actions = [
        'publish', 'unpublish', 'needs_update', 'deactivate', 'reactivate', 'find_duplicates', 'export_csv', 'export_xlsx',
    ]
    fieldsets = (
        (_('Identity'), {'fields': ('id', 'name', 'name_ne', 'description', 'owner')}),
        (_('Location'), {'fields': (
            'address', 'area', 'ward', 'municipality', 'city', 'district', 'province', 'postal_code', 'location',
            'latitude', 'longitude',
        )}),
        (_('Contact'), {'fields': (
            'phone', 'phone_alt', 'whatsapp', 'email', 'website', 'facebook_url', 'instagram_url', 'google_maps_url',
            'booking_url', 'accepts_online_requests',
        )}),
        (_('Opening hours'), {'fields': ('opening_hours',)}),
        (_('Media'), {'fields': ('logo', 'cover_image')}),
        (_('Publishing'), {'fields': ('publication_status', 'is_active', 'is_featured', 'deleted_at')}),
        (_('Verification'), {
            'fields': ('verification_status', 'verification_method', 'verification_note', 'is_verified', 'last_verified_at'),
            'description': 'Finding a clinic online does not make it verified. Verify only what you have checked yourself.',
        }),
        (_('Details'), {'fields': ('established_year', 'registration_number', 'services_offered', 'specializations')}),
        (_('Facilities'), {'fields': (
            'accepts_insurance', 'parking_available', 'is_emergency_available', 'emergency_hours_start', 'emergency_hours_end',
        )}),
        (_('Payments'), {'fields': ('khalti_merchant_id', 'esewa_merchant_code', 'bank_details')}),
        SEO_FIELDSET,
        (_('Stats'), {'fields': ('average_rating', 'total_reviews', 'total_appointments')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )
    import_columns = tabular.CLINIC_COLUMNS
    import_help = (
        'One clinic per row. A row with a "slug" updates that clinic, and its empty cells change nothing. '
        'Other rows are added and wait for review. Hours look like "09:00-18:00" or "closed". '
        'Separate treatment slugs with ;. The last three columns are only for reading.'
    )
    import_rows = staticmethod(tabular.import_clinics)
    export_rows = staticmethod(tabular.export_clinics)

    # --- who may do what

    def has_publish_permission(self, request):
        return request.user.has_perm('clinics.publish_clinic')

    def has_verify_permission(self, request):
        return request.user.has_perm('clinics.verify_clinic')

    def get_fieldsets(self, request, obj=None):
        result = []
        for title, options in super().get_fieldsets(request, obj):
            fields = options['fields']
            if 'bank_details' in fields and not request.user.has_perm('payments.view_payment'):
                continue
            if not self.has_verify_permission(request) or self.seo_only(request):
                fields = tuple(f for f in fields if f not in ('verification_method', 'verification_note'))
            result.append((title, {**options, 'fields': fields}))
        return result

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not self.has_publish_permission(request):
            fields += ['publication_status', 'is_featured', 'is_active', 'deleted_at']
        if not self.has_verify_permission(request):
            fields.append('verification_status')
        if not request.user.has_perm('accounts.view_user'):
            fields.append('owner')
        return list(dict.fromkeys(fields))

    # --- saving

    def save_model(self, request, obj, form, change):
        obj._changed_by = request.user
        obj._verification_method = form.cleaned_data.get('verification_method') or 'system'
        obj._verification_note = form.cleaned_data.get('verification_note', '')
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        for item in formset.save(commit=False):
            hold_for_approval(request.user, item, APPROVAL.get(type(item), ()))
            item.save()
        for item in formset.deleted_objects:
            item.delete()
        formset.save_m2m()

    def _each(self, request, queryset, **values):
        for clinic in queryset:
            for field, value in values.items():
                setattr(clinic, field, value)
            clinic._changed_by = request.user
            clinic.save()
        self.message_user(request, f'{len(queryset)} clinic(s) updated.')

    # --- list and form display

    @display(description=_('Verification'), label={
        'Verified': 'success', 'Partially verified': 'info', 'Pending review': 'warning', 'Needs update': 'warning',
        'Rejected': 'danger', 'Inactive': 'danger',
    })
    def display_verification(self, obj):
        return obj.get_verification_status_display()

    @display(description=_('Publication'), label={'Published': 'success', 'Pending review': 'warning', 'Rejected': 'danger'})
    def display_publication(self, obj):
        return obj.get_publication_status_display()

    # --- actions. Verification needs a method and a note, so it is done on the clinic's own page.

    @admin.action(description='Approve and publish', permissions=['publish'])
    def publish(self, request, queryset):
        self._each(request, queryset, publication_status='published')

    @admin.action(description='Unpublish (back to review)', permissions=['publish'])
    def unpublish(self, request, queryset):
        self._each(request, queryset, publication_status='pending_review')

    @admin.action(description='Mark as needing an update', permissions=['verify'])
    def needs_update(self, request, queryset):
        self._each(request, queryset, verification_status='needs_update')

    @admin.action(description='Deactivate (hide from the site)', permissions=['publish'])
    def deactivate(self, request, queryset):
        self._each(request, queryset, is_active=False)

    @admin.action(description='Reactivate', permissions=['publish'])
    def reactivate(self, request, queryset):
        self._each(request, queryset, is_active=True, deleted_at=None)

    @admin.action(description='Look for duplicates among these', permissions=['change'])
    def find_duplicates(self, request, queryset):
        found = dedupe.scan(queryset.filter(deleted_at__isnull=True))
        self.message_user(request, f'{found} new possible duplicate(s). See "Possible duplicates".')


@admin.register(ClinicService)
class ClinicServiceAdmin(ApprovalMixin, ModelAdmin):
    approval_fields = ('is_approved',)
    list_display = ('name', 'clinic', 'treatment', 'price_min', 'price_max', 'is_confirmed', 'is_approved', 'is_active')
    list_filter = ('is_approved', 'is_confirmed', 'category', 'is_active')
    search_fields = ('name', 'clinic__name')
    list_select_related = ('clinic', 'treatment')
    autocomplete_fields = ('clinic', 'treatment')
    readonly_fields = ('id', 'created_at', 'updated_at')
    actions = ['approve', 'approve_from_clinic']

    def has_publish_permission(self, request):
        return request.user.has_perm('clinics.publish_clinic')

    @admin.action(description='Approve', permissions=['publish'])
    def approve(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_approved=True)} service(s) approved.')

    @admin.action(description='Approve as sent by the clinic, and publish the prices', permissions=['publish'])
    def approve_from_clinic(self, request, queryset):
        done = prices = 0
        for service in queryset.select_related('clinic', 'treatment'):
            if not service.clinic.owner_id:
                self.message_user(request, f'{service}: nobody has claimed this clinic, so it did not send this.', messages.ERROR)
                continue
            try:
                prices += approve_clinic_service(service) is not None
                done += 1
            except ValidationError as exc:
                self.message_user(request, f'{service}: {"; ".join(exc.messages)}', messages.ERROR)
        self.message_user(request, f'{done} service(s) approved, {prices} price(s) published.')


@admin.register(ClinicGallery)
class ClinicGalleryAdmin(ApprovalMixin, ModelAdmin):
    approval_fields = ('is_approved',)
    list_display = ('clinic', 'caption', 'purpose', 'rights_note', 'is_approved', 'is_primary', 'order', 'created_at')
    list_filter = ('is_approved', 'purpose', 'is_primary')
    search_fields = ('clinic__name', 'caption')
    list_select_related = ('clinic',)
    autocomplete_fields = ('clinic',)
    readonly_fields = ('id', 'created_at', 'updated_at')
    actions = ['approve']

    def has_publish_permission(self, request):
        return request.user.has_perm('clinics.publish_clinic')

    @admin.action(description='Approve (puts a proposed logo or cover in place)', permissions=['publish'])
    def approve(self, request, queryset):
        images = list(queryset.select_related('clinic'))
        for image in images:
            approve_image(image)
        self.message_user(request, f'{len(images)} image(s) approved.')


@admin.register(ClinicVerificationDocument)
class ClinicVerificationDocumentAdmin(ModelAdmin):
    list_display = ('clinic', 'document_type', 'uploaded_at', 'verified_at', 'verified_by')
    list_filter = ('document_type', ('verified_at', admin.EmptyFieldListFilter))
    search_fields = ('clinic__name',)
    autocomplete_fields = ('clinic',)
    readonly_fields = ('id', 'uploaded_at', 'created_at', 'updated_at', 'verified_at', 'verified_by')
    actions = ['mark_checked']

    def has_verify_permission(self, request):
        return request.user.has_perm('clinics.verify_clinic')

    @admin.action(description='I have checked these documents', permissions=['verify'])
    def mark_checked(self, request, queryset):
        count = queryset.update(verified_at=timezone.now(), verified_by=request.user)
        self.message_user(request, f'{count} document(s) marked as checked. Set the clinic\'s own status on its page.')
