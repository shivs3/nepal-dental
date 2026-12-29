"""CSV and Excel import and export of clinics and prices."""
import csv
import datetime
import io
from collections import Counter
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone

from apps.clinics.hours import DAYS, day_to_text, text_to_day
from apps.clinics.models import Clinic

from .importing import URL_FIELDS, clean_email, clean_url, import_records
from .models import Treatment, TreatmentPrice
from .phones import to_e164

MAX_BYTES, MAX_ROWS = 5 * 1024 * 1024, 5000

TEXT = ('name', 'name_ne', 'description', 'address', 'area', 'ward', 'municipality', 'city', 'postal_code')
PHONES = ('phone', 'phone_alt', 'whatsapp')
CLINIC_COLUMNS = (
    'slug', *TEXT, 'province', 'district', 'latitude', 'longitude', *PHONES, 'email', *URL_FIELDS,
    *(f'hours_{d}' for d in DAYS), 'treatments', 'source_url',
    # Written on export for reference; ignored on import.
    'verification_status', 'publication_status', 'last_verified_at',
)
PRICE_COLUMNS = (
    'clinic', 'treatment', 'label', 'price_type', 'price_min', 'price_max', 'currency', 'unit', 'conditions',
    'consultation_included', 'source_type', 'source_url', 'is_confirmed', 'verified_on',
)


class FileError(Exception):
    pass


# ------------------------------------------------------------------- reading


def read_rows(file, name):
    """A list of {column: text} from an uploaded .csv or .xlsx file."""
    if file.size > MAX_BYTES:
        raise FileError('The file is larger than 5 MB.')
    if name.lower().endswith('.csv'):
        try:
            text = file.read().decode('utf-8-sig')
        except UnicodeDecodeError:
            raise FileError('Save the CSV file as UTF-8 and try again.')
        table = csv.reader(io.StringIO(text))
    elif name.lower().endswith('.xlsx'):
        from openpyxl import load_workbook
        try:
            book = load_workbook(file, read_only=True, data_only=True)
        except Exception:  # openpyxl raises many kinds of error for a damaged file.
            raise FileError('This is not a readable Excel file.')
        table = book.worksheets[0].iter_rows(values_only=True)
    else:
        raise FileError('Choose a .csv or .xlsx file.')

    rows, header = [], None
    for cells in table:
        cells = [_text(c) for c in cells]
        if header is None:
            header = [c.lower().replace(' ', '_') for c in cells]
            continue
        if any(cells):
            rows.append(dict(zip(header, cells)))
        if len(rows) > MAX_ROWS:
            raise FileError(f'Import at most {MAX_ROWS} rows at a time.')
    if not rows:
        raise FileError('The file has no rows.')
    return rows


def _text(value):
    if value is None:
        return ''
    if isinstance(value, datetime.datetime):
        value = value.date()
    if isinstance(value, float) and value.is_integer():
        value = int(value)  # Excel stores 9841234567 as 9841234567.0
    text = str(value).strip()
    # The quote export adds so that spreadsheets do not run a cell as a formula.
    return text[1:] if text[:1] == "'" and text[1:2] in tuple('=+-@') else text


def _check_columns(rows, allowed, needed):
    header = set(rows[0]) - {''}
    if missing := set(needed) - header:
        raise FileError(f'Missing column: {", ".join(sorted(missing))}.')
    if unknown := header - set(allowed):
        raise FileError(f'Unknown column: {", ".join(sorted(unknown))}.')


class _Rollback(Exception):
    pass


def _run(work, dry_run):
    """Run `work` in one transaction; undo it when only checking or when any row is wrong."""
    result = {}
    try:
        with transaction.atomic():
            stats, errors = work()
            result.update(stats=stats, errors=errors)
            if dry_run or errors:
                raise _Rollback
    except _Rollback:
        pass
    return result['stats'], result['errors']


# ------------------------------------------------------------------- clinics


