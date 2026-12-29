import uuid
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from utils.models import SEOExtraFields, TimestampedModel
from apps.accounts.models import User


class BlogCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='blog/categories/', null=True, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'blog_categories'
        ordering = ['order', 'name']
        verbose_name_plural = 'blog categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class BlogPostQuerySet(models.QuerySet):
    def public(self):
        """Published posts, plus scheduled posts whose time has come."""
        now = timezone.now()
        return self.filter(
            models.Q(status='published') | models.Q(status='scheduled', published_at__lte=now)
        )


class BlogPost(SEOExtraFields, TimestampedModel):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('scheduled', 'Scheduled'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='blog_posts')
    category = models.ForeignKey(
        BlogCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='posts',
    )
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=320, unique=True, blank=True)
    excerpt = models.CharField(max_length=500, blank=True)
    content = models.TextField()
    featured_image = models.ImageField(upload_to='blog/posts/', null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    published_at = models.DateTimeField(null=True, blank=True)
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.CharField(max_length=300, blank=True)
    keywords = models.CharField(max_length=500, blank=True)
    schema_markup = models.JSONField(default=dict, blank=True)
    views_count = models.PositiveIntegerField(default=0)
    reading_time_minutes = models.PositiveSmallIntegerField(default=1)
    tags = models.JSONField(default=list, blank=True)
    references = models.JSONField(
        default=list, blank=True, help_text='List of {"title": ..., "publisher": ..., "url": ...}.',
    )
    treatment = models.ForeignKey(
        'directory.Treatment', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='articles',
    )
    medically_reviewed_by = models.ForeignKey(
        'dentists.Dentist', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviewed_articles',
    )
    medically_reviewed_at = models.DateField(null=True, blank=True)
    noindex = models.BooleanField(default=False)

    objects = BlogPostQuerySet.as_manager()

    class Meta:
        db_table = 'blog_posts'
        ordering = ['-published_at', '-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['status', 'published_at']),
            models.Index(fields=['category', 'status']),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while BlogPost.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug

        # Estimate reading time (~200 words per minute)
        word_count = len(self.content.split())
        self.reading_time_minutes = max(1, round(word_count / 200))

        if self.status == 'published' and not self.published_at:
            self.published_at = timezone.now()

        super().save(*args, **kwargs)

    @property
    def author_name(self):
        if self.author:
            return self.author.full_name
        return 'NepalDental Team'


class BlogPostRevision(models.Model):
    """The previous text of an article, saved each time it is edited."""
    post = models.ForeignKey(BlogPost, on_delete=models.CASCADE, related_name='revisions')
    title = models.CharField(max_length=300)
    excerpt = models.CharField(max_length=500, blank=True)
    content = models.TextField()
    edited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'blog_post_revisions'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.created_at:%Y-%m-%d %H:%M})'


class BlogComment(TimestampedModel):
    post = models.ForeignKey(BlogPost, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='blog_comments',
    )
    author_name = models.CharField(max_length=100, blank=True)
    author_email = models.EmailField(blank=True)
    body = models.TextField()
    is_approved = models.BooleanField(default=False)
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True,
        related_name='replies',
    )

    class Meta:
        db_table = 'blog_comments'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['post', 'is_approved']),
        ]

    def __str__(self):
        name = self.user.full_name if self.user else self.author_name
        return f'Comment by {name} on "{self.post.title}"'
