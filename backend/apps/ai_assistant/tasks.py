import logging
from config.celery import app

logger = logging.getLogger(__name__)


@app.task
def cleanup_old_conversations():
    from django.utils import timezone
    from datetime import timedelta
    from .models import AIConversation
    cutoff = timezone.now() - timedelta(days=30)
    deleted, _ = AIConversation.objects.filter(
        created_at__lt=cutoff, user__isnull=True
    ).delete()
    logger.info('Cleaned up %d anonymous AI conversations', deleted)
