from django.db.models import Q
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.clinics.models import Clinic
from apps.clinics.serializers_public import PublicClinicListSerializer
from apps.clinics.views import with_list_data
from apps.dentists.models import Dentist
from apps.dentists.serializers import DentistListSerializer
from apps.directory.models import Treatment
from apps.directory.search import SearchError, search_clinics
from apps.directory.views import AutocompleteView  # noqa: F401  (same suggestions at the older URL)


def refused(exc):
    return Response({'success': False, 'message': str(exc)}, status=400)


class GlobalSearchView(APIView):
    """Clinics, dentists and treatments for one query. Accepts every clinic filter."""
    permission_classes = [AllowAny]

    def get(self, request):
        params = request.query_params.dict()
        params.setdefault('radius_km', params.pop('radius', ''))
        params.setdefault('price_max', params.pop('max_price', ''))
        if params.get('is_emergency') == 'true':
            params['emergency'] = 'true'
        try:
            clinics, info = search_clinics(params)
        except SearchError as exc:
            return refused(exc)
        q = params.get('q', '').strip()
        dentists, treatments = Dentist.objects.none(), Treatment.objects.none()
        if q:
            dentists = Dentist.objects.public().filter(
                Q(full_name__icontains=q) | Q(specializations__icontains=q)).select_related('clinic')[:20]
            treatments = Treatment.objects.filter(is_published=True).filter(
                Q(name__icontains=q) | Q(name_ne__icontains=q) | Q(aliases__icontains=q))[:10]
        context = {'request': request}
        return Response({'success': True, 'data': {
            'query': q,
            'interpreted': info,
            'clinics': PublicClinicListSerializer(with_list_data(clinics)[:20], many=True, context=context).data,
            'dentists': DentistListSerializer(dentists, many=True, context=context).data,
            'treatments': list(treatments.values('name', 'slug', 'summary')),
            'total': clinics.count(),
        }})


class NearbySearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        params = request.query_params.dict()
        if not params.get('lat') or not params.get('lng'):
            return Response({'success': False, 'message': 'lat and lng parameters are required.'}, status=400)
        params.setdefault('radius_km', '5')
        params['sort'] = 'nearest'
        try:
            clinics, _ = search_clinics(params)
        except SearchError as exc:
            return refused(exc)
        data = PublicClinicListSerializer(with_list_data(clinics)[:30], many=True, context={'request': request}).data
        return Response({'success': True, 'data': {
            'lat': float(params['lat']), 'lng': float(params['lng']), 'radius_km': float(params['radius_km']),
            'count': len(data), 'clinics': data,
        }})


class FilterOptionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        cities = Clinic.objects.public().exclude(city='').order_by('city').values_list('city', flat=True).distinct()
        specializations = {
            s for row in Dentist.objects.public().values_list('specializations', flat=True) for s in row or []
        }
        return Response({'success': True, 'data': {
            'cities': list(cities),
            'specializations': sorted(specializations),
            'treatments': list(Treatment.objects.filter(is_published=True).values('name', 'slug')),
        }})
