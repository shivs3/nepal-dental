from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserProfileViewSet,
    MedicalHistoryViewSet,
    PatientDocumentViewSet,
    SavedClinicsView,
)

app_name = 'users'

router = DefaultRouter()
router.register(r'medical-history', MedicalHistoryViewSet, basename='medical-history')
router.register(r'documents', PatientDocumentViewSet, basename='patient-document')

urlpatterns = [
    # Profile — single resource, no pk in URL
    path('profile/', UserProfileViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update'}), name='profile'),
    # Saved clinics
    path('saved-clinics/', SavedClinicsView.as_view(), name='saved-clinics'),
    # Medical history & documents via router
    path('', include(router.urls)),
]
