"""Clinic search. Every filter combines with every sort."""
from decimal import Decimal, InvalidOperation

from django.db.models import (
    Case, Count, Exists, F, FloatField, IntegerField, Min, OuterRef, Q, Subquery, Value, When,
)
from django.db.models.functions import ACos, Cast, Coalesce, Cos, Greatest, Least, Radians, Sin

from apps.clinics.hours import is_open_at, is_open_weekend
from apps.clinics.models import Clinic, ClinicService

from .intent import parse
from .models import Location, Treatment, TreatmentPrice

SORTS = ('recommended', 'nearest', 'rating', 'lowest_price', 'most_reviewed', 'recently_verified', 'name')
MAX_RADIUS_KM = 100


class SearchError(ValueError):
    """A filter value the visitor sent cannot be used."""


def _true(params, *names):
    return any(str(params.get(n, '')).lower() in ('1', 'true', 'yes') for n in names)


def _number(params, name, low=None, high=None):
    raw = params.get(name)
    if raw in (None, ''):
        return None
    try:
        value = Decimal(str(raw))
    except InvalidOperation:
        raise SearchError(f'{name} must be a number.')
    if not value.is_finite() or (low is not None and value < low) or (high is not None and value > high):
        raise SearchError(f'{name} is out of range.')
    return value


def with_distance(qs, lat, lng, keep_unknown=False):
    lat, lng = float(lat), float(lng)
    lat_f, lng_f = Cast('latitude', FloatField()), Cast('longitude', FloatField())
    cosine = (
        Cos(Radians(Value(lat))) * Cos(Radians(lat_f)) * Cos(Radians(lng_f) - Radians(Value(lng)))
        + Sin(Radians(Value(lat))) * Sin(Radians(lat_f))
    )
    # Rounding can push the cosine just past 1 for identical points.
    clamped = Least(Greatest(cosine, Value(-1.0)), Value(1.0))
    if not keep_unknown:
        qs = qs.filter(latitude__isnull=False, longitude__isnull=False)
    return qs.annotate(
        distance_km=Value(6371.0) * ACos(clamped, output_field=FloatField()),
    )


def within(qs, lat, lng, radius_km):
    """Bounding box first so the coordinate index is used, then the exact distance."""
    lat, lng, radius = float(lat), float(lng), float(radius_km)
    dlat = radius / 111.0
    dlng = radius / 95.0  # 1 degree of longitude is at least 95 km everywhere in Nepal (26-31 N).
    qs = qs.filter(latitude__range=(lat - dlat, lat + dlat), longitude__range=(lng - dlng, lng + dlng))
    return with_distance(qs, lat, lng).filter(distance_km__lte=radius)


def prices_for(treatment=None):
    prices = TreatmentPrice.objects.filter(clinic=OuterRef('pk'), is_published=True, currency='NPR').annotate(
        low=Coalesce('price_min', 'price_max'), high=Coalesce('price_max', 'price_min'),
    )
    return prices.filter(treatment=treatment) if treatment else prices


def offers(treatment):
    """Clinics we have evidence offer this treatment: a confirmed service or a published price."""
    service = ClinicService.objects.filter(
        clinic=OuterRef('pk'), treatment=treatment, is_active=True, is_approved=True, is_confirmed=True,
    )
    return Q(Exists(service)) | Q(Exists(prices_for(treatment)))


def resolve_location(value):
    value = str(value or '').strip()
    if not value:
        return None
    exact = Location.objects.filter(Q(slug__iexact=value) | Q(name__iexact=value) | Q(name_ne=value)).first()
    if exact:
        return exact
    wanted = value.lower()
    return next((loc for loc in Location.objects.all() if wanted in [str(a).lower() for a in loc.aliases or []]), None)


