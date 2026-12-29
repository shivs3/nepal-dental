from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ClinicViewSet, ClinicServiceViewSet

app_name = 'clinics'

router = DefaultRouter()
# The empty prefix matches anything, so it goes last.
router.register(r'clinic-services', ClinicServiceViewSet, basename='clinic-service')
router.register(r'', ClinicViewSet, basename='clinic')

urlpatterns = [
    path('', include(router.urls)),
]
