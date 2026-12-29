import logging
import uuid

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets, mixins
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from utils.pagination import StandardResultsPagination
from utils.permissions import IsAdminUser, IsOwnerOrAdmin, IsDentist
from .models import Dentist, DentistAvailability, DentistLeave
from .serializers import (
    DentistListSerializer,
    DentistDetailSerializer,
    DentistCreateUpdateSerializer,
    DentistAvailabilitySerializer,
    DentistLeaveSerializer,
)

logger = logging.getLogger(__name__)

CHECKED_FIELDS = {
    'full_name', 'bio', 'profile_photo', 'clinic', 'specializations', 'qualifications', 'experience_years', 'nmcn_number',
}


class DentistViewSet(viewsets.ModelViewSet):
    pagination_class = StandardResultsPagination

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'availability'):
            return [AllowAny()]
        if self.action == 'create':
            return [IsAuthenticated(), IsDentist()]
        if self.action in ('update', 'partial_update', 'leaves'):
            return [IsAuthenticated(), IsOwnerOrAdmin()]
        if self.action == 'destroy':
            return [IsAuthenticated(), IsAdminUser()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return DentistDetailSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return DentistCreateUpdateSerializer
        return DentistListSerializer

    def get_queryset(self):
        qs = Dentist.objects.filter(is_active=True, deleted_at__isnull=True)
        user = self.request.user
        if user.is_authenticated and user.is_platform_admin:
            pass
        elif user.is_authenticated and self.action != 'list':
            qs = qs.filter(Q(is_published=True) | Q(user=user))
        else:
            qs = qs.public()
        qs = qs.select_related('user', 'clinic')

        # Search
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(full_name__icontains=search) |
                Q(bio__icontains=search) |
                Q(clinic__name__icontains=search)
            )

        # Filters
        clinic = self.request.query_params.get('clinic')
        if clinic:
            qs = qs.filter(clinic__slug=clinic)

        gender = self.request.query_params.get('gender')
        if gender:
            qs = qs.filter(gender=gender)

        min_rating = self.request.query_params.get('min_rating')
        if min_rating:
            try:
                qs = qs.filter(average_rating__gte=float(min_rating))
            except ValueError:
                pass

        is_available = self.request.query_params.get('is_available')
        if is_available is not None:
            qs = qs.filter(is_available=is_available.lower() == 'true')

        language = self.request.query_params.get('language')
        if language:
            # JSONField list contains() — works on PostgreSQL
            qs = qs.filter(languages_spoken__contains=[language])

        # specializations filter (comma-separated)
        specialization = self.request.query_params.get('specialization')
        if specialization:
            qs = qs.filter(specializations__contains=[specialization])

        city = self.request.query_params.get('city')
        if city:
            qs = qs.filter(Q(clinic__city__icontains=city) | Q(clinic__location__slug=city))

        # Ordering
        ordering = self.request.query_params.get('ordering', '-average_rating')
        allowed = ['average_rating', '-average_rating', 'experience_years', '-experience_years', 'full_name', '-full_name']
        if ordering in allowed:
            qs = qs.order_by(ordering, 'full_name', 'pk')

        return qs

    def get_object(self):
        """Profiles can be fetched by ID or by slug."""
        value = self.kwargs['pk']
        try:
            lookup = {'pk': uuid.UUID(value)}
        except ValueError:
            lookup = {'slug': value}
        dentist = get_object_or_404(self.get_queryset(), **lookup)
        self.check_object_permissions(self.request, dentist)
        return dentist

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = DentistListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = DentistListSerializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = DentistDetailSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        # A dentist user creates their own profile
        if hasattr(request.user, 'dentist_profile'):
            return Response(
                {'success': False, 'message': 'Dentist profile already exists.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = DentistCreateUpdateSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        dentist = serializer.save(user=request.user)
        logger.info('Dentist profile created for user=%s', request.user.id)
        return Response({
            'success': True,
            'message': 'Dentist profile created. Awaiting verification.',
            'data': DentistDetailSerializer(dentist, context={'request': request}).data,
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        serializer = DentistCreateUpdateSerializer(
            instance, data=request.data, partial=partial, context={'request': request}
        )
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        dentist = serializer.save()
        if not request.user.is_platform_admin and CHECKED_FIELDS & set(serializer.validated_data):
            # Professional claims are checked again before they are shown.
            dentist.is_published = dentist.is_verified = False
            dentist.save(update_fields=['is_published', 'is_verified', 'updated_at'])
        return Response({
            'success': True,
            'data': DentistDetailSerializer(dentist, context={'request': request}).data,
        })

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        instance.soft_delete()
        return Response({'success': True, 'message': 'Dentist profile deactivated.'})

    @action(detail=True, methods=['get'], url_path='availability')
    def availability(self, request, pk=None):
        """Return the dentist's weekly availability schedule with slots."""
        dentist = self.get_object()
        availabilities = dentist.availabilities.all().order_by('day_of_week')
        serializer = DentistAvailabilitySerializer(availabilities, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    @action(detail=True, methods=['get', 'post'], url_path='leaves')
    def leaves(self, request, pk=None):
        dentist = self.get_object()
        self.check_object_permissions(request, dentist)

        if request.method == 'GET':
            leaves = dentist.leaves.order_by('-start_date')
            serializer = DentistLeaveSerializer(leaves, many=True)
            return Response({'success': True, 'data': serializer.data})

        serializer = DentistLeaveSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save(dentist=dentist)
        return Response({'success': True, 'data': serializer.data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='book-slot')
    def book_slot(self, request, pk=None):
        """
        Validate that a requested slot is available for this dentist on a given date.
        Actual appointment creation lives in the appointments app.
        Returns available slots for the requested date.
        """
        dentist = self.get_object()
        date_str = request.data.get('date')

        if not date_str:
            return Response(
                {'success': False, 'message': 'date (YYYY-MM-DD) is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from datetime import date as date_cls
        try:
            requested_date = date_cls.fromisoformat(date_str)
        except ValueError:
            return Response(
                {'success': False, 'message': 'Invalid date format. Use YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if dentist is on leave
        on_leave = dentist.leaves.filter(
            start_date__lte=requested_date,
            end_date__gte=requested_date,
            is_approved=True,
        ).exists()

        if on_leave:
            return Response({
                'success': False,
                'message': f'Dr. {dentist.full_name} is on approved leave on {date_str}.',
                'available_slots': [],
            })

        day_of_week = requested_date.weekday()  # 0=Mon
        try:
            avail = dentist.availabilities.get(day_of_week=day_of_week, is_available=True)
        except DentistAvailability.DoesNotExist:
            return Response({
                'success': False,
                'message': f'Dr. {dentist.full_name} is not available on this day.',
                'available_slots': [],
            })

        slots = [
            {'start': s.strftime('%H:%M'), 'end': e.strftime('%H:%M'), 'date': date_str}
            for s, e in avail.get_slots()
        ]

        return Response({
            'success': True,
            'dentist': dentist.full_name,
            'date': date_str,
            'available_slots': slots,
        })


class DentistAvailabilityViewSet(viewsets.ModelViewSet):
    """CRUD for a dentist's weekly availability schedule."""
    serializer_class = DentistAvailabilitySerializer
    pagination_class = StandardResultsPagination

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsOwnerOrAdmin()]

    def get_queryset(self):
        qs = DentistAvailability.objects.select_related('dentist')
        dentist_id = self.request.query_params.get('dentist')
        if dentist_id:
            qs = qs.filter(dentist__id=dentist_id)
        return qs.order_by('day_of_week')

    def _get_dentist(self, request):
        try:
            return request.user.dentist_profile
        except Dentist.DoesNotExist:
            return None

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        dentist = self._get_dentist(request)
        if not dentist:
            return Response(
                {'success': False, 'message': 'Dentist profile not found.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        # Use update_or_create to handle unique_together gracefully
        avail, created = DentistAvailability.objects.update_or_create(
            dentist=dentist,
            day_of_week=serializer.validated_data['day_of_week'],
            defaults={k: v for k, v in serializer.validated_data.items() if k != 'day_of_week'},
        )
        resp_serializer = self.get_serializer(avail)
        return Response(
            {'success': True, 'data': resp_serializer.data},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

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
        instance.delete()
        return Response({'success': True, 'message': 'Availability slot deleted.'})
