from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DentistViewSet, DentistAvailabilityViewSet

app_name = 'dentists'

router = DefaultRouter()
# The empty prefix matches anything, so it goes last.
router.register(r'availability', DentistAvailabilityViewSet, basename='dentist-availability')
router.register(r'', DentistViewSet, basename='dentist')

urlpatterns = [
    path('', include(router.urls)),
]
