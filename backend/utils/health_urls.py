from django.urls import path
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
import redis
from django.conf import settings


def health_check(request):
    checks = {}

    try:
        connection.ensure_connection()
        checks['database'] = 'ok'
    except Exception as e:
        checks['database'] = f'error: {e}'

    try:
        cache.set('health_check', 'ok', 10)
        val = cache.get('health_check')
        checks['cache'] = 'ok' if val == 'ok' else 'error'
    except Exception as e:
        checks['cache'] = f'error: {e}'

    all_ok = all(v == 'ok' for v in checks.values())
    status_code = 200 if all_ok else 503

    return JsonResponse(
        {'status': 'healthy' if all_ok else 'unhealthy', 'checks': checks},
        status=status_code
    )


def readiness_check(request):
    return JsonResponse({'status': 'ready'})


urlpatterns = [
    path('', health_check, name='health-check'),
    path('ready/', readiness_check, name='readiness-check'),
]
