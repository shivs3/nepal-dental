from django.urls import path
from .views import EmergencyRequestView, EmergencyClinicListView, EmergencyStatusView

urlpatterns = [
    path('request/', EmergencyRequestView.as_view(), name='emergency-request'),
    path('clinics/', EmergencyClinicListView.as_view(), name='emergency-clinics'),
    path('<uuid:pk>/', EmergencyStatusView.as_view(), name='emergency-status'),
]
