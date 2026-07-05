from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DentistViewSet, DentistAvailabilityViewSet

app_name = 'dentists'

router = DefaultRouter()
router.register(r'', DentistViewSet, basename='dentist')
router.register(r'availability', DentistAvailabilityViewSet, basename='dentist-availability')

urlpatterns = [
    path('', include(router.urls)),
]
