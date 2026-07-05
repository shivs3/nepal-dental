from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ClinicViewSet, ClinicServiceViewSet

app_name = 'clinics'

router = DefaultRouter()
router.register(r'', ClinicViewSet, basename='clinic')
router.register(r'clinic-services', ClinicServiceViewSet, basename='clinic-service')

urlpatterns = [
    path('', include(router.urls)),
]
