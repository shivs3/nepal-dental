from django import forms
from django.contrib import admin, messages
from django.shortcuts import redirect, render
from unfold.decorators import action
from unfold.widgets import UnfoldAdminFileFieldWidget, UnfoldBooleanSwitchWidget

from .tabular import FileError, read_rows


class ImportForm(forms.Form):
    file = forms.FileField(label='CSV or Excel file', widget=UnfoldAdminFileFieldWidget)
    dry_run = forms.BooleanField(
        label='Only check the file, save nothing', required=False, initial=True, widget=UnfoldBooleanSwitchWidget,
    )


class ImportExportMixin:
    """Adds "Import from file" to the list page and export actions. Set the four attributes below."""
    actions_list = ['import_file']
    import_columns = ()
    import_help = ''
    import_rows = None  # staticmethod(rows, user, dry_run) -> (Counter, errors)
    export_rows = None  # staticmethod(queryset, kind) -> HttpResponse

    @action(description='Import from file', url_path='import', icon='upload', permissions=['add', 'change'])
    def import_file(self, request):
        form = ImportForm(request.POST or None, request.FILES or None)
        stats, errors, dry_run = None, [], True
        if request.method == 'POST' and form.is_valid():
            file, dry_run = form.cleaned_data['file'], form.cleaned_data['dry_run']
            try:
                stats, errors = self.import_rows(read_rows(file, file.name), request.user, dry_run)
            except FileError as exc:
                errors = [str(exc)]
            if not errors and not dry_run:
                messages.success(request, 'Imported: ' + ', '.join(f'{n} {what}' for what, n in stats.items()))
                return redirect(f'admin:{self.opts.app_label}_{self.opts.model_name}_changelist')
        return render(request, 'admin/directory/import.html', {
            **self.admin_site.each_context(request), 'title': f'Import {self.opts.verbose_name_plural}', 'form': form,
            'opts': self.opts, 'columns': self.import_columns, 'help': self.import_help,
            'stats': dict(stats) if stats is not None and not errors else None,
            'errors': errors[:100], 'more_errors': max(0, len(errors) - 100),
        })

    @admin.action(description='Export selected as CSV', permissions=['view'])
    def export_csv(self, request, queryset):
        return self.export_rows(queryset, 'csv')

    @admin.action(description='Export selected as Excel', permissions=['view'])
    def export_xlsx(self, request, queryset):
        return self.export_rows(queryset, 'xlsx')