def search_clinics(params):
    """Returns (queryset, info). `info` says how the request was understood."""
    qs = Clinic.objects.public()
    info = {'treatment': None, 'location': None, 'text': '', 'price_min': None, 'price_max': None,
            'sort': '', 'flags': [], 'needs_position': False}

    query = str(params.get('q') or params.get('search') or '').strip()
    intent = parse(query, Treatment.objects.filter(is_published=True), Location.objects.filter(is_published=True))

    # --- treatment
    treatment = None
    if params.get('treatment'):
        treatment = Treatment.objects.filter(slug=params['treatment'], is_published=True).first()
        if treatment is None:
            raise SearchError('We do not know that treatment.')
    treatment = treatment or intent.treatment
    if treatment:
        qs = qs.filter(offers(treatment))
        info['treatment'] = {'name': treatment.name, 'slug': treatment.slug}

    # --- place
    lat, lng = _number(params, 'lat', -90, 90), _number(params, 'lng', -180, 180)
    if (lat is None) != (lng is None):
        raise SearchError('Send both lat and lng.')
    radius = _number(params, 'radius_km' if params.get('radius_km') else 'radius', Decimal('0.1'), MAX_RADIUS_KM)

    place_param = params.get('location') or params.get('city')
    location = resolve_location(place_param) if place_param else intent.location
    if location:
        info['location'] = {'name': location.name, 'slug': location.slug}
        near = intent.near and not place_param and location.latitude is not None
        if near and lat is None:
            # Listings without coordinates still count when they belong to the place itself.
            inside = Q(latitude__isnull=True, location_id__in=location.tree_ids())
            nearby = within(Clinic.objects.public(), location.latitude, location.longitude, radius or 5)
            qs = with_distance(qs, location.latitude, location.longitude, keep_unknown=True)
            qs = qs.filter(Q(pk__in=nearby.order_by().values('pk')) | inside)
        else:
            qs = qs.filter(location_id__in=location.tree_ids())
    elif place_param:
        qs = qs.filter(
            Q(city__icontains=place_param) | Q(municipality__icontains=place_param)
            | Q(area__icontains=place_param) | Q(address__icontains=place_param)
        )
        info['location'] = {'name': place_param, 'slug': None}
    for name in ('district', 'province', 'ward'):
        if params.get(name):
            qs = qs.filter(**{name: params[name]})
    if params.get('municipality'):
        qs = qs.filter(municipality__icontains=params['municipality'])
    if params.get('postal_code'):
        qs = qs.filter(postal_code=params['postal_code'])

    if lat is not None:
        qs = within(qs, lat, lng, radius) if radius else with_distance(qs, lat, lng)
    elif intent.near_me:
        info['needs_position'] = True

    # --- remaining words: match names and addresses
    if intent.text:
        info['text'] = intent.text
        for word in intent.text.split():
            qs = qs.filter(
                Q(name__icontains=word) | Q(name_ne__icontains=word) | Q(address__icontains=word)
                | Q(area__icontains=word) | Q(city__icontains=word) | Q(municipality__icontains=word)
                | Q(postal_code=word)
            )

    # --- price
    low = _number(params, 'price_min', 0)
    high = _number(params, 'price_max', 0)
    low = intent.price_min if low is None else low
    high = intent.price_max if high is None else high
    if low is not None or high is not None or _true(params, 'has_prices'):
        prices = prices_for(treatment)
        if high is not None:
            prices = prices.filter(low__lte=high)
        if low is not None:
            prices = prices.filter(high__gte=low)
        qs = qs.filter(Exists(prices))
        info['price_min'], info['price_max'] = low, high

    # --- facts about the clinic
    flags = set(intent.flags)
    for flag, names in {
        'verified': ('verified', 'is_verified'), 'emergency': ('emergency', 'is_emergency_available'),
        'open_now': ('open_now',), 'weekend': ('weekend',),
    }.items():
        if _true(params, *names):
            flags.add(flag)
    info['flags'] = sorted(flags)
    if 'verified' in flags:
        qs = qs.filter(verification_status='verified')
    if 'emergency' in flags:
        qs = qs.filter(is_emergency_available=True)
    if _true(params, 'accepts_insurance'):
        qs = qs.filter(accepts_insurance=True)
    if _true(params, 'has_website'):
        qs = qs.exclude(website='')
    if _true(params, 'has_whatsapp'):
        qs = qs.exclude(whatsapp='')
    if _true(params, 'online_requests'):
        qs = qs.filter(accepts_online_requests=True)
    rating = _number(params, 'min_rating', 0, 5)
    if rating:
        qs = qs.filter(total_reviews__gt=0, average_rating__gte=rating)
    reviews = _number(params, 'min_reviews', 0)
    if reviews:
        qs = qs.filter(total_reviews__gte=int(reviews))
    if flags & {'open_now', 'weekend'}:
        # Hours are free-form JSON, so this is decided here. Unknown hours never match.
        ids = [
            pk for pk, hours in qs.values_list('pk', 'opening_hours')
            if ('open_now' not in flags or is_open_at(hours)) and ('weekend' not in flags or is_open_weekend(hours))
        ]
        qs = qs.filter(pk__in=ids)

    # --- order
    sort = params.get('sort') or intent.sort or ('nearest' if lat is not None else 'recommended')
    legacy = {'-average_rating': 'rating', '-total_reviews': 'most_reviewed', 'name': 'name'}
    if not params.get('sort') and params.get('ordering') in legacy:
        sort = legacy[params['ordering']]
    if sort not in SORTS:
        sort = 'recommended'
    if sort == 'nearest' and 'distance_km' not in qs.query.annotations:
        sort = 'recommended'
        info['needs_position'] = True
    if sort == 'lowest_price' and not treatment:
        # The cheapest cleaning says nothing about the cheapest implant.
        sort = 'recommended'
    info['sort'] = sort
    return order(qs, sort, treatment), info


