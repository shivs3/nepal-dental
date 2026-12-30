"""Find listings that may be the same clinic. Suggestions only: a person decides."""
import re
from difflib import SequenceMatcher
from math import asin, cos, radians, sin, sqrt
from urllib.parse import urlsplit

from .phones import to_e164

GENERIC = {
    'dental', 'clinic', 'care', 'centre', 'center', 'hospital', 'home', 'dentist', 'the', 'and',
    'pvt', 'ltd', 'p', 'nepal', 'oral', 'health', 'polyclinic',
}
# Sites many clinics share; the same host means nothing there.
SHARED_HOSTS = {'facebook.com', 'instagram.com', 'business.site', 'wixsite.com', 'blogspot.com', 'google.com'}
THRESHOLD = 60


def distance_km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = (radians(float(v)) for v in (lat1, lng1, lat2, lng2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 12742 * asin(min(1, sqrt(a)))


def name_tokens(name):
    return re.findall(r'\w+', (name or '').lower())


def name_similarity(a, b):
    """0..1, ignoring words such as 'dental clinic' that nearly every name has."""
    full_a, full_b = ' '.join(name_tokens(a)), ' '.join(name_tokens(b))
    if not full_a or not full_b:
        return 0
    if full_a == full_b:
        return 1
    core_a = ' '.join(t for t in name_tokens(a) if t not in GENERIC)
    core_b = ' '.join(t for t in name_tokens(b) if t not in GENERIC)
    if not core_a or not core_b:
        return 0
    return SequenceMatcher(None, core_a, core_b).ratio()


def website_host(url):
    host = urlsplit(url if '//' in (url or '') else f'//{url or ""}').hostname or ''
    host = host.removeprefix('www.')
    return '' if any(host == s or host.endswith('.' + s) for s in SHARED_HOSTS) else host


def compare(a, b):
    """(score 0-100, reasons) for two clinic-like objects."""
    score, reasons = 0, []
    similarity = name_similarity(a.name, b.name)
    if similarity >= 0.85:
        score += 45
        reasons.append('same name' if similarity == 1 else 'similar name')

    phones_a = {to_e164(p) for p in (a.phone, a.phone_alt)} - {''}
    phones_b = {to_e164(p) for p in (b.phone, b.phone_alt)} - {''}
    if phones_a & phones_b:
        score += 45
        reasons.append('same phone')

    host = website_host(a.website)
    if host and host == website_host(b.website):
        score += 35
        reasons.append('same website')

    if None not in (a.latitude, a.longitude, b.latitude, b.longitude):
        metres = distance_km(a.latitude, a.longitude, b.latitude, b.longitude) * 1000
        if metres <= 150:
            score += 30
            reasons.append(f'{metres:.0f} m apart')
        elif metres <= 2000 and reasons:
            # Map pins from different sources are often a few streets out.
            score += 15
            reasons.append(f'{metres / 1000:.1f} km apart')
        elif metres > 3000 and 'same phone' not in reasons and 'same website' not in reasons:
            # Same common name in another town is a different clinic.
            score -= 30
    elif a.address and a.address.strip().lower() == (b.address or '').strip().lower():
        score += 25
        reasons.append('same address')

    return max(0, min(100, score)), reasons


def find_duplicates(clinic, candidates):
    matches = []
    for other in candidates:
        if clinic.pk and other.pk == clinic.pk:
            continue
        score, reasons = compare(clinic, other)
        if score >= THRESHOLD:
            matches.append((score, reasons, other))
    return sorted(matches, key=lambda m: -m[0])


def scan(clinics):
    """Record every new candidate pair in `clinics`. Returns how many were added."""
    from .models import DuplicateCandidate
    clinics = list(clinics)
    seen = {frozenset(p) for p in DuplicateCandidate.objects.values_list('clinic_id', 'other_id')}
    new = []
    for i, clinic in enumerate(clinics):
        for score, reasons, other in find_duplicates(clinic, clinics[i + 1:]):
            if frozenset((clinic.pk, other.pk)) not in seen:
                new.append(DuplicateCandidate(clinic=clinic, other=other, score=score, reasons=reasons))
    DuplicateCandidate.objects.bulk_create(new)
    return len(new)


class MergeError(Exception):
    pass


def merge(keep, drop, user):
    """
    Move everything known about `drop` onto `keep`, hide `drop` and redirect its
    address. Values already on `keep` win.
    """
    from django.db import IntegrityError, transaction
    from django.db.models import Q

    from .models import DuplicateCandidate, Redirect

    if keep.pk == drop.pk:
        raise MergeError('These are the same listing.')
    if keep.owner_id and drop.owner_id and keep.owner_id != drop.owner_id:
        raise MergeError('The two listings belong to different accounts. Settle the ownership first.')
    # Listed one by one: status, ratings and publishing decisions must not travel along.
    fill = (
        'owner', 'name_ne', 'description', 'address', 'city', 'province', 'municipality', 'ward', 'area', 'postal_code',
        'location', 'phone', 'phone_alt', 'whatsapp', 'email', 'website', 'facebook_url', 'instagram_url',
        'google_maps_url', 'booking_url', 'logo', 'cover_image', 'established_year', 'registration_number',
        'opening_hours', 'services_offered', 'specializations',
    )
    with transaction.atomic():
        for field in fill:
            if not getattr(keep, field) and getattr(drop, field):
                setattr(keep, field, getattr(drop, field))
        if keep.latitude is None or keep.longitude is None:
            keep.latitude, keep.longitude = drop.latitude, drop.longitude

        for relation in keep._meta.related_objects:
            name = relation.related_model._meta.model_name
            if name in ('duplicatecandidate', 'verificationhistory') or relation.many_to_many:
                continue
            field = relation.field.name
            items = relation.related_model._base_manager.filter(**{field: drop})
            if name == 'clinicservice':
                # Do not list one treatment twice.
                items = items.exclude(treatment__in=keep.services.exclude(treatment=None).values('treatment'))
            for item in items:
                setattr(item, field, keep)
                try:
                    with transaction.atomic():
                        item.save(update_fields=[field])
                except IntegrityError:
                    pass  # `keep` already has its own; the old one stays on the hidden listing.

        # The reviews moved, so the rating is worked out again from them.
        from apps.clinics.tasks import refresh_clinic_rating
        keep._changed_by = drop._changed_by = user
        keep.save()
        refresh_clinic_rating(keep.pk)
        drop.owner = None
        drop.is_active = False
        drop.publication_status = 'rejected'
        drop.save()
        refresh_clinic_rating(drop.pk)

        old, new = f'/clinics/{drop.slug}', f'/clinics/{keep.slug}'
        Redirect.objects.filter(new_path=old).update(new_path=new)
        Redirect.objects.update_or_create(old_path=old, defaults={'new_path': new, 'is_active': True})
        pairs = DuplicateCandidate.objects.filter(status='open')
        pairs.filter(Q(clinic=keep, other=drop) | Q(clinic=drop, other=keep)).update(status='merged')
        pairs.filter(Q(clinic=drop) | Q(other=drop)).delete()
    return keep
