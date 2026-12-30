"""
Bring clinic records in from a file or an open dataset.

Discover and collect happen outside; this module normalises, removes duplicates,
validates and stores. Nothing it creates is ever marked as verified, and records
wait for an administrator unless the caller explicitly asks to publish.
"""
import re
from collections import Counter

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django.db import transaction

from apps.clinics.models import Clinic, ClinicService

from .dedupe import GENERIC, find_duplicates, name_similarity, name_tokens
from .models import DataSource, DuplicateCandidate, Location, Treatment
from .phones import split_phones, to_e164
from .places import assign_location

DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
OSM_DAYS = ('Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su')
DENTAL = re.compile(r'dent|dantan|ortho|teeth|tooth|smile|oral|root canal|दन्त|डेन्ट|डेण्ट|डेंट|दाँत', re.I)
TEXT_FIELDS = (
    'name', 'name_ne', 'description', 'address', 'city', 'municipality', 'ward', 'area', 'postal_code',
)
MIN_CONFIDENCE = 0.6
URL_FIELDS = ('website', 'facebook_url', 'instagram_url', 'google_maps_url', 'booking_url')


def clean_url(value):
    value = str(value or '').strip()
    if not value:
        return ''
    if '//' not in value:
        value = 'https://' + value
    try:
        URLValidator(schemes=['http', 'https'])(value)
    except ValidationError:
        return ''
    return value if len(value) <= 200 else ''


def clean_email(value):
    value = str(value or '').split(';')[0].strip().lower()
    try:
        validate_email(value)
    except ValidationError:
        return ''
    return value


def parse_osm_hours(value):
    """
    The common, unambiguous part of OpenStreetMap's opening_hours. Anything else
    returns {} (unknown), because wrong hours are worse than none.
    """
    value = re.sub(r'\s+', ' ', str(value or '')).strip()
    if value == '24/7':
        return {d: {'open': '00:00', 'close': '23:59', 'is_closed': False} for d in DAYS}
    result = {}
    for rule in filter(None, (r.strip() for r in value.split(';'))):
        match = re.fullmatch(r'(?:([A-Za-z,\- ]+?) )?(?:(\d{1,2}:\d{2}) ?- ?(\d{1,2}:\d{2})|(off|closed))', rule)
        if not match:
            return {}
        days, start, end, closed = match.groups()
        indexes = []
        for part in (days or 'Mo-Su').replace(' ', '').split(','):
            ends = part.split('-')
            if len(ends) > 2 or any(e not in OSM_DAYS for e in ends):
                return {}
            first, last = OSM_DAYS.index(ends[0]), OSM_DAYS.index(ends[-1])
            indexes += [(first + i) % 7 for i in range((last - first) % 7 + 1)]
        if not closed:
            start, end = start.zfill(5), end.zfill(5)
            # Overnight hours at a dental clinic are nearly always a typing mistake.
            if start >= end or end > '23:59':
                return {}
        for i in indexes:
            result[DAYS[i]] = {'is_closed': True} if closed else {'open': start, 'close': end, 'is_closed': False}
    if result:
        for day in DAYS:
            result.setdefault(day, {'is_closed': True})
    return result


def from_osm(record, licence):
    tags = record['tags']

    def tag(*names):
        return next((tags[n].strip() for n in names if tags.get(n, '').strip()), '')
    name, name_ne = tag('name:en', 'name'), tag('name:ne')
    if name and not name.isascii() and not name_ne:
        name_ne = name
    phones = ';'.join(filter(None, (tags.get(k) for k in ('phone', 'contact:phone', 'mobile', 'contact:mobile'))))
    street = ' '.join(filter(None, (tag('addr:housenumber') if not tag('addr:housenumber').startswith('44') else '', tag('addr:street'))))
    return {
        'name': name, 'name_ne': name_ne, 'address': ', '.join(filter(None, (street, tag('addr:place')))),
        'municipality': record.get('municipality', ''), 'ward': record.get('ward', ''),
        'district_name': record.get('district', ''), 'province': record.get('province', ''),
        'postal_code': tag('addr:postcode')[:10],
        'latitude': record['lat'], 'longitude': record['lon'], 'phone': phones,
        'email': tag('email', 'contact:email'), 'website': tag('website', 'contact:website'),
        'facebook_url': tag('contact:facebook'), 'instagram_url': tag('contact:instagram'),
        'whatsapp': tag('contact:whatsapp'), 'opening_hours': parse_osm_hours(tags.get('opening_hours')),
        'source': {
            'source_type': 'openstreetmap', 'external_id': record['id'], 'licence': licence,
            'url': f'https://www.openstreetmap.org/{record["id"]}', 'raw': tags,
        },
    }


def from_overture(record, licence):
    """One entry of our Overture Maps extract. No email is taken: many are a person's own."""
    return {
        'name': record['name'], 'name_ne': '' if record['name'].isascii() else record['name'],
        'address': record['address'], 'municipality': record['municipality'],
        'district_name': record['district'], 'province': record['province'],
        'latitude': record['lat'], 'longitude': record['lon'], 'phone': record['phone'],
        'website': record['website'], 'facebook_url': record['facebook_url'], 'confidence': record['confidence'],
        'source': {
            'source_type': 'directory', 'external_id': f'overture:{record["id"]}', 'licence': licence,
            'url': 'https://overturemaps.org/', 'raw': record,
        },
    }


