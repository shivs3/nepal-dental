from rest_framework import serializers
from .models import BlogCategory, BlogPost, BlogComment


class BlogCategorySerializer(serializers.ModelSerializer):
    post_count = serializers.SerializerMethodField()

    class Meta:
        model = BlogCategory
        fields = ['id', 'name', 'slug', 'description', 'image', 'order', 'is_active', 'post_count']
        read_only_fields = ['id']

    def get_post_count(self, obj):
        n_posts = getattr(obj, 'n_posts', None)
        return obj.posts.public().count() if n_posts is None else n_posts


class BlogPostListSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)
    featured_image_url = serializers.SerializerMethodField()

    class Meta:
        model = BlogPost
        fields = [
            'id', 'title', 'slug', 'excerpt', 'featured_image_url',
            'category', 'category_name', 'category_slug',
            'author_name', 'status', 'published_at',
            'reading_time_minutes', 'views_count', 'tags',
        ]

    def get_featured_image_url(self, obj):
        request = self.context.get('request')
        if obj.featured_image and request:
            return request.build_absolute_uri(obj.featured_image.url)
        return None


class BlogPostDetailSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)
    featured_image_url = serializers.SerializerMethodField()
    approved_comment_count = serializers.SerializerMethodField()
    medical_review = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    seo = serializers.SerializerMethodField()
    treatment_slug = serializers.CharField(source='treatment.slug', read_only=True, default=None)
    treatment_name = serializers.CharField(source='treatment.name', read_only=True, default=None)

    class Meta:
        model = BlogPost
        fields = [
            'id', 'title', 'slug', 'excerpt', 'content', 'featured_image_url',
            'category', 'category_name', 'category_slug',
            'author', 'author_name', 'status', 'published_at',
            'meta_title', 'meta_description', 'keywords', 'schema_markup',
            'reading_time_minutes', 'views_count', 'tags',
            'approved_comment_count', 'created_at', 'updated_at',
            'references', 'noindex', 'seo', 'medical_review', 'faqs', 'treatment_slug', 'treatment_name',
        ]
        read_only_fields = ['id', 'views_count', 'reading_time_minutes', 'created_at', 'updated_at']

    def get_featured_image_url(self, obj):
        request = self.context.get('request')
        if obj.featured_image and request:
            return request.build_absolute_uri(obj.featured_image.url)
        return None

    def get_medical_review(self, obj):
        from apps.directory.serializers import reviewer
        return reviewer(obj)

    def get_seo(self, obj):
        from apps.directory.serializers import seo
        return seo(obj, self.context)

    def get_faqs(self, obj):
        return list(obj.faqs.filter(is_published=True).values('id', 'question', 'answer'))

    def get_approved_comment_count(self, obj):
        return obj.comments.filter(is_approved=True).count()


class BlogCommentSerializer(serializers.ModelSerializer):
    author_display = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()

    class Meta:
        model = BlogComment
        fields = [
            'id', 'post', 'user', 'author_name', 'author_email',
            'body', 'is_approved', 'parent', 'author_display',
            'replies', 'created_at',
        ]
        read_only_fields = ['id', 'user', 'is_approved', 'created_at']
        extra_kwargs = {'author_email': {'write_only': True}}

    def get_author_display(self, obj):
        if obj.user:
            return obj.user.full_name
        return obj.author_name or 'Anonymous'

    def get_replies(self, obj):
        if obj.parent is not None:
            return []
        approved_replies = obj.replies.filter(is_approved=True)
        return BlogCommentSerializer(approved_replies, many=True, context=self.context).data

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['user'] = request.user
            validated_data['author_name'] = request.user.full_name
            validated_data['author_email'] = request.user.email
        return super().create(validated_data)
