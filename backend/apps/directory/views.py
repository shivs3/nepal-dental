from django.db.models import Case, Count, IntegerField, Max, Min, Q, When
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.blog.models import BlogPost
from apps.clinics.models import Clinic, ClinicService
from apps.dentists.models import Dentist
from utils.pagination import StandardResultsPagination
from utils.throttling import SubmissionThrottle

from . import contact, search
from .models import (
    FAQ, AppointmentRequest, Banner, HomepageSection, Location, Redirect, SiteConfiguration,
    StaticPage, Testimonial, Treatment, TreatmentPrice,
)
from .serializers import (
    AppointmentRequestSerializer, BannerSerializer, ClinicSubmissionSerializer, FAQSerializer,
    LocationDetailSerializer, LocationSerializer, OwnerAppointmentRequestSerializer, SiteConfigurationSerializer,
    StaticPageSerializer, TestimonialSerializer, TreatmentDetailSerializer, TreatmentPriceSerializer,
    TreatmentSerializer,
)

# A location or location+treatment page needs this many clinics before search engines are asked to list it.
MIN_CLINICS_TO_INDEX = 3


def ok(data, code=200, **extra):
    return Response({'success': True, 'data': data, **extra}, status=code)


class PublicView(APIView):
    permission_classes = [AllowAny]


def published_prices():
    return TreatmentPrice.objects.filter(
        is_published=True, treatment__is_published=True, clinic__in=Clinic.objects.public(),
    ).select_related('clinic', 'treatment')


def treatments_with_counts():
    """Published treatments with the number of public clinics known to offer each."""
    pairs = set(ClinicService.objects.filter(
        clinic__in=Clinic.objects.public(), treatment__isnull=False, is_active=True, is_approved=True, is_confirmed=True,
    ).values_list('treatment_id', 'clinic_id'))
    pairs |= set(published_prices().values_list('treatment_id', 'clinic_id'))
    counts = {}
    for treatment_id, _ in pairs:
        counts[treatment_id] = counts.get(treatment_id, 0) + 1
    treatments = list(Treatment.objects.filter(is_published=True).select_related('medically_reviewed_by'))
    for treatment in treatments:
        treatment.clinic_count = counts.get(treatment.pk, 0)
    return treatments


def price_stats():
    """{treatment id: lowest, highest, clinics, last checked} from published NPR prices only."""
    rows = published_prices().filter(currency='NPR').order_by().values('treatment_id').annotate(
        low=Min(Coalesce('price_min', 'price_max')), high=Max(Coalesce('price_max', 'price_min')),
        clinics=Count('clinic', distinct=True), last_checked=Max('verified_on'),
    )
    return {row.pop('treatment_id'): row for row in rows}


class TreatmentListView(PublicView):
    def get(self, request):
        return ok(TreatmentSerializer(treatments_with_counts(), many=True, context={'price_stats': price_stats()}).data)


class TreatmentDetailView(PublicView):
    def get(self, request, slug):
        treatment = next((t for t in treatments_with_counts() if t.slug == slug), None)
        if treatment is None:
            return Response({'success': False, 'message': 'Treatment not found.'}, status=404)
        data = TreatmentDetailSerializer(treatment, context={'price_stats': price_stats(), 'request': request}).data
        data['prices'] = TreatmentPriceSerializer(published_prices().filter(treatment=treatment)[:100], many=True).data
        data['articles'] = list(
            BlogPost.objects.public().filter(treatment=treatment).values('title', 'slug', 'excerpt')[:6]
        )
        return ok(data)


class CostGuideView(PublicView):
    def get(self, request):
        prices = published_prices()
        if request.query_params.get('treatment'):
            prices = prices.filter(treatment__slug=request.query_params['treatment'])
        location = search.resolve_location(request.query_params.get('location'))
        if location:
            prices = prices.filter(clinic__location_id__in=location.tree_ids())
        return ok({
            'prices': TreatmentPriceSerializer(prices[:500], many=True).data,
            'treatments': TreatmentSerializer(
                treatments_with_counts(), many=True, context={'price_stats': price_stats()}).data,
        })


