import logging
import math

from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.response import Response

from utils.pagination import StandardResultsPagination
from utils.permissions import IsClinicOwner, IsAdminUser, IsClinicOwnerOrAdmin
from .models import Clinic, ClinicService, ClinicGallery
from .serializers import (
    ClinicListSerializer,
    ClinicDetailSerializer,
    ClinicCreateUpdateSerializer,
    ClinicServiceSerializer,
    ClinicGallerySerializer,
)

logger = logging.getLogger(__name__)


def _haversine_distance(lat1, lon1, lat2, lon2):
    """Return distance in km between two (lat, lon) points."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class ClinicViewSet(viewsets.ModelViewSet):
    pagination_class = StandardResultsPagination
    lookup_field = 'slug'

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'nearby'):
            return [AllowAny()]
        if self.action == 'create':
            return [IsAuthenticated(), IsClinicOwner()]
        if self.action in ('update', 'partial_update', 'services', 'gallery', 'toggle_emergency'):
            return [IsAuthenticated(), IsClinicOwnerOrAdmin()]
        if self.action == 'verify':
            return [IsAuthenticated(), IsAdminUser()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ClinicDetailSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return ClinicCreateUpdateSerializer
        return ClinicListSerializer

    def get_queryset(self):
        qs = Clinic.objects.filter(is_active=True, deleted_at__isnull=True).select_related('owner')

        # Text search
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search) |
                Q(address__icontains=search) |
                Q(city__icontains=search)
            )

        # Filters
        city = self.request.query_params.get('city')
        if city:
            qs = qs.filter(city__icontains=city)

        district = self.request.query_params.get('district')
        if district:
            qs = qs.filter(district=district)

        is_verified = self.request.query_params.get('is_verified')
        if is_verified is not None:
            qs = qs.filter(is_verified=is_verified.lower() == 'true')

        is_emergency = self.request.query_params.get('is_emergency_available')
        if is_emergency is not None:
            qs = qs.filter(is_emergency_available=is_emergency.lower() == 'true')

        accepts_insurance = self.request.query_params.get('accepts_insurance')
        if accepts_insurance is not None:
            qs = qs.filter(accepts_insurance=accepts_insurance.lower() == 'true')

        min_rating = self.request.query_params.get('min_rating')
        if min_rating:
            try:
                qs = qs.filter(average_rating__gte=float(min_rating))
            except ValueError:
                pass

        # open_now filter
        open_now = self.request.query_params.get('open_now')
        if open_now and open_now.lower() == 'true':
            from django.utils import timezone as tz
            now = tz.localtime(tz.now())
            day_key = now.strftime('%a').lower()
            current_time = now.strftime('%H:%M')
            # Filter in Python since opening_hours is a JSONField with variable structure
            ids = [
                c.id for c in qs
                if not c.opening_hours.get(day_key, {}).get('is_closed', True)
                and c.opening_hours.get(day_key, {}).get('open', '99:99') <= current_time
                and c.opening_hours.get(day_key, {}).get('close', '00:00') >= current_time
            ]
            qs = qs.filter(id__in=ids)

        # Ordering
        ordering = self.request.query_params.get('ordering', '-average_rating')
        allowed_orderings = ['average_rating', '-average_rating', 'name', '-name', 'created_at', '-created_at', 'total_reviews', '-total_reviews']
        if ordering in allowed_orderings:
            qs = qs.order_by(ordering)

        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = ClinicListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = ClinicListSerializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = ClinicDetailSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = ClinicCreateUpdateSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        clinic = serializer.save(owner=request.user)
        logger.info('Clinic created: %s by user=%s', clinic.name, request.user.id)
        return Response({
            'success': True,
            'message': 'Clinic created successfully. Awaiting verification.',
            'data': ClinicDetailSerializer(clinic, context={'request': request}).data,
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        serializer = ClinicCreateUpdateSerializer(instance, data=request.data, partial=partial, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        clinic = serializer.save()
        return Response({
            'success': True,
            'message': 'Clinic updated.',
            'data': ClinicDetailSerializer(clinic, context={'request': request}).data,
        })

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        instance.soft_delete()
        return Response({'success': True, 'message': 'Clinic deactivated.'})

    @action(detail=False, methods=['get'], url_path='nearby')
    def nearby(self, request):
        """Return clinics within radius_km of (lat, lng). Defaults: radius=10 km."""
        try:
            lat = float(request.query_params['lat'])
            lng = float(request.query_params['lng'])
        except (KeyError, ValueError):
            return Response(
                {'success': False, 'message': 'lat and lng query params are required as floats.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        radius_km = float(request.query_params.get('radius_km', 10))

        all_clinics = Clinic.objects.filter(
            is_active=True,
            deleted_at__isnull=True,
            latitude__isnull=False,
            longitude__isnull=False,
        )

        nearby = []
        for clinic in all_clinics:
            dist = _haversine_distance(lat, lng, float(clinic.latitude), float(clinic.longitude))
            if dist <= radius_km:
                nearby.append((dist, clinic))

        nearby.sort(key=lambda x: x[0])
        clinics = [c for _, c in nearby]

        page = self.paginate_queryset(clinics)
        if page is not None:
            serializer = ClinicListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = ClinicListSerializer(clinics, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    @action(detail=True, methods=['get', 'post', 'delete'], url_path='services')
    def services(self, request, slug=None):
        clinic = self.get_object()
        if request.method == 'GET':
            services = clinic.services.filter(is_active=True)
            serializer = ClinicServiceSerializer(services, many=True)
            return Response({'success': True, 'data': serializer.data})

        self.check_object_permissions(request, clinic)

        if request.method == 'POST':
            serializer = ClinicServiceSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
            serializer.save(clinic=clinic)
            return Response({'success': True, 'data': serializer.data}, status=status.HTTP_201_CREATED)

        if request.method == 'DELETE':
            service_id = request.data.get('service_id')
            deleted, _ = clinic.services.filter(id=service_id).delete()
            if not deleted:
                return Response({'success': False, 'message': 'Service not found.'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'success': True, 'message': 'Service deleted.'})

    @action(detail=True, methods=['get', 'post', 'delete'], url_path='gallery')
    def gallery(self, request, slug=None):
        clinic = self.get_object()
        if request.method == 'GET':
            images = clinic.gallery.all()
            serializer = ClinicGallerySerializer(images, many=True, context={'request': request})
            return Response({'success': True, 'data': serializer.data})

        self.check_object_permissions(request, clinic)

        if request.method == 'POST':
            serializer = ClinicGallerySerializer(data=request.data, context={'request': request})
            if not serializer.is_valid():
                return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
            serializer.save(clinic=clinic)
            return Response({'success': True, 'data': serializer.data}, status=status.HTTP_201_CREATED)

        if request.method == 'DELETE':
            image_id = request.data.get('image_id')
            deleted, _ = clinic.gallery.filter(id=image_id).delete()
            if not deleted:
                return Response({'success': False, 'message': 'Image not found.'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'success': True, 'message': 'Image deleted.'})

    @action(detail=True, methods=['post'], url_path='verify', permission_classes=[IsAuthenticated, IsAdminUser])
    def verify(self, request, slug=None):
        clinic = self.get_object()
        new_status = request.data.get('status')
        if new_status not in ('verified', 'rejected', 'pending'):
            return Response(
                {'success': False, 'message': 'status must be one of: verified, rejected, pending'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        clinic.verification_status = new_status
        clinic.is_verified = new_status == 'verified'
        clinic.save(update_fields=['verification_status', 'is_verified', 'updated_at'])

        from .tasks import send_clinic_verification_email
        try:
            send_clinic_verification_email.delay(str(clinic.id), new_status)
        except Exception:
            logger.exception('Failed to enqueue verification email for clinic=%s', clinic.id)

        logger.info('Clinic %s verification status set to %s by admin=%s', clinic.slug, new_status, request.user.id)
        return Response({
            'success': True,
            'message': f'Clinic status updated to {new_status}.',
            'data': {'id': str(clinic.id), 'verification_status': new_status, 'is_verified': clinic.is_verified},
        })

    @action(detail=True, methods=['post'], url_path='toggle-emergency')
    def toggle_emergency(self, request, slug=None):
        clinic = self.get_object()
        self.check_object_permissions(request, clinic)
        clinic.is_emergency_available = not clinic.is_emergency_available
        clinic.save(update_fields=['is_emergency_available', 'updated_at'])
        return Response({
            'success': True,
            'message': f'Emergency availability set to {clinic.is_emergency_available}.',
            'data': {'is_emergency_available': clinic.is_emergency_available},
        })


class ClinicServiceViewSet(viewsets.ModelViewSet):
    serializer_class = ClinicServiceSerializer
    pagination_class = StandardResultsPagination

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsClinicOwnerOrAdmin()]

    def get_queryset(self):
        return ClinicService.objects.filter(is_active=True).select_related('clinic')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        clinic_slug = request.query_params.get('clinic')
        if clinic_slug:
            qs = qs.filter(clinic__slug=clinic_slug)
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        clinic_id = request.data.get('clinic')
        try:
            clinic = Clinic.objects.get(id=clinic_id, owner=request.user, is_active=True)
        except Clinic.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Clinic not found or you are not the owner.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save(clinic=clinic)
        return Response({'success': True, 'data': serializer.data}, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response({'success': True, 'data': serializer.data})

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        instance.is_active = False
        instance.save(update_fields=['is_active'])
        return Response({'success': True, 'message': 'Service deactivated.'})
