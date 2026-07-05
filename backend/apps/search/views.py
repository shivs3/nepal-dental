import math
from django.db import models as dj_models
from django.db.models import Q, Avg, Count, F, FloatField, ExpressionWrapper
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .serializers import (
    SearchClinicSerializer, SearchDentistSerializer, SearchServiceSerializer,
    NearbyClinicSerializer, AutocompleteSerializer,
)


def _haversine_distance_sql(lat, lng):
    """
    Return a raw SQL expression fragment for Haversine distance in km.
    Assumes the table has latitude and longitude columns.
    """
    return (
        f"(6371 * acos("
        f"cos(radians({lat})) * cos(radians(latitude)) * "
        f"cos(radians(longitude) - radians({lng})) + "
        f"sin(radians({lat})) * sin(radians(latitude))"
        f"))"
    )


class GlobalSearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        city = request.query_params.get('city', '').strip()
        lat = request.query_params.get('lat')
        lng = request.query_params.get('lng')
        radius = request.query_params.get('radius', 50)
        min_rating = request.query_params.get('min_rating')
        max_price = request.query_params.get('max_price')
        is_emergency = request.query_params.get('is_emergency')
        specialization = request.query_params.get('specialization', '').strip()
        open_now = request.query_params.get('open_now')

        clinics_data = []
        dentists_data = []
        services_data = []

        try:
            from apps.clinics.models import Clinic
            clinic_qs = Clinic.objects.filter(is_active=True)

            if q:
                clinic_qs = clinic_qs.filter(
                    Q(name__icontains=q) |
                    Q(description__icontains=q) |
                    Q(city__icontains=q) |
                    Q(address__icontains=q)
                )
            if city:
                clinic_qs = clinic_qs.filter(city__icontains=city)
            if is_emergency and is_emergency.lower() == 'true':
                clinic_qs = clinic_qs.filter(is_emergency=True)
            if min_rating:
                try:
                    clinic_qs = clinic_qs.filter(average_rating__gte=float(min_rating))
                except (ValueError, TypeError):
                    pass
            if specialization:
                clinic_qs = clinic_qs.filter(specializations__icontains=specialization)

            clinic_qs = clinic_qs.select_related().order_by('-is_verified', '-average_rating')[:20]

            for c in clinic_qs:
                clinics_data.append({
                    'id': c.id,
                    'name': getattr(c, 'name', ''),
                    'slug': getattr(c, 'slug', ''),
                    'city': getattr(c, 'city', ''),
                    'address': getattr(c, 'address', ''),
                    'average_rating': float(getattr(c, 'average_rating', 0) or 0),
                    'total_reviews': getattr(c, 'total_reviews', 0) or 0,
                    'is_verified': getattr(c, 'is_verified', False),
                    'is_emergency': getattr(c, 'is_emergency', False),
                    'specializations': getattr(c, 'specializations', []) or [],
                    'logo': str(c.logo) if getattr(c, 'logo', None) else None,
                })
        except Exception:
            pass

        try:
            from apps.dentists.models import Dentist
            dentist_qs = Dentist.objects.filter(is_active=True)

            if q:
                dentist_qs = dentist_qs.filter(
                    Q(user__first_name__icontains=q) |
                    Q(user__last_name__icontains=q) |
                    Q(specialization__icontains=q) |
                    Q(bio__icontains=q)
                )
            if specialization:
                dentist_qs = dentist_qs.filter(specialization__icontains=specialization)
            if city:
                dentist_qs = dentist_qs.filter(city__icontains=city)
            if min_rating:
                try:
                    dentist_qs = dentist_qs.filter(average_rating__gte=float(min_rating))
                except (ValueError, TypeError):
                    pass

            dentist_qs = dentist_qs.select_related('user').order_by('-is_verified', '-average_rating')[:20]

            for d in dentist_qs:
                dentists_data.append({
                    'id': d.id,
                    'full_name': d.user.full_name if hasattr(d, 'user') else '',
                    'specialization': getattr(d, 'specialization', ''),
                    'city': getattr(d, 'city', ''),
                    'average_rating': float(getattr(d, 'average_rating', 0) or 0),
                    'years_experience': getattr(d, 'years_experience', 0) or 0,
                    'is_verified': getattr(d, 'is_verified', False),
                    'avatar': str(d.user.avatar) if hasattr(d, 'user') and d.user.avatar else None,
                })
        except Exception:
            pass

        try:
            from apps.clinics.models import Service
            service_qs = Service.objects.filter(is_active=True)

            if q:
                service_qs = service_qs.filter(
                    Q(name__icontains=q) |
                    Q(description__icontains=q) |
                    Q(category__icontains=q)
                )
            if max_price:
                try:
                    service_qs = service_qs.filter(price_min__lte=float(max_price))
                except (ValueError, TypeError):
                    pass

            service_qs = service_qs.select_related('clinic')[:20]

            for s in service_qs:
                services_data.append({
                    'id': s.id,
                    'name': getattr(s, 'name', ''),
                    'category': getattr(s, 'category', ''),
                    'price_min': getattr(s, 'price_min', None),
                    'price_max': getattr(s, 'price_max', None),
                    'clinic_name': s.clinic.name if hasattr(s, 'clinic') else '',
                    'clinic_id': s.clinic.id if hasattr(s, 'clinic') else None,
                })
        except Exception:
            pass

        return Response({
            'success': True,
            'data': {
                'query': q,
                'clinics': SearchClinicSerializer(clinics_data, many=True, context={'request': request}).data,
                'dentists': SearchDentistSerializer(dentists_data, many=True, context={'request': request}).data,
                'services': SearchServiceSerializer(services_data, many=True).data,
                'total': len(clinics_data) + len(dentists_data) + len(services_data),
            }
        })


class NearbySearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        lat = request.query_params.get('lat')
        lng = request.query_params.get('lng')
        radius_km = float(request.query_params.get('radius_km', 5))

        if not lat or not lng:
            return Response(
                {'success': False, 'error': 'lat and lng parameters are required.'},
                status=400,
            )

        try:
            lat = float(lat)
            lng = float(lng)
        except (ValueError, TypeError):
            return Response(
                {'success': False, 'error': 'lat and lng must be numeric.'},
                status=400,
            )

        results = []
        try:
            from apps.clinics.models import Clinic
            from django.db import connection

            distance_expr = _haversine_distance_sql(lat, lng)
            raw_sql = f"""
                SELECT id, name, slug, city, address, latitude, longitude,
                       average_rating, is_emergency, is_verified, phone,
                       {distance_expr} AS distance_km
                FROM clinics_clinic
                WHERE is_active = TRUE
                  AND latitude IS NOT NULL
                  AND longitude IS NOT NULL
                  AND {distance_expr} <= %s
                ORDER BY distance_km ASC
                LIMIT 30
            """
            with connection.cursor() as cursor:
                cursor.execute(raw_sql, [radius_km])
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()

            for row in rows:
                obj = dict(zip(columns, row))
                results.append({
                    'id': obj['id'],
                    'name': obj.get('name', ''),
                    'slug': obj.get('slug', ''),
                    'city': obj.get('city', ''),
                    'address': obj.get('address', ''),
                    'latitude': obj.get('latitude'),
                    'longitude': obj.get('longitude'),
                    'distance_km': round(float(obj.get('distance_km', 0)), 2),
                    'average_rating': float(obj.get('average_rating') or 0),
                    'is_emergency': bool(obj.get('is_emergency', False)),
                    'is_verified': bool(obj.get('is_verified', False)),
                    'phone': obj.get('phone', ''),
                })
        except Exception as exc:
            return Response({'success': False, 'error': str(exc)}, status=500)

        serializer = NearbyClinicSerializer(results, many=True)
        return Response({
            'success': True,
            'data': {
                'lat': lat,
                'lng': lng,
                'radius_km': radius_km,
                'count': len(results),
                'clinics': serializer.data,
            }
        })


class AutocompleteView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if len(q) < 2:
            return Response({'success': True, 'data': []})

        suggestions = []

        try:
            from apps.clinics.models import Clinic
            clinics = Clinic.objects.filter(
                is_active=True, name__icontains=q
            ).values('id', 'name', 'city')[:5]
            for c in clinics:
                suggestions.append({
                    'type': 'clinic',
                    'label': f"{c['name']} ({c['city']})",
                    'value': c['name'],
                    'id': str(c['id']),
                })
        except Exception:
            pass

        try:
            from apps.clinics.models import Clinic
            cities = (
                Clinic.objects.filter(is_active=True, city__icontains=q)
                .values_list('city', flat=True)
                .distinct()[:5]
            )
            for city in cities:
                suggestions.append({
                    'type': 'city',
                    'label': city,
                    'value': city,
                    'id': None,
                })
        except Exception:
            pass

        try:
            from apps.dentists.models import Dentist
            specializations = (
                Dentist.objects.filter(is_active=True, specialization__icontains=q)
                .values_list('specialization', flat=True)
                .distinct()[:5]
            )
            seen = set()
            for spec in specializations:
                if spec and spec not in seen:
                    seen.add(spec)
                    suggestions.append({
                        'type': 'specialization',
                        'label': spec,
                        'value': spec,
                        'id': None,
                    })
        except Exception:
            pass

        serializer = AutocompleteSerializer(suggestions[:15], many=True)
        return Response({'success': True, 'data': serializer.data})


class FilterOptionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        cities = []
        specializations = []
        price_ranges = [
            {'label': 'Under NPR 500', 'min': 0, 'max': 500},
            {'label': 'NPR 500 - 2000', 'min': 500, 'max': 2000},
            {'label': 'NPR 2000 - 5000', 'min': 2000, 'max': 5000},
            {'label': 'NPR 5000+', 'min': 5000, 'max': None},
        ]

        try:
            from apps.clinics.models import Clinic
            cities = list(
                Clinic.objects.filter(is_active=True)
                .exclude(city='')
                .values_list('city', flat=True)
                .distinct()
                .order_by('city')
            )
        except Exception:
            pass

        try:
            from apps.dentists.models import Dentist
            specs = list(
                Dentist.objects.filter(is_active=True)
                .exclude(specialization='')
                .values_list('specialization', flat=True)
                .distinct()
                .order_by('specialization')
            )
            specializations = [s for s in specs if s]
        except Exception:
            pass

        return Response({
            'success': True,
            'data': {
                'cities': cities,
                'specializations': specializations,
                'price_ranges': price_ranges,
                'ratings': [1, 2, 3, 4, 5],
            }
        })
