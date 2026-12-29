import hmac

from django.conf import settings
from rest_framework.permissions import SAFE_METHODS
from rest_framework.throttling import AnonRateThrottle


def is_internal(request):
    key = settings.INTERNAL_API_KEY
    return bool(key) and hmac.compare_digest(request.headers.get('X-Internal-Key', '').encode(), key.encode())


class VisitorRateThrottle(AnonRateThrottle):
    """Browsing gets a generous limit; anything that writes keeps the strict 'anon' one."""

    def allow_request(self, request, view):
        if request.method in SAFE_METHODS:
            if is_internal(request):
                return True
            self.scope = 'public_read'
            self.rate = self.get_rate()
            self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)


class SubmissionThrottle(AnonRateThrottle):
    """Public forms: appointment requests and clinic submissions."""
    scope = 'submission'

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}
