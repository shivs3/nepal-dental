import logging
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


@receiver(post_save, sender='accounts.User')
def create_user_profile(sender, instance, created, **kwargs):
    """Automatically create a UserProfile whenever a new User is saved."""
    if not created:
        return

    try:
        from apps.users.models import UserProfile
        profile, was_created = UserProfile.objects.get_or_create(user=instance)
        if was_created:
            logger.debug('UserProfile created for user=%s', instance.id)
    except Exception:
        logger.exception('Failed to create UserProfile for user=%s', instance.id)
