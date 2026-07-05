import math
from django.db import connection
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from .models import EmergencyRequest, EmergencyClinic
from .serializers import (
    EmergencyRequestSerializer, EmergencyRequestUpdateSerializer,
    EmergencyClinicSerializer,
)
from .tasks import notify_emergency_clinics


class EmergencyRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EmergencyRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Associate with logged-in user if authenticated
        patient = request.user if request.user.is_authenticated else None
        emergency = EmergencyRequest.objects.create(
            patient=patient,
            patient_name=serializer.validated_data['patient_name'],
            patient_phone=serializer.validated_data['patient_phone'],
            description=serializer.validated_data['description'],
            location_text=serializer.validated_data.get('location_text', ''),
            latitude=serializer.validated_data.get('latitude'),
            longitude=serializer.validated_data.get('longitude'),
            urgency_level=serializer.validated_data.get('urgency_level', 'high'),
        )

        # Notify emergency clinics asynchronously
        notify_emergency_clinics.delay(str(emergency.id))

        # Find nearest 3 emergency clinics to return
        nearest_clinics = _get_nearest_emergency_clinics(
            emergency.latitude, emergency.longitude, limit=3
        )
        clinic_serializer = EmergencyClinicSerializer(nearest_clinics, many=True)

        return Response({
            'success': True,
            'data': {
                'emergency': EmergencyRequestSerializer(emergency).data,
                'nearest_clinics': clinic_serializer.data,
            }
        }, status=status.HTTP_201_CREATED)


class EmergencyClinicListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        lat = request.query_params.get('lat')
        lng = request.query_params.get('lng')

        clinics = EmergencyClinic.objects.select_related('clinic').filter(
            clinic__is_active=True
        ).order_by('-is_24_hours', 'response_time_minutes')

        data = []
        for ec in clinics:
            ec_data = EmergencyClinicSerializer(ec).data
            if lat and lng:
                try:
                    clinic_lat = getattr(ec.clinic, 'latitude', None)
                    clinic_lng = getattr(ec.clinic, 'longitude', None)
                    if clinic_lat and clinic_lng:
                        dist = _haversine(float(lat), float(lng), float(clinic_lat), float(clinic_lng))
                        ec_data['distance_km'] = round(dist, 2)
                except (ValueError, TypeError):
                    pass
            data.append(ec_data)

        if lat and lng:
            data.sort(key=lambda x: x.get('distance_km') or 9999)

        return Response({'success': True, 'data': data, 'count': len(data)})


class EmergencyStatusView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        emergency = get_object_or_404(EmergencyRequest, pk=pk)
        # Only allow owner or admin to view
        if (request.user.is_authenticated and
                (request.user == emergency.patient or
                 request.user.is_staff or
                 getattr(request.user, 'role', '') == 'admin')):
            serializer = EmergencyRequestSerializer(emergency)
            return Response({'success': True, 'data': serializer.data})
        elif not request.user.is_authenticated and emergency.patient is None:
            # Anonymous emergency - allow viewing
            serializer = EmergencyRequestSerializer(emergency)
            return Response({'success': True, 'data': serializer.data})
        return Response({'success': False, 'error': 'Not authorized.'}, status=403)

    def patch(self, request, pk):
        if not (request.user.is_authenticated and
                (request.user.is_staff or getattr(request.user, 'role', '') == 'admin')):
            return Response({'success': False, 'error': 'Admin access required.'}, status=403)

        emergency = get_object_or_404(EmergencyRequest, pk=pk)
        serializer = EmergencyRequestUpdateSerializer(emergency, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        if emergency.status == 'resolved' and not emergency.resolved_at:
            emergency.resolve(notes=request.data.get('resolution_notes', ''))

        return Response({'success': True, 'data': EmergencyRequestSerializer(emergency).data})


def _haversine(lat1, lon1, lat2, lon2):
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _get_nearest_emergency_clinics(lat, lng, limit=3):
    """Return nearest EmergencyClinic instances sorted by distance."""
    qs = EmergencyClinic.objects.select_related('clinic').filter(clinic__is_active=True)

    if lat is not None and lng is not None:
        results = []
        for ec in qs:
            clinic_lat = getattr(ec.clinic, 'latitude', None)
            clinic_lng = getattr(ec.clinic, 'longitude', None)
            if clinic_lat and clinic_lng:
                dist = _haversine(float(lat), float(lng), float(clinic_lat), float(clinic_lng))
                ec.distance_km = round(dist, 2)
                results.append(ec)
        results.sort(key=lambda x: x.distance_km)
        return results[:limit]

    return list(qs[:limit])