def problems(record):
    """Reasons a person should look at this record before it is published."""
    found = []
    name = record.get('name') or ''
    if not name:
        return ['no name']
    if not [t for t in name_tokens(name) if t not in GENERIC and len(t) > 1 and t not in ('service', 'practice')]:
        found.append('generic name')
    if not DENTAL.search(f'{name} {record.get("name_ne", "")}'):
        found.append('name does not say it is a dental clinic')
    if record.get('confidence', 1) < MIN_CONFIDENCE:
        found.append('the source is not sure this place exists')
    return found


def normalise(record):
    data = {f: ' '.join(str(record.get(f) or '').split()) for f in TEXT_FIELDS if f != 'description'}
    data['description'] = str(record.get('description') or '').strip()
    data.update({f: clean_url(record.get(f)) for f in URL_FIELDS})
    data['email'] = clean_email(record.get('email'))
    phones = split_phones(record.get('phone')) + split_phones(record.get('phone_alt'))
    phones = list(dict.fromkeys(phones))
    data['phone'], data['phone_alt'] = (phones + ['', ''])[:2]
    data['whatsapp'] = to_e164(record.get('whatsapp'))
    data['province'] = str(record.get('province') or '').strip().lower().removesuffix(' province')
    data['opening_hours'] = record.get('opening_hours') or {}
    for field, limit in (('latitude', (26, 31)), ('longitude', (80, 89))):
        try:
            value = round(float(record.get(field)), 7)
        except (TypeError, ValueError):
            value = None
        data[field] = value if value is not None and limit[0] <= value <= limit[1] else None
    if data['latitude'] is None or data['longitude'] is None:
        data['latitude'] = data['longitude'] = None
    return data


def same_clinic(clinic, matches):
    """The listing this record certainly describes: same name, and the same spot or phone close by."""
    for score, reasons, other in matches:
        # Stricter than a suggestion: "Oradent" and "Orodent" are two clinics.
        if name_similarity(clinic.name, other.name) >= 0.9 and score >= 75 and any(r.endswith(' apart') for r in reasons):
            return other
    return None


@transaction.atomic
def import_records(records, publish=False, attach=False):
    """
    Returns a Counter of what happened. Re-running only fills in blanks; it never overwrites edits.
    With `attach`, a record for a clinic we clearly already have fills in that
    listing's blanks instead of making a second one.
    """
    stats = Counter()
    clinics = list(Clinic.objects.filter(deleted_at__isnull=True))
    by_id = {c.pk: c for c in clinics}
    locations = list(Location.objects.select_related('parent__parent__parent'))
    treatments = {t.slug: t for t in Treatment.objects.all()}

    for record in records:
        stats['read'] += 1
        issues = problems(record)
        if 'no name' in issues:
            stats['skipped: no name'] += 1
            continue
        data = normalise(record)
        source = record.get('source') or {}
        known = source.get('external_id') and DataSource.objects.filter(
            source_type=source['source_type'], external_id=source['external_id'],
        ).first()
        if known:
            clinic = by_id.get(known.clinic_id)
            if clinic is None:  # An administrator removed it. Leave it removed.
                stats['skipped: removed earlier'] += 1
                continue
            changed = [f for f, v in data.items() if v not in ('', None, {}) and getattr(clinic, f) in ('', None, {})]
            for field in changed:
                setattr(clinic, field, data[field])
            if changed:
                clinic.save()
            stats['updated' if changed else 'unchanged'] += 1
        else:
            clinic = Clinic(**data)
            assign_location(clinic, locations, record.get('district_name', ''))
            matches = find_duplicates(clinic, clinics)
            existing = same_clinic(clinic, matches) if attach and source and not issues else None
            if existing:
                changed = [f for f, v in data.items() if v not in ('', None, {}) and getattr(existing, f) in ('', None, {})]
                for field in changed:
                    setattr(existing, field, data[field])
                if changed:
                    existing.save()
                DataSource.objects.create(clinic=existing, **{**source, 'raw': {**source.get('raw', {}), '_issues': issues}})
                stats['matched to an existing listing'] += 1
                stats['listings given missing details'] += bool(changed)
                continue
            clinic.publication_status = 'published' if publish and not issues and not matches else 'pending_review'
            clinic.save()
            clinics.append(clinic)
            by_id[clinic.pk] = clinic
            DuplicateCandidate.objects.bulk_create([
                DuplicateCandidate(clinic=clinic, other=other, score=score, reasons=reasons)
                for score, reasons, other in matches
            ])
            stats['created'] += 1
            stats['possible duplicates'] += bool(matches)
            stats[f'created as {clinic.publication_status}'] += 1
            if source:
                DataSource.objects.create(clinic=clinic, **{**source, 'raw': {**source.get('raw', {}), '_issues': issues}})
        for slug in record.get('treatments') or []:
            if slug in treatments:
                treatment = treatments[slug]
                ClinicService.objects.get_or_create(clinic=clinic, treatment=treatment, defaults={
                    'name': treatment.name, 'category': treatment.category,
                    'source_url': source.get('url', ''), 'is_confirmed': bool(source.get('url')),
                })
            else:
                stats['unknown treatments'] += 1
    return stats
