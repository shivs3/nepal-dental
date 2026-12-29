"""
Health records, invoices and verification papers.

They sit in MEDIA_ROOT like every other upload, but nginx refuses to serve their
folders. Their .url is a signed link that stops working after an hour, and it is
only ever handed out by views that have already checked who is asking.
"""
import mimetypes
import posixpath

from django.conf import settings
from django.core import signing
from django.core.files.storage import FileSystemStorage, default_storage
from django.http import FileResponse, Http404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache

LINK_SECONDS = 3600
# Keep in step with the `location` block in nginx/conf.d/nepaldental.conf.
PRIVATE_FOLDERS = (
    'clinics/verification/', 'chat/files/', 'uploads/', 'invoices/', 'medical_history/', 'patient_documents/',
)
signer = signing.TimestampSigner(salt='private-files')


class SignedFileStorage(FileSystemStorage):
    def url(self, name):
        return reverse('private-file', args=[signing.b64_encode(signer.sign(name).encode()).decode()])


def private_storage():
    if settings.USE_S3:
        from storages.backends.s3boto3 import S3Boto3Storage
        return S3Boto3Storage(
            default_acl='private', querystring_auth=True, querystring_expire=LINK_SECONDS, custom_domain=None)
    return SignedFileStorage()


@method_decorator(never_cache, name='dispatch')
class PrivateFileView(View):
    def get(self, request, token):
        try:
            name = signer.unsign(signing.b64_decode(token.encode()).decode(), max_age=LINK_SECONDS)
        except (signing.BadSignature, ValueError):
            raise Http404
        if posixpath.normpath(name) != name or not name.startswith(PRIVATE_FOLDERS) or not default_storage.exists(name):
            raise Http404
        content_type = mimetypes.guess_type(name)[0] or 'application/octet-stream'
        inline = content_type in ('image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf')
        response = FileResponse(
            default_storage.open(name), as_attachment=not inline, filename=posixpath.basename(name),
            content_type=content_type,
        )
        response['X-Content-Type-Options'] = 'nosniff'
        response['Referrer-Policy'] = 'no-referrer'
        return response
