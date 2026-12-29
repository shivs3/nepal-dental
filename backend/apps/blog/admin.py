from django import forms
from django.contrib import admin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from apps.directory.admin import FAQInline
from utils.admin_mixins import SEO_FIELDSET, ListField, RowsField, SEOAccessMixin

from .models import BlogCategory, BlogComment, BlogPost, BlogPostRevision


class BlogCommentInline(TabularInline):
    model = BlogComment
    extra = 0
    fields = ('user', 'author_name', 'body', 'is_approved', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(BlogCategory)
class BlogCategoryAdmin(ModelAdmin):
    list_display = ('name', 'slug', 'order', 'display_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('order', 'name')

    @display(description=_('Active'), boolean=True)
    def display_active(self, obj):
        return obj.is_active


class RevisionInline(TabularInline):
    """Earlier versions, saved automatically each time the text changes."""
    model = BlogPostRevision
    extra = 0
    fields = readonly_fields = ('created_at', 'edited_by', 'title', 'excerpt', 'content')
    can_delete = False
    classes = ('collapse',)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class BlogPostForm(forms.ModelForm):
    tags = ListField()
    references = RowsField(('title', 'publisher', 'url'))

    class Meta:
        model = BlogPost
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'author' in self.fields:
            self.fields['author'].required = False  # Shown as "NepalDental Team".

    def clean(self):
        data = super().clean()
        if data.get('status') == 'scheduled' and not data.get('published_at'):
            self.add_error('published_at', 'Choose when it should appear.')
        return data


@admin.register(BlogPost)
class BlogPostAdmin(SEOAccessMixin, ModelAdmin):
    form = BlogPostForm
    autocomplete_fields = ('treatment', 'medically_reviewed_by')
    raw_id_fields = ('author',)
    list_select_related = ('author', 'category')
    list_display = (
        'title', 'author', 'category', 'display_status',
        'views_count', 'reading_time_minutes', 'published_at', 'created_at',
    )
    list_filter = ('status', 'category')
    search_fields = ('title', 'excerpt', 'content', 'author__email')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('id', 'reading_time_minutes', 'views_count', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    inlines = [FAQInline, BlogCommentInline, RevisionInline]

    fieldsets = (
        (_('Content'), {'fields': ('id', 'author', 'category', 'treatment', 'title', 'excerpt', 'content', 'featured_image', 'references')}),
        (_('Medical review'), {
            'fields': ('medically_reviewed_by', 'medically_reviewed_at'),
            'description': 'Fill in only after a dentist has actually read and approved this text.',
        }),
        (_('Publishing'), {'fields': ('status', 'published_at', 'reading_time_minutes', 'tags')}),
        SEO_FIELDSET,
        (_('Stats'), {'fields': ('views_count',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['publish_posts', 'archive_posts', 'revert_to_draft']

    @display(description=_('Status'), label={
        'draft': 'warning',
        'scheduled': 'info',
        'published': 'success',
        'archived': 'danger',
    })
    def display_status(self, obj):
        return obj.status

    def save_model(self, request, obj, form, change):
        obj._changed_by = request.user
        if not change and not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    def _set_status(self, request, queryset, status):
        # One at a time, so the publishing date is filled in.
        posts = list(queryset.exclude(status=status))
        for post in posts:
            if status == 'published' and post.published_at and post.published_at > timezone.now():
                post.published_at = None
            post.status = status
            post._changed_by = request.user
            post.save()
        self.message_user(request, f'{len(posts)} post(s) changed to {status}.')

    @admin.action(description='Publish selected posts', permissions=['change'])
    def publish_posts(self, request, queryset):
        self._set_status(request, queryset, 'published')

    @admin.action(description='Archive selected posts', permissions=['change'])
    def archive_posts(self, request, queryset):
        self._set_status(request, queryset, 'archived')

    @admin.action(description='Revert to draft', permissions=['change'])
    def revert_to_draft(self, request, queryset):
        self._set_status(request, queryset, 'draft')


@admin.register(BlogComment)
class BlogCommentAdmin(ModelAdmin):
    list_display = ('post', 'user', 'author_name', 'display_approved', 'parent', 'created_at')
    list_filter = ('is_approved',)
    search_fields = ('post__title', 'user__email', 'author_name', 'body')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    @display(description=_('Approved'), boolean=True)
    def display_approved(self, obj):
        return obj.is_approved

    actions = ['approve_comments', 'reject_comments']

    def approve_comments(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f'{queryset.count()} comment(s) approved.')
    approve_comments.short_description = 'Approve selected comments'
    approve_comments.allowed_permissions = ['change']

    def reject_comments(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f'{queryset.count()} comment(s) rejected.')
    reject_comments.short_description = 'Reject selected comments'
    reject_comments.allowed_permissions = ['change']
