import logging
from config.celery import app

logger = logging.getLogger(__name__)


@app.task(bind=True, max_retries=3)
def index_knowledge_base(self, article_id):
    try:
        from .models import DentalKnowledgeBase
        from .services import DentalAIService
        article = DentalKnowledgeBase.objects.get(id=article_id)
        ai_service = DentalAIService()
        ai_service.index_document(article)
        logger.info('Indexed knowledge base article %s', article_id)
    except Exception as exc:
        logger.exception('Failed to index article %s', article_id)
        raise self.retry(exc=exc, countdown=60)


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
