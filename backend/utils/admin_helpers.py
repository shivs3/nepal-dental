from django.conf import settings


def environment_callback(request):
    if settings.DEBUG:
        return ["Development", "warning"]
    return ["Production", "danger"]


def may_view(model):
    """Sidebar items only show to people who can open them. `model` is "app.model"."""
    app, name = model.split('.')

    def allowed(request):
        return any(request.user.has_perm(f'{app}.{verb}_{name}') for verb in ('view', 'change'))
    return allowed


def may_edit_seo_or_view(model):
    allowed = may_view(model)
    return lambda request: allowed(request) or request.user.has_perm('directory.edit_seo')


def dashboard_callback(request, context):
    """Numbers and lists for the admin front page. Each one shows only to people who may open it."""
    from django.db.models import Q
    from django.urls import reverse

    from apps.blog.models import BlogPost
    from apps.clinics.models import Clinic, ClinicGallery, ClinicService
    from apps.dentists.models import Dentist
    from apps.directory.models import AppointmentRequest, ClinicSubmission, DuplicateCandidate, Treatment, TreatmentPrice

    clinics = Clinic.objects.filter(deleted_at__isnull=True)
    incomplete = Q(phone='', email='', website='') | Q(address='', municipality='') | Q(latitude=None)
    totals = [
        ('Clinics', clinics, ''),
        ('Published clinics', clinics.public(), 'publication_status__exact=published'),
        ('Verified clinics', clinics.filter(verification_status='verified'), 'verification_status__exact=verified'),
        ('Unverified clinics', clinics.filter(verification_status='unverified'), 'verification_status__exact=unverified'),
        ('Treatments', Treatment.objects.all(), ''),
        ('Dentists', Dentist.objects.filter(deleted_at__isnull=True), ''),
        ('Articles', BlogPost.objects.all(), ''),
        ('Appointment requests', AppointmentRequest.objects.exclude(status='spam'), ''),
    ]
    waiting = [
        ('New appointment requests', AppointmentRequest.objects.filter(status='new'), 'status__exact=new'),
        ('Clinic submissions', ClinicSubmission.objects.filter(status='pending'), 'status__exact=pending'),
        ('Clinics waiting for review', clinics.filter(publication_status='pending_review'), 'publication_status__exact=pending_review'),
        ('Clinics that need an update', clinics.filter(verification_status='needs_update'), 'verification_status__exact=needs_update'),
        ('Possible duplicates', DuplicateCandidate.objects.filter(status='open'), 'status__exact=open'),
        ('Prices waiting for approval', TreatmentPrice.objects.filter(is_published=False), 'is_published__exact=0'),
        ('Services waiting for approval', ClinicService.objects.filter(is_approved=False), 'is_approved__exact=0'),
        ('Images waiting for approval', ClinicGallery.objects.filter(is_approved=False), 'is_approved__exact=0'),
        ('Dentists not published', Dentist.objects.filter(is_published=False, deleted_at__isnull=True), 'is_published__exact=0'),
    ]

    def cards(rows):
        result = []
        for title, queryset, query in rows:
            meta = queryset.model._meta
            if may_view(f'{meta.app_label}.{meta.model_name}')(request):
                url = reverse(f'admin:{meta.app_label}_{meta.model_name}_changelist')
                result.append({'title': title, 'count': queryset.count(), 'url': f'{url}?{query}' if query else url})
        return result

    context.update(totals=cards(totals), waiting=cards(waiting))
    if may_view('clinics.clinic')(request):
        context.update(
            incomplete=clinics.public().filter(incomplete).count(),
            recent_added=clinics.order_by('-created_at')[:6],
            recent_updated=clinics.order_by('-updated_at')[:6],
        )
    return context
