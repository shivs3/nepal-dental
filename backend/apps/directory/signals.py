from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from apps.blog.models import BlogPost, BlogPostRevision
from apps.clinics.models import Clinic
from apps.dentists.models import Dentist
from apps.reviews.models import Review

from .models import Location, Redirect, StaticPage, Treatment, VerificationHistory


@receiver(pre_save, sender=Clinic)
def remember_status(sender, instance, **kwargs):
    instance._old_status = (
        Clinic.objects.filter(pk=instance.pk).values_list('verification_status', flat=True).first() or ''
    )
    if instance.verification_status in ('verified', 'partially_verified') and instance._old_status != instance.verification_status:
        instance.last_verified_at = timezone.now()


@receiver(post_save, sender=Clinic)
def record_status(sender, instance, created, **kwargs):
    old, new = getattr(instance, '_old_status', ''), instance.verification_status
    if old == new:
        return
    VerificationHistory.objects.create(
        clinic=instance, old_status=old, new_status=new,
        method=getattr(instance, '_verification_method', 'system'),
        note=getattr(instance, '_verification_note', ''), changed_by=getattr(instance, '_changed_by', None),
    )
    # save(update_fields=[...]) would not have written the date set in pre_save.
    if new in ('verified', 'partially_verified'):
        Clinic.objects.filter(pk=instance.pk).update(last_verified_at=instance.last_verified_at)


@receiver(pre_save, sender=BlogPost)
def keep_revision(sender, instance, **kwargs):
    old = BlogPost.objects.filter(pk=instance.pk).first()
    if old and (old.title, old.excerpt, old.content) != (instance.title, instance.excerpt, instance.content):
        BlogPostRevision.objects.create(
            post=old, title=old.title, excerpt=old.excerpt, content=old.content,
            edited_by=getattr(instance, '_changed_by', None),
        )


@receiver([post_save, post_delete], sender=Review)
def refresh_rating(sender, instance, **kwargs):
    from apps.clinics.tasks import refresh_clinic_rating
    refresh_clinic_rating(instance.clinic_id)


# --- keep old addresses working when a slug changes

PATHS = {
    Clinic: '/clinics/', Treatment: '/treatments/', Location: '/dental-clinics/',
    BlogPost: '/blog/', StaticPage: '/', Dentist: '/dentists/',
}


def remember_slug(sender, instance, **kwargs):
    instance._old_slug = sender.objects.filter(pk=instance.pk).values_list('slug', flat=True).first()


def redirect_old_slug(sender, instance, **kwargs):
    old_slug = getattr(instance, '_old_slug', None)
    if not old_slug or old_slug == instance.slug:
        return
    old, new = PATHS[sender] + old_slug, PATHS[sender] + instance.slug
    Redirect.objects.filter(old_path=new).delete()  # A slug changed back must not loop.
    Redirect.objects.filter(new_path=old).update(new_path=new)
    Redirect.objects.update_or_create(old_path=old, defaults={'new_path': new, 'is_active': True})


for _model in PATHS:
    pre_save.connect(remember_slug, sender=_model, dispatch_uid=f'slug-pre-{_model.__name__}')
    post_save.connect(redirect_old_slug, sender=_model, dispatch_uid=f'slug-post-{_model.__name__}')
