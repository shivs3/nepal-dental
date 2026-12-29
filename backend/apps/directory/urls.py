from django.urls import path

from . import views

app_name = 'directory'

urlpatterns = [
    path('site/', views.SiteView.as_view()),
    path('sitemap/', views.SitemapView.as_view()),
    path('redirects/', views.RedirectListView.as_view()),
    path('pages/<slug:slug>/', views.StaticPageView.as_view()),
    path('treatments/', views.TreatmentListView.as_view()),
    path('treatments/<slug:slug>/', views.TreatmentDetailView.as_view()),
    path('costs/', views.CostGuideView.as_view()),
    path('locations/', views.LocationListView.as_view()),
    path('locations/<slug:slug>/', views.LocationDetailView.as_view()),
    path('autocomplete/', views.AutocompleteView.as_view()),
    path('appointment-requests/', views.AppointmentRequestCreateView.as_view()),
    path('submissions/', views.ClinicSubmissionCreateView.as_view()),
    path('owner/requests/', views.OwnerRequestListView.as_view()),
    path('owner/requests/<uuid:pk>/', views.OwnerRequestDetailView.as_view()),
]
