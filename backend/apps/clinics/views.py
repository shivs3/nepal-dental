import logging

from django.db.models import Prefetch, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.directory.models import ClinicSubmission
from apps.directory.places import assign_location
from apps.directory.search import SearchError, search_clinics
from apps.directory.serializers import ClinicPayloadSerializer
from utils.pagination import StandardResultsPagination
from utils.permissions import IsClinicOwner, IsAdminUser, IsClinicOwnerOrAdmin
from .models import Clinic, ClinicService
from .serializers import (
    ClinicDetailSerializer,
    ClinicCreateUpdateSerializer,
    ClinicServiceSerializer,
    ClinicGallerySerializer,
)
from .serializers_public import PublicClinicDetailSerializer, PublicClinicListSerializer

logger = logging.getLogger(__name__)

WAITING = 'Saved. It will be shown publicly once we have checked it.'
VERIFY_STATUSES = ('verified', 'partially_verified', 'unverified', 'needs_update', 'inactive', 'pending', 'rejected')
# Settings the public never sees; an owner changes these without review.
PRIVATE_FIELDS = {'khalti_merchant_id', 'esewa_merchant_code', 'bank_details'}


def is_admin(user):
    return user.is_authenticated and user.is_platform_admin


def with_list_data(qs):
    return qs.prefetch_related(Prefetch(
        'services', to_attr='confirmed_services',
        queryset=ClinicService.objects.filter(
            is_active=True, is_approved=True, is_confirmed=True, treatment__is_published=True,
        ).select_related('treatment'),
    ))