def order(qs, sort, treatment=None):
    qs = qs.annotate(lowest_price=Subquery(
        prices_for(treatment).order_by().values('clinic').annotate(m=Min('low')).values('m')[:1]
    ))
    if sort == 'nearest':
        return qs.order_by(F('distance_km').asc(nulls_last=True), 'name', 'pk')
    if sort == 'rating':
        return qs.annotate(rated=Case(When(total_reviews__gt=0, then=1), default=0, output_field=IntegerField())).order_by(
            '-rated', '-average_rating', '-total_reviews', 'name', 'pk')
    if sort == 'lowest_price':
        return qs.order_by(F('lowest_price').asc(nulls_last=True), 'name', 'pk')
    if sort == 'most_reviewed':
        return qs.order_by('-total_reviews', '-average_rating', 'name', 'pk')
    if sort == 'recently_verified':
        return qs.order_by(F('last_verified_at').desc(nulls_last=True), 'name', 'pk')
    if sort == 'name':
        return qs.order_by('name', 'pk')

    # Recommended: checked by us first, then the listings that tell a visitor the most.
    # Payment never affects this order.
    def has(condition, points):
        return Case(When(condition, then=Value(points)), default=Value(0), output_field=IntegerField())
    return qs.annotate(completeness=(
        has(Q(verification_status='verified'), 40) + has(Q(verification_status='partially_verified'), 20)
        + has(~Q(phone='') | ~Q(whatsapp=''), 12) + has(~Q(opening_hours={}), 6) + has(~Q(website=''), 5)
        + has(~Q(address=''), 3) + has(Q(lowest_price__isnull=False), 8)
        + has(Q(total_reviews__gte=3, average_rating__gte=4), 10)
    )).order_by('-completeness', 'name', 'pk')


def location_counts():
    """Public clinics per location, including the places inside it."""
    direct = dict(
        Clinic.objects.public().filter(location__isnull=False).order_by()
        .values_list('location').annotate(n=Count('pk'))
    )
    parents = dict(Location.objects.values_list('pk', 'parent_id'))
    totals = dict.fromkeys(parents, 0)
    for pk, count in direct.items():
        seen = set()
        while pk and pk not in seen:
            seen.add(pk)
            totals[pk] += count
            pk = parents.get(pk)
    return totals
