"""Assign a clinic to the closest matching place."""
from .dedupe import distance_km
from .models import Location

DISTRICT_KEYS = {
    'kathmandu', 'lalitpur', 'bhaktapur', 'kaski', 'morang', 'parsa', 'rupandehi', 'sunsari', 'chitwan',
}


def nearest_location(lat, lng, locations):
    """Prefer the place whose centre is closest relative to its own size."""
    best = None
    for loc in locations:
        if loc.latitude is None or loc.kind not in ('city', 'area'):
            continue
        ratio = distance_km(lat, lng, loc.latitude, loc.longitude) / float(loc.radius_km)
        if ratio <= 1 and (best is None or ratio < best[0]):
            best = (ratio, loc)
    return best[1] if best else None


def by_text(text, locations):
    text = (text or '').strip().lower()
    if not text:
        return None
    for loc in locations:
        if text in [loc.name.lower(), loc.name_ne, loc.slug, *(str(a).lower() for a in loc.aliases or [])]:
            return loc
    return None


def _same_district(loc, district):
    node = loc
    while node:
        if node.kind == 'district':
            return node.name.removesuffix(' District').lower() == district.lower()
        node = node.parent
    return False


def _plain(municipality):
    text = (municipality or '').strip()
    for suffix in (' sub-metropolitan city', ' metropolitan city', ' rural municipality', ' municipality'):
        if text.lower().endswith(suffix):
            return text[:-len(suffix)]
    return text


def assign_location(clinic, locations=None, district=''):
    """
    Set clinic.location, and fill in empty city, district and province from it. Does not save.
    `district` is the real district name when known; it keeps places across a boundary out.
    """
    locations = list(Location.objects.select_related('parent__parent__parent')) if locations is None else locations
    pool = [loc for loc in locations if _same_district(loc, district)] if district else locations
    areas = [loc for loc in pool if loc.kind == 'area']
    has_point = clinic.latitude is not None and clinic.longitude is not None
    place = (
        by_text(clinic.area, pool)
        or (has_point and nearest_location(clinic.latitude, clinic.longitude, areas))
        or by_text(_plain(clinic.municipality), [loc for loc in pool if loc.kind == 'city'])
        or by_text(clinic.city, pool)
        # A named municipality that is not one of our cities must not be filed under a neighbour.
        or (has_point and not clinic.municipality and nearest_location(clinic.latitude, clinic.longitude, pool))
        or by_text(f'{district} District' if district else '', pool)
    )
    if not place:
        return None
    clinic.location = place
    node = place
    while node:
        if node.kind == 'area' and not clinic.area:
            clinic.area = node.name
        elif node.kind == 'city' and not clinic.city:
            clinic.city = node.name
        elif node.kind == 'district':
            key = node.slug.removesuffix('-district')
            clinic.district = key if key in DISTRICT_KEYS else 'other'
        elif node.kind == 'province' and not clinic.province:
            clinic.province = node.slug.removesuffix('-province')
        node = node.parent
    clinic.city = clinic.city or _plain(clinic.municipality)
    return place