def _clinic_changes(row):
    """Values from a row that names an existing clinic. Empty cells change nothing."""
    changes = {f: row[f] for f in TEXT if row.get(f)}
    for field in PHONES:
        if row.get(field):
            changes[field] = to_e164(row[field])
            if not changes[field]:
                raise ValueError(f'{field} "{row[field]}" is not a valid number')
    if row.get('email'):
        changes['email'] = clean_email(row['email'])
        if not changes['email']:
            raise ValueError('the email address is not valid')
    for field in URL_FIELDS:
        if row.get(field):
            changes[field] = clean_url(row[field])
            if not changes[field]:
                raise ValueError(f'{field} is not a valid link')
    for field, low, high in (('latitude', 26, 31), ('longitude', 80, 89)):
        if row.get(field):
            try:
                changes[field] = Decimal(row[field]).quantize(Decimal('1.0000000'))
            except InvalidOperation:
                raise ValueError(f'{field} is not a number')
            if not low <= changes[field] <= high:
                raise ValueError(f'{field} is outside Nepal')
    return changes


def _hours(row):
    hours = {d: text_to_day(row.get(f'hours_{d}')) for d in DAYS}
    return {d: h for d, h in hours.items() if h}


def import_clinics(rows, user=None, dry_run=True):
    """
    Rows with a `slug` update that clinic; the rest are added and wait for review.
    Returns (Counter, [error]). Nothing is saved when there are errors.
    """
    _check_columns(rows, CLINIC_COLUMNS, ['name'])

    def work():
        stats, errors, new = Counter(), [], []
        for number, row in enumerate(rows, 2):
            try:
                hours = _hours(row)
                changes = _clinic_changes(row)
                if not row.get('slug'):
                    if not row.get('name'):
                        raise ValueError('the clinic has no name')
                    source = row.get('source_url', '')
                    new.append({
                        **row, **changes, 'opening_hours': hours, 'district_name': row.get('district', ''),
                        'treatments': [t.strip() for t in row.get('treatments', '').split(';') if t.strip()],
                        'source': {'source_type': 'import', 'url': clean_url(source), 'raw': row},
                    })
                    continue
                clinic = Clinic.objects.filter(slug=row['slug'], deleted_at__isnull=True).first()
                if clinic is None:
                    raise ValueError(f'no clinic has the slug "{row["slug"]}"')
                if hours:
                    changes['opening_hours'] = {**(clinic.opening_hours or {}), **hours}
                changes = {f: v for f, v in changes.items() if getattr(clinic, f) != v}
                for field, value in changes.items():
                    setattr(clinic, field, value)
                if changes:
                    clinic.full_clean(exclude=['owner'])
                    clinic._changed_by = user
                    clinic.save()
                stats['updated' if changes else 'unchanged'] += 1
            except ValidationError as exc:
                errors.append(f'Row {number}: {"; ".join(exc.messages)}')
            except ValueError as exc:
                errors.append(f'Row {number}: {exc}')
        if new and not errors:
            added = import_records(new)
            added.pop('read', None)
            stats.update(added)
        return stats, errors
    return _run(work, dry_run)


def export_clinics(queryset, kind):
    clinics = queryset.prefetch_related('services__treatment', 'data_sources')
    rows = []
    for clinic in clinics:
        row = {f: getattr(clinic, f) for f in CLINIC_COLUMNS if hasattr(clinic, f)}
        row.update({f'hours_{d}': day_to_text((clinic.opening_hours or {}).get(d)) for d in DAYS})
        row['treatments'] = ';'.join(s.treatment.slug for s in clinic.services.all() if s.treatment and s.is_confirmed)
        row['source_url'] = next((s.url for s in clinic.data_sources.all() if s.url), '')
        if clinic.last_verified_at:
            row['last_verified_at'] = timezone.localtime(clinic.last_verified_at).date()
        rows.append(row)
    return _write(rows, CLINIC_COLUMNS, 'clinics', kind)


# ------------------------------------------------------------------- prices


def _yes_no(value, column):
    value = value.lower()
    if value in ('', 'unknown'):
        return None
    if value in ('yes', 'true', '1'):
        return True
    if value in ('no', 'false', '0'):
        return False
    raise ValueError(f'{column} must be yes, no or empty')


