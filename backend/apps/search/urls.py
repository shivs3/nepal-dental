from django.urls import path
from .views import GlobalSearchView, NearbySearchView, AutocompleteView, FilterOptionsView

urlpatterns = [
    path('', GlobalSearchView.as_view(), name='global-search'),
    path('nearby/', NearbySearchView.as_view(), name='nearby-search'),
    path('autocomplete/', AutocompleteView.as_view(), name='autocomplete'),
    path('filters/', FilterOptionsView.as_view(), name='filter-options'),
]
