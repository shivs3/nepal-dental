"""Building blocks shared by the admin screens."""
from django import forms
from unfold.widgets import UnfoldAdminTextareaWidget, UnfoldAdminTextInputWidget

from apps.clinics.hours import DAYS, day_to_text, text_to_day

SEO_FIELDS = (
    'slug', 'meta_title', 'meta_description', 'focus_keyword', 'canonical_url',
    'og_title', 'og_description', 'social_image', 'noindex',
)
SEO_FIELDSET = ('SEO', {
    'classes': ('collapse',), 'fields': SEO_FIELDS,
    'description': 'Blank fields are generated from the page. Changing the slug adds a redirect from the old address.',
})


class ListField(forms.CharField):
    """A JSON list of strings, edited as "one, two, three"."""

    def __init__(self, **kwargs):
        kwargs.setdefault('widget', UnfoldAdminTextInputWidget)
        kwargs.setdefault('help_text', 'Separate with commas.')
        super().__init__(required=False, **kwargs)

    def prepare_value(self, value):
        return ', '.join(str(v) for v in value) if isinstance(value, list) else value

    def to_python(self, value):
        return [v.strip() for v in str(value or '').split(',') if v.strip()]

    def has_changed(self, initial, data):
        return (initial or []) != self.to_python(data)


class RowsField(forms.CharField):
    """A JSON list of objects, edited as one "a | b | c" line each."""

    def __init__(self, keys, **kwargs):
        self.keys = keys
        kwargs.setdefault('widget', UnfoldAdminTextareaWidget(attrs={'rows': 5}))
        kwargs.setdefault('help_text', f'One per line: {" | ".join(keys)}')
        super().__init__(required=False, **kwargs)

    def prepare_value(self, value):
        if not isinstance(value, list):
            return value
        return '\n'.join(' | '.join(str(row.get(k, '') or '') for k in self.keys) for row in value if isinstance(row, dict))

    def to_python(self, value):
        rows = []
        for line in str(value or '').splitlines():
            if not line.strip():
                continue
            parts = [p.strip() for p in line.split('|')]
            if len(parts) > len(self.keys):
                raise forms.ValidationError(f'Too many parts in "{line}".')
            rows.append(dict(zip(self.keys, parts + [''] * len(self.keys))))
        return rows

    def has_changed(self, initial, data):
        return self.prepare_value(initial or []) != str(data or '').replace('\r\n', '\n')


class HoursField(forms.CharField):
    """Opening hours, edited as one "mon 09:00-18:00" line per day."""

    def __init__(self, **kwargs):
        kwargs.setdefault('widget', UnfoldAdminTextareaWidget(attrs={'rows': 7}))
        kwargs.setdefault('help_text', 'One day per line: "sun 09:00-18:00" or "sat closed". Leave out days you do not know.')
        super().__init__(required=False, **kwargs)

    def prepare_value(self, value):
        if not isinstance(value, dict):
            return value
        return '\n'.join(f'{d} {day_to_text(value.get(d))}' for d in DAYS if day_to_text(value.get(d)))

    def to_python(self, value):
        hours = {}
        for line in str(value or '').splitlines():
            if not line.strip():
                continue
            day, _, text = line.strip().partition(' ')
            day = day.lower().rstrip(':')[:3]
            if day not in DAYS:
                raise forms.ValidationError(f'"{line}" does not start with a day such as mon.')
            try:
                hours[day] = text_to_day(text)
            except ValueError as exc:
                raise forms.ValidationError(str(exc))
        return {d: h for d, h in hours.items() if h}

    def has_changed(self, initial, data):
        try:
            return (initial or {}) != self.to_python(data)
        except forms.ValidationError:
            return True


class SEOAccessMixin:
    """Lets someone with only the "edit SEO" permission change the SEO fields and nothing else."""

    def seo_only(self, request):
        return not super().has_change_permission(request) and request.user.has_perm('directory.edit_seo')

    def has_view_permission(self, request, obj=None):
        return super().has_view_permission(request, obj) or self.seo_only(request)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) or self.seo_only(request)

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if not self.seo_only(request):
            return fields
        shown = [f for _, options in self.get_fieldsets(request, obj) for f in options['fields']]
        return [f for f in shown if f not in SEO_FIELDS]

    def get_prepopulated_fields(self, request, obj=None):
        # A published address must not change because the title did.
        return {} if obj or self.seo_only(request) else super().get_prepopulated_fields(request, obj)

    def get_inline_instances(self, request, obj=None):
        return [] if self.seo_only(request) else super().get_inline_instances(request, obj)

    def get_actions(self, request):
        return {} if self.seo_only(request) else super().get_actions(request)


class ApprovalMixin:
    """
    Only people who may publish can set `approval_fields`. A change by anyone
    else sends the record back for approval.
    """
    approval_fields = ()

    def get_readonly_fields(self, request, obj=None):
        fields = tuple(super().get_readonly_fields(request, obj))
        return fields if request.user.has_perm('clinics.publish_clinic') else fields + tuple(self.approval_fields)

    def save_model(self, request, obj, form, change):
        hold_for_approval(request.user, obj, self.approval_fields)
        super().save_model(request, obj, form, change)


def hold_for_approval(user, obj, fields):
    if not user.has_perm('clinics.publish_clinic'):
        for field in fields:
            setattr(obj, field, False)