class ClinicViewSet(viewsets.ModelViewSet):
    pagination_class = StandardResultsPagination
    lookup_field = 'slug'
    filter_backends = []  # search_clinics handles every filter

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'nearby'):
            return [AllowAny()]
        if self.action in ('services', 'gallery') and self.request.method == 'GET':
            return [AllowAny()]
        if self.action in ('create', 'mine'):
            return [IsAuthenticated(), IsClinicOwner()]
        if self.action == 'verify':
            return [IsAuthenticated(), IsAdminUser()]
        return [IsAuthenticated(), IsClinicOwnerOrAdmin()]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PublicClinicDetailSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return ClinicCreateUpdateSerializer
        return PublicClinicListSerializer

    def get_queryset(self):
        """Public listings, plus an owner's own and, for administrators, all of them."""
        qs = Clinic.objects.filter(is_active=True, deleted_at__isnull=True).select_related('owner', 'location__parent__parent')
        user = self.request.user
        if is_admin(user):
            return qs
        public = qs & Clinic.objects.public()
        return public | qs.filter(owner=user) if user.is_authenticated else public

    def _search(self, params):
        try:
            qs, info = search_clinics(params)
        except SearchError as exc:
            return Response({'success': False, 'message': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        page = self.paginate_queryset(with_list_data(qs))
        response = self.get_paginated_response(
            PublicClinicListSerializer(page, many=True, context={'request': self.request}).data)
        response.data['interpreted'] = info
        return response

    def list(self, request, *args, **kwargs):
        return self._search(request.query_params)

    @action(detail=False, methods=['get'], url_path='mine')
    def mine(self, request):
        clinics = Clinic.objects.filter(owner=request.user, is_active=True, deleted_at__isnull=True)
        pending = ClinicSubmission.objects.filter(clinic__in=clinics, status='pending').values_list('clinic_id', flat=True)
        pending = set(pending)
        data = ClinicDetailSerializer(clinics, many=True, context={'request': request}).data
        for row, clinic in zip(data, clinics):
            row['has_pending_changes'] = clinic.pk in pending
        return Response({'success': True, 'data': data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = PublicClinicDetailSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = ClinicCreateUpdateSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        clinic = serializer.save(owner=request.user, verification_status='pending')
        if assign_location(clinic):
            clinic.save()
        logger.info('Clinic created: %s by user=%s', clinic.name, request.user.id)
        return Response({
            'success': True,
            'message': 'Clinic submitted. We will check the details before it is published.',
            'data': ClinicDetailSerializer(clinic, context={'request': request}).data,
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        serializer = ClinicCreateUpdateSerializer(instance, data=request.data, partial=partial, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        message = 'Clinic updated.'
        if instance.is_public and not is_admin(request.user):
            clinic, message = self._propose(request, instance, serializer.validated_data)
        else:
            clinic = serializer.save()
        return Response({
            'success': True,
            'message': message,
            'data': ClinicDetailSerializer(clinic, context={'request': request}).data,
        })

    def _propose(self, request, clinic, data):
        """Hold an owner's changes to a public listing for approval."""
        private = {k: v for k, v in data.items() if k in PRIVATE_FIELDS}
        if private:
            for name, value in private.items():
                setattr(clinic, name, value)
            clinic.save(update_fields=[*private, 'updated_at'])
        for field, purpose in (('logo', 'logo'), ('cover_image', 'cover')):
            if data.get(field):
                clinic.gallery.create(
                    image=data[field], purpose=purpose, is_approved=False,
                    rights_note=f'Uploaded by the clinic owner, {request.user.email}',
                )
        changed = {
            k: v for k, v in data.items()
            if k not in PRIVATE_FIELDS and k not in ('logo', 'cover_image') and getattr(clinic, k) != v
        }
        payload = ClinicPayloadSerializer(changed).data if changed else {}
        if not changed:
            return clinic, WAITING if data.get('logo') or data.get('cover_image') else 'Saved.'
        payload = {k: v for k, v in payload.items() if k in changed}
        ClinicSubmission.objects.create(
            kind='update', clinic=clinic, submitted_by=request.user, contact_name=request.user.full_name,
            contact_phone=str(request.user.phone or ''), contact_email=request.user.email, payload=payload,
        )
        return clinic, WAITING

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
        """Clinics within radius_km (default 10) of lat, lng, nearest first."""
        params = request.query_params.dict()
        if not params.get('lat') or not params.get('lng'):
            return Response(
                {'success': False, 'message': 'lat and lng query params are required as floats.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        params['radius_km'] = params.get('radius_km') or params.get('radius') or '10'
        params.setdefault('sort', 'nearest')
        return self._search(params)

    def _manages(self, clinic):
        user = self.request.user
        return is_admin(user) or (user.is_authenticated and clinic.owner_id == user.pk)

    @action(detail=True, methods=['get', 'post', 'delete'], url_path='services')
    def services(self, request, slug=None):
        clinic = self.get_object()
        if request.method == 'GET':
            services = clinic.services.filter(is_active=True)
            if not self._manages(clinic):
                services = services.filter(is_approved=True, is_confirmed=True)
            serializer = ClinicServiceSerializer(services, many=True)
            return Response({'success': True, 'data': serializer.data})

        self.check_object_permissions(request, clinic)

        if request.method == 'POST':
            serializer = ClinicServiceSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
            admin = is_admin(request.user)
            serializer.save(clinic=clinic, is_approved=admin, is_confirmed=True)
            return Response({'success': True, 'data': serializer.data, 'message': 'Saved.' if admin else WAITING},
                            status=status.HTTP_201_CREATED)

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
            images = clinic.gallery.filter(purpose='photo')
            if not self._manages(clinic):
                images = images.filter(is_approved=True)
            serializer = ClinicGallerySerializer(images, many=True, context={'request': request})
            return Response({'success': True, 'data': serializer.data})

        self.check_object_permissions(request, clinic)

        if request.method == 'POST':
            serializer = ClinicGallerySerializer(data=request.data, context={'request': request})
            if not serializer.is_valid():
                return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
            admin = is_admin(request.user)
            serializer.save(clinic=clinic, is_approved=admin, rights_note=f'Uploaded by {request.user.email}')
            return Response({'success': True, 'data': serializer.data, 'message': 'Saved.' if admin else WAITING},
                            status=status.HTTP_201_CREATED)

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
        if new_status not in VERIFY_STATUSES:
            return Response(
                {'success': False, 'message': f'status must be one of: {", ".join(VERIFY_STATUSES)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        clinic.verification_status = new_status
        clinic._changed_by = request.user
        clinic._verification_note = str(request.data.get('note', ''))
        clinic.save(update_fields=['verification_status', 'updated_at'])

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
        qs = ClinicService.objects.filter(is_active=True).select_related('clinic', 'treatment')
        user = self.request.user
        if is_admin(user):
            return qs
        public = Q(clinic__in=Clinic.objects.public(), is_approved=True, is_confirmed=True)
        return qs.filter(public | Q(clinic__owner=user)) if user.is_authenticated else qs.filter(public)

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
        serializer.save(clinic=clinic, is_approved=is_admin(request.user), is_confirmed=True)
        return Response({'success': True, 'data': serializer.data, 'message': WAITING}, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save(is_approved=is_admin(request.user))
        return Response({'success': True, 'data': serializer.data, 'message': WAITING})

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        instance.is_active = False
        instance.save(update_fields=['is_active'])
        return Response({'success': True, 'message': 'Service deactivated.'})
