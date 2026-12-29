from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

from utils.private_files import PrivateFileView

urlpatterns = [
    path('admin/', admin.site.urls),

    # API v1
    path('api/v1/auth/', include('apps.accounts.urls')),
    path('api/v1/users/', include('apps.users.urls')),
    path('api/v1/clinics/', include('apps.clinics.urls')),
    path('api/v1/dentists/', include('apps.dentists.urls')),
    path('api/v1/appointments/', include('apps.appointments.urls')),
    path('api/v1/payments/', include('apps.payments.urls')),
    path('api/v1/reviews/', include('apps.reviews.urls')),
    path('api/v1/ai/', include('apps.ai_assistant.urls')),
    path('api/v1/notifications/', include('apps.notifications.urls')),
    path('api/v1/directory/', include('apps.directory.urls')),
    path('api/v1/search/', include('apps.search.urls')),
    path('api/v1/emergency/', include('apps.emergency.urls')),
    path('api/v1/blog/', include('apps.blog.urls')),
    path('api/v1/chat/', include('apps.chat.urls')),
    path('api/v1/uploads/', include('apps.uploads.urls')),
    path('api/v1/dashboard/', include('apps.dashboard.urls')),
    path('api/v1/admin-panel/', include('apps.admin_panel.urls')),
    path('api/v1/files/<str:token>/', PrivateFileView.as_view(), name='private-file'),

    # API Docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Health Check
    path('health/', include('utils.health_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    try:
        import debug_toolbar
        urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
    except ImportError:
        pass