class LocationListView(PublicView):
    def get(self, request):
        qs = Location.objects.filter(is_published=True).select_related('parent')
        return ok(LocationSerializer(qs, many=True, context={'counts': search.location_counts()}).data)


class LocationDetailView(PublicView):
    def get(self, request, slug):
        location = get_object_or_404(Location.objects.select_related('parent'), slug=slug, is_published=True)
        counts = search.location_counts()
        data = LocationDetailSerializer(location, context={'counts': counts, 'request': request}).data
        data['indexable'] = not location.noindex and counts.get(location.pk, 0) >= MIN_CLINICS_TO_INDEX
        children = location.children.filter(is_published=True)
        siblings = Location.objects.filter(is_published=True, parent=location.parent, kind=location.kind).exclude(pk=location.pk)
        data['children'] = LocationSerializer(children, many=True, context={'counts': counts}).data
        data['siblings'] = [
            s for s in LocationSerializer(siblings, many=True, context={'counts': counts}).data if s['clinic_count']
        ][:12]
        return ok(data)


class AutocompleteView(PublicView):
    def get(self, request):
        q = request.query_params.get('q', '').strip()[:80]
        if len(q) < 2:
            return ok([])
        wanted = q.lower()

        def matches(obj):
            names = [obj.name, obj.name_ne, *(str(a) for a in obj.aliases or [])]
            return any(wanted in n.lower() for n in names if n)

        items = [
            {'type': 'treatment', 'label': t.name, 'value': t.slug}
            for t in Treatment.objects.filter(is_published=True) if matches(t)
        ][:5]
        items += [
            {'type': 'location', 'label': loc.name + (f', {loc.parent.name}' if loc.parent else ''), 'value': loc.slug}
            for loc in Location.objects.filter(is_published=True).select_related('parent') if matches(loc)
        ][:5]
        clinics = Clinic.objects.public().filter(Q(name__icontains=q) | Q(name_ne__icontains=q)).annotate(
            starts=Case(When(name__istartswith=q, then=0), default=1, output_field=IntegerField()),
        ).order_by('starts', 'name')
        items += [
            {'type': 'clinic', 'label': f'{name}, {city}' if city else name, 'value': slug}
            for name, city, slug in clinics.values_list('name', 'city', 'slug')[:6]
        ]
        return ok(items)


class AppointmentRequestCreateView(PublicView):
    throttle_classes = [SubmissionThrottle]

    def post(self, request):
        serializer = AppointmentRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        clinic = serializer.validated_data['clinic']
        item = serializer.save()
        options = contact.channels(clinic, item)
        item.channel = options[0]['type'] if options else 'platform'
        item.save(update_fields=['channel'])
        return ok({
            'reference': item.reference,
            'clinic': {'name': clinic.name, 'slug': clinic.slug},
            'message_text': contact.message_text(item),
            'channels': options,
            # The clinic only sees stored requests when it has an account and opted in.
            'clinic_sees_request': bool(clinic.owner_id and clinic.accepts_online_requests),
        }, code=status.HTTP_201_CREATED)


class OwnerRequestListView(ListAPIView):
    """Requests for the clinics the signed-in owner manages."""
    permission_classes = [IsAuthenticated]
    serializer_class = OwnerAppointmentRequestSerializer
    pagination_class = StandardResultsPagination
    filter_backends = []

    def get_queryset(self):
        requests = owner_requests(self.request.user)
        status = self.request.query_params.get('status')
        return requests.filter(status=status) if status else requests


def owner_requests(user):
    return AppointmentRequest.objects.filter(
        clinic__owner=user, clinic__accepts_online_requests=True,
    ).exclude(status='spam').select_related('clinic', 'treatment')


class OwnerRequestDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        item = get_object_or_404(owner_requests(request.user), pk=pk)
        serializer = OwnerAppointmentRequestSerializer(item, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=400)
        serializer.save()
        return ok(serializer.data)


class ClinicSubmissionCreateView(PublicView):
    throttle_classes = [SubmissionThrottle]

    def post(self, request):
        serializer = ClinicSubmissionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        submission = serializer.save(submitted_by=request.user if request.user.is_authenticated else None)
        return ok(
            {'id': str(submission.pk), 'status': submission.status}, code=status.HTTP_201_CREATED,
            message='Thank you. We check every submission before anything is published.',
        )


class SiteView(PublicView):
    """Everything the site shell and homepage need."""

    def get(self, request):
        now = timezone.now()
        banners = Banner.objects.filter(is_active=True).filter(
            Q(starts_at__isnull=True) | Q(starts_at__lte=now), Q(ends_at__isnull=True) | Q(ends_at__gt=now),
        )
        clinics = Clinic.objects.public()
        return ok({
            'config': SiteConfigurationSerializer(SiteConfiguration.load(), context={'request': request}).data,
            'banners': BannerSerializer(banners, many=True).data,
            'sections': list(HomepageSection.objects.values('key', 'heading', 'text', 'is_visible', 'order')),
            'testimonials': TestimonialSerializer(Testimonial.objects.filter(is_published=True), many=True).data,
            'faqs': FAQSerializer(FAQ.objects.filter(
                is_published=True, treatment=None, clinic=None, location=None, article=None), many=True).data,
            'counts': {
                'clinics': clinics.count(),
                'verified_clinics': clinics.filter(verification_status='verified').count(),
                'cities': clinics.filter(location__isnull=False).values('location').distinct().count(),
            },
        })


class StaticPageView(PublicView):
    def get(self, request, slug):
        return ok(StaticPageSerializer(
            get_object_or_404(StaticPage, slug=slug, is_published=True), context={'request': request}).data)


class RedirectListView(PublicView):
    def get(self, request):
        return ok(list(Redirect.objects.filter(is_active=True).values('old_path', 'new_path')))


class SitemapView(PublicView):
    """Pages worth listing in the sitemap; thin and noindex pages are left out."""

    def get(self, request):
        counts = search.location_counts()
        locations = [
            loc for loc in Location.objects.filter(is_published=True, noindex=False)
            if counts.get(loc.pk, 0) >= MIN_CLINICS_TO_INDEX
        ]
        treatments = [t for t in Treatment.objects.filter(is_published=True, noindex=False)]
        parents = dict(Location.objects.values_list('pk', 'parent_id'))
        inside = {loc.pk: loc.tree_ids(parents) for loc in locations}
        combos = []
        for treatment in treatments:
            offered = Clinic.objects.public().filter(search.offers(treatment))
            places = list(offered.values_list('location_id', flat=True))
            if len(places) < MIN_CLINICS_TO_INDEX:
                continue
            for loc in locations:
                if sum(p in inside[loc.pk] for p in places) >= MIN_CLINICS_TO_INDEX:
                    combos.append({'treatment': treatment.slug, 'location': loc.slug})

        def entries(qs):
            return [{'slug': s, 'updated_at': u} for s, u in qs.values_list('slug', 'updated_at')]
        return ok({
            'clinics': entries(Clinic.objects.public().filter(noindex=False).order_by('slug')),
            'locations': [{'slug': loc.slug, 'updated_at': loc.updated_at} for loc in locations],
            'treatments': [{'slug': t.slug, 'updated_at': t.updated_at} for t in treatments],
            'treatment_locations': combos,
            'articles': entries(BlogPost.objects.public().filter(noindex=False)),
            'dentists': entries(Dentist.objects.public().filter(slug__isnull=False)),
            'pages': entries(StaticPage.objects.filter(is_published=True, noindex=False)),
        })
