from django.urls import path
from .views import PatientDashboardView, ClinicDashboardView, AdminDashboardView

urlpatterns = [
    path('patient/', PatientDashboardView.as_view(), name='patient-dashboard'),
    path('clinic/', ClinicDashboardView.as_view(), name='clinic-dashboard'),
    path('admin/', AdminDashboardView.as_view(), name='admin-dashboard'),
]
