import logging

from rest_framework import status, viewsets, mixins
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from utils.pagination import StandardResultsPagination
from .models import UserProfile, MedicalHistory, PatientDocument
from .serializers import (
    UserProfileSerializer,
    UserProfileUpdateSerializer,
    MedicalHistorySerializer,
    PatientDocumentSerializer,
    SavedClinicSerializer,
)

logger = logging.getLogger(__name__)


class UserProfileViewSet(
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Retrieve and update the authenticated user's profile."""
    permission_classes = [IsAuthenticated]

    def get_object(self):
        profile, _ = UserProfile.objects.get_or_create(user=self.request.user)
        return profile

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserProfileUpdateSerializer
        return UserProfileSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = UserProfileSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = UserProfileUpdateSerializer(instance, data=request.data, partial=partial)
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response({
            'success': True,
            'message': 'Profile updated successfully.',
            'data': UserProfileSerializer(instance, context={'request': request}).data,
        })

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)


class MedicalHistoryViewSet(viewsets.ModelViewSet):
    """CRUD for the authenticated patient's medical history records."""
    permission_classes = [IsAuthenticated]
    serializer_class = MedicalHistorySerializer
    pagination_class = StandardResultsPagination

    def get_queryset(self):
        return MedicalHistory.objects.filter(
            user=self.request.user,
            is_active=True,
            deleted_at__isnull=True,
        ).order_by('-date')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save(user=request.user)
        return Response({'success': True, 'data': serializer.data}, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response({'success': True, 'data': serializer.data})

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.soft_delete()
        return Response({'success': True, 'message': 'Medical history record deleted.'}, status=status.HTTP_200_OK)


class PatientDocumentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Upload and manage patient documents."""
    permission_classes = [IsAuthenticated]
    serializer_class = PatientDocumentSerializer
    pagination_class = StandardResultsPagination

    def get_queryset(self):
        qs = PatientDocument.objects.filter(
            user=self.request.user,
            is_active=True,
            deleted_at__isnull=True,
        ).order_by('-uploaded_at')
        doc_type = self.request.query_params.get('document_type')
        if doc_type:
            qs = qs.filter(document_type=doc_type)
        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save(user=request.user)
        return Response({'success': True, 'data': serializer.data}, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.soft_delete()
        return Response({'success': True, 'message': 'Document deleted.'}, status=status.HTTP_200_OK)


class SavedClinicsView(APIView):
    """GET list, POST add, DELETE remove saved clinics for the authenticated patient."""
    permission_classes = [IsAuthenticated]

    def _get_profile(self, user):
        profile, _ = UserProfile.objects.get_or_create(user=user)
        return profile

    def get(self, request):
        profile = self._get_profile(request.user)
        clinics = profile.saved_clinics.filter(is_active=True).order_by('name')
        serializer = SavedClinicSerializer(clinics, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def post(self, request):
        clinic_id = request.data.get('clinic_id')
        if not clinic_id:
            return Response({'success': False, 'message': 'clinic_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            from apps.clinics.models import Clinic
            clinic = Clinic.objects.get(id=clinic_id, is_active=True)
        except (Clinic.DoesNotExist, Exception):
            return Response({'success': False, 'message': 'Clinic not found.'}, status=status.HTTP_404_NOT_FOUND)

        profile = self._get_profile(request.user)
        profile.saved_clinics.add(clinic)
        return Response({'success': True, 'message': f'{clinic.name} added to saved clinics.'})

    def delete(self, request):
        clinic_id = request.data.get('clinic_id')
        if not clinic_id:
            return Response({'success': False, 'message': 'clinic_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            from apps.clinics.models import Clinic
            clinic = Clinic.objects.get(id=clinic_id)
        except (Clinic.DoesNotExist, Exception):
            return Response({'success': False, 'message': 'Clinic not found.'}, status=status.HTTP_404_NOT_FOUND)

        profile = self._get_profile(request.user)
        profile.saved_clinics.remove(clinic)
        return Response({'success': True, 'message': f'{clinic.name} removed from saved clinics.'})
