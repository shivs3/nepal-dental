from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AdminUserManagementViewSet, AdminClinicManagementViewSet,
    AdminAnalyticsView, AdminReviewModerationViewSet, AdminSystemSettingsView,
)

router = DefaultRouter()
router.register(r'users', AdminUserManagementViewSet, basename='admin-users')
router.register(r'clinics', AdminClinicManagementViewSet, basename='admin-clinics')
router.register(r'analytics', AdminAnalyticsView, basename='admin-analytics')
router.register(r'reviews', AdminReviewModerationViewSet, basename='admin-reviews')
router.register(r'settings', AdminSystemSettingsView, basename='admin-settings')

urlpatterns = [path('', include(router.urls))]