def import_prices(rows, user=None, dry_run=True):
    """
    Add or update prices. A price is the same one when clinic, treatment, label and
    source link match. New and changed prices wait for approval.
    """
    _check_columns(rows, PRICE_COLUMNS, ['clinic', 'treatment', 'source_type', 'verified_on'])

    def work():
        stats, errors = Counter(), []
        clinics = {c.slug: c for c in Clinic.objects.filter(deleted_at__isnull=True)}
        treatments = {t.slug: t for t in Treatment.objects.all()}
        for number, row in enumerate(rows, 2):
            try:
                clinic, treatment = clinics.get(row['clinic']), treatments.get(row['treatment'])
                if clinic is None:
                    raise ValueError(f'no clinic has the slug "{row["clinic"]}"')
                if treatment is None:
                    raise ValueError(f'no treatment has the slug "{row["treatment"]}"')
                values = {}
                for field in ('price_min', 'price_max'):
                    raw = row.get(field, '').replace(',', '')
                    try:
                        values[field] = Decimal(raw) if raw else None
                    except InvalidOperation:
                        raise ValueError(f'{field} is not a number')
                values.update(
                    price_type=row.get('price_type') or 'fixed', currency=(row.get('currency') or 'NPR').upper(),
                    unit=row.get('unit', ''), conditions=row.get('conditions', ''),
                    consultation_included=_yes_no(row.get('consultation_included', ''), 'consultation_included'),
                    source_type=row['source_type'], is_confirmed=bool(_yes_no(row.get('is_confirmed', ''), 'is_confirmed')),
                    verified_on=datetime.date.fromisoformat(row['verified_on']),
                )
                key = {'clinic': clinic, 'treatment': treatment, 'label': row.get('label', ''),
                       'source_url': row.get('source_url', '')}
                price = TreatmentPrice.objects.filter(**key).first()
                created = price is None
                price = price or TreatmentPrice(**key)
                changed = created or any(getattr(price, f) != v for f, v in values.items())
                # Checking the same price again only moves its date.
                needs_review = created or any(getattr(price, f) != v for f, v in values.items() if f != 'verified_on')
                for field, value in values.items():
                    setattr(price, field, value)
                if needs_review:
                    price.is_published = False
                if changed:
                    price.full_clean()
                    price.save()
                stats['added' if created else 'updated' if changed else 'unchanged'] += 1
            except ValidationError as exc:
                errors.append(f'Row {number}: {"; ".join(exc.messages)}')
            except ValueError as exc:
                errors.append(f'Row {number}: {exc}')
        return stats, errors
    return _run(work, dry_run)


def export_prices(queryset, kind):
    rows = []
    for price in queryset.select_related('clinic', 'treatment'):
        row = {f: getattr(price, f) for f in PRICE_COLUMNS}
        row.update(clinic=price.clinic.slug, treatment=price.treatment.slug)
        rows.append(row)
    return _write(rows, PRICE_COLUMNS, 'prices', kind)


# ------------------------------------------------------------------- writing


def _cell(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'yes' if value else 'no'
    if isinstance(value, (int, float, Decimal)):
        return value
    text = str(value)
    # Text starting like this would run as a formula when the file is opened.
    return "'" + text if text[:1] in ('=', '+', '-', '@', '\t', '\r') else text


def _write(rows, columns, name, kind):
    filename = f'{name}-{timezone.localdate():%Y-%m-%d}.{kind}'
    table = [columns] + [[_cell(row.get(c)) for c in columns] for row in rows]
    if kind == 'xlsx':
        from openpyxl import Workbook
        book = Workbook()
        for line in table:
            book.active.append(list(line))
        buffer = io.BytesIO()
        book.save(buffer)
        response = HttpResponse(
            buffer.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    else:
        response = HttpResponse('\ufeff', content_type='text/csv; charset=utf-8')
        csv.writer(response).writerows(table)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
