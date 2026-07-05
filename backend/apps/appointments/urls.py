from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AppointmentViewSet, WaitlistViewSet

router = DefaultRouter()
router.register(r'appointments', AppointmentViewSet, basename='appointment')
router.register(r'waitlist', WaitlistViewSet, basename='waitlist')

urlpatterns = [
    path('', include(router.urls)),
]
