"""Staff roles, as Django groups. Super Admin is Django's own superuser flag."""
from django.contrib.auth.models import Group, Permission

ALL = ('view', 'add', 'change', 'delete')
EDIT = ('view', 'add', 'change')

CLINIC_DATA = {
    'clinics.clinic': EDIT, 'clinics.clinicservice': ALL, 'clinics.clinicgallery': ALL, 'clinics.clinicamenity': ALL,
    'clinics.clinicverificationdocument': EDIT, 'dentists.dentist': EDIT, 'dentists.dentistavailability': ALL,
    'dentists.dentistleave': ALL, 'directory.treatmentprice': ALL, 'directory.datasource': EDIT,
    'directory.verificationhistory': ('view',), 'directory.duplicatecandidate': EDIT,
    'directory.clinicsubmission': ('view', 'change'), 'directory.appointmentrequest': ('view', 'change', 'delete'),
    'directory.faq': ALL, 'directory.location': EDIT, 'directory.treatment': ('view',),
}
CONTENT = {
    'blog.blogpost': ALL, 'blog.blogcategory': ALL, 'blog.blogcomment': ALL, 'blog.blogpostrevision': ('view',),
    'directory.treatment': EDIT, 'directory.location': EDIT, 'directory.faq': ALL, 'directory.staticpage': EDIT,
    'directory.homepagesection': ('view', 'change'), 'directory.banner': ALL, 'directory.testimonial': ALL,
    # Needed to choose the medical reviewer, or the clinic a question is about.
    'dentists.dentist': ('view',), 'clinics.clinic': ('view',),
}

ROLES = {
    'Admin': {
        **CONTENT, **CLINIC_DATA, 'directory.treatment': EDIT, 'directory.siteconfiguration': ('view', 'change'), 'directory.redirect': ALL,
        'reviews.review': EDIT, 'reviews.reviewreply': ALL, 'appointments.appointment': ('view', 'change'),
        'appointments.appointmentslot': ALL, 'appointments.waitlistentry': ALL,
        'emergency.emergencyrequest': ('view', 'change'), 'emergency.emergencyclinic': ALL,
        'notifications.notification': ('view',), 'payments.payment': ('view',), 'payments.invoice': ('view',),
        'payments.paymentrefund': ('view',), 'accounts.user': ('view', 'change'), 'accounts.auditlog': ('view',),
        'extra': ('clinics.verify_clinic', 'clinics.publish_clinic', 'directory.edit_seo'),
    },
    'Content Editor': CONTENT,
    'Clinic Manager': {**CLINIC_DATA, 'extra': ('clinics.verify_clinic', 'clinics.publish_clinic')},
    'Data Researcher': {
        'clinics.clinic': EDIT, 'clinics.clinicservice': EDIT, 'clinics.clinicgallery': EDIT,
        'clinics.clinicamenity': EDIT, 'dentists.dentist': EDIT, 'directory.treatmentprice': EDIT,
        'directory.datasource': EDIT, 'directory.verificationhistory': ('view',),
        'directory.duplicatecandidate': ('view',), 'directory.location': ('view',), 'directory.treatment': ('view',),
    },
    'SEO Manager': {
        'directory.redirect': ALL, 'directory.siteconfiguration': ('view', 'change'), 'blog.blogpost': ('view',),
        'clinics.clinic': ('view',), 'directory.location': ('view',), 'directory.treatment': ('view',),
        'directory.staticpage': ('view',), 'extra': ('directory.edit_seo',),
    },
}


def setup_roles():
    """Create the groups and reset them to the permissions above. Returns {role: number of permissions}."""
    known = {f'{p.content_type.app_label}.{p.codename}': p for p in Permission.objects.select_related('content_type')}
    result = {}
    for name, rules in ROLES.items():
        wanted = list(rules.get('extra', ()))
        for model, verbs in rules.items():
            if model != 'extra':
                app, model_name = model.split('.')
                wanted += [f'{app}.{verb}_{model_name}' for verb in verbs]
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.set([known[w] for w in wanted])  # A KeyError here means the list above is out of date.
        result[name] = len(wanted)
    return result
