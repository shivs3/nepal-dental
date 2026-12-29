import uuid
from django.db import models


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimestampedModel):
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['deleted_at', 'is_active'])

    def restore(self):
        self.deleted_at = None
        self.is_active = True
        self.save(update_fields=['deleted_at', 'is_active'])

    @property
    def is_deleted(self):
        return self.deleted_at is not None


class SEOExtraFields(models.Model):
    """Optional overrides. Blank means the page generates its own."""
    focus_keyword = models.CharField(max_length=120, blank=True, help_text='The phrase this page is written for. Not shown publicly.')
    canonical_url = models.CharField(
        max_length=300, blank=True, help_text='Only if another page is the main version, e.g. /treatments/braces',
    )
    og_title = models.CharField('social title', max_length=200, blank=True)
    og_description = models.CharField('social description', max_length=300, blank=True)
    social_image = models.ImageField(upload_to='seo/', null=True, blank=True)

    class Meta:
        abstract = True
