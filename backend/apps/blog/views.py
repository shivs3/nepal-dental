from django.db.models import Q, F
from django.utils import timezone
from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from utils.permissions import IsAdminUser as IsAdminRole
from .models import BlogCategory, BlogPost, BlogComment
from .serializers import (
    BlogCategorySerializer, BlogPostListSerializer,
    BlogPostDetailSerializer, BlogCommentSerializer,
)


class IsStaffOrAdmin(IsAuthenticated):
    def has_permission(self, request, view):
        return (
            super().has_permission(request, view) and
            (request.user.is_staff or getattr(request.user, 'role', '') == 'admin')
        )


class BlogCategoryViewSet(viewsets.ModelViewSet):
    queryset = BlogCategory.objects.all()
    serializer_class = BlogCategorySerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsStaffOrAdmin()]

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(qs, many=True)
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'success': True, 'data': serializer.data})


class BlogPostViewSet(viewsets.ModelViewSet):
    def get_serializer_class(self):
        if self.action in ['retrieve', 'by_slug']:
            return BlogPostDetailSerializer
        return BlogPostListSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'by_slug', 'increment_views']:
            return [AllowAny()]
        return [IsStaffOrAdmin()]

    def get_queryset(self):
        qs = BlogPost.objects.select_related('author', 'category')
        user = self.request.user

        # Non-staff only see published posts
        if not (user.is_authenticated and (user.is_staff or getattr(user, 'role', '') == 'admin')):
            qs = qs.filter(status='published')

        # Filters
        category = self.request.query_params.get('category')
        tag = self.request.query_params.get('tag')
        status_filter = self.request.query_params.get('status')
        search = self.request.query_params.get('search', '').strip()

        if category:
            qs = qs.filter(category__slug=category)
        if tag:
            qs = qs.filter(tags__contains=[tag])
        if status_filter and (user.is_authenticated and user.is_staff):
            qs = qs.filter(status=status_filter)
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(excerpt__icontains=search) |
                Q(content__icontains=search)
            )

        return qs.order_by('-published_at', '-created_at')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = BlogPostDetailSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data.get('status') == 'published' and not data.get('published_at'):
            data['published_at'] = timezone.now()
        post = serializer.save(author=request.user)
        return Response(
            {'success': True, 'data': BlogPostDetailSerializer(post, context={'request': request}).data},
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = BlogPostDetailSerializer(
            instance, data=request.data, partial=partial, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data.get('status') == 'published' and not instance.published_at:
            data['published_at'] = timezone.now()
        post = serializer.save()
        return Response({'success': True, 'data': BlogPostDetailSerializer(post, context={'request': request}).data})

    @action(detail=True, methods=['post'], url_path='increment-views', permission_classes=[AllowAny])
    def increment_views(self, request, pk=None):
        BlogPost.objects.filter(pk=pk).update(views_count=F('views_count') + 1)
        return Response({'success': True, 'message': 'View count incremented.'})

    @action(detail=False, methods=['get'], url_path='by-slug/(?P<slug>[^/.]+)', permission_classes=[AllowAny])
    def by_slug(self, request, slug=None):
        post = get_object_or_404(BlogPost, slug=slug, status='published')
        serializer = BlogPostDetailSerializer(post, context={'request': request})
        return Response({'success': True, 'data': serializer.data})


class BlogCommentViewSet(viewsets.ModelViewSet):
    serializer_class = BlogCommentSerializer

    def get_permissions(self):
        if self.action == 'list':
            return [AllowAny()]
        if self.action == 'create':
            return [AllowAny()]
        return [IsStaffOrAdmin()]

    def get_queryset(self):
        post_id = self.request.query_params.get('post')
        qs = BlogComment.objects.select_related('user', 'post').filter(parent=None)
        if post_id:
            qs = qs.filter(post_id=post_id)
        # Non-admins only see approved comments
        user = self.request.user
        if not (user.is_authenticated and (user.is_staff or getattr(user, 'role', '') == 'admin')):
            qs = qs.filter(is_approved=True)
        return qs.order_by('created_at')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        return Response(
            {'success': True, 'data': self.get_serializer(comment).data,
             'message': 'Comment submitted for review.'},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'], url_path='approve')
    def moderate(self, request, pk=None):
        comment = get_object_or_404(BlogComment, pk=pk)
        action_type = request.data.get('action', 'approve')
        if action_type == 'approve':
            comment.is_approved = True
            comment.save(update_fields=['is_approved'])
            return Response({'success': True, 'message': 'Comment approved.'})
        elif action_type == 'reject':
            comment.delete()
            return Response({'success': True, 'message': 'Comment deleted.'})
        return Response({'success': False, 'error': 'Invalid action. Use approve or reject.'}, status=400)


class SEOPageView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]

    DENTAL_PAGES = {
        'dental-implants': {
            'title': 'Dental Implants in Nepal | NepalDental',
            'description': 'Get affordable dental implants in Nepal. Find top-rated clinics and dentists offering permanent tooth replacement solutions.',
            'keywords': 'dental implants Nepal, tooth implant Kathmandu, affordable implants Nepal',
            'schema': {
                '@context': 'https://schema.org',
                '@type': 'MedicalProcedure',
                'name': 'Dental Implants',
                'description': 'Permanent artificial tooth roots placed into your jawbone.',
                'bodyLocation': 'Mouth',
                'procedureType': 'Surgical',
            }
        },
        'teeth-whitening': {
            'title': 'Teeth Whitening in Nepal | NepalDental',
            'description': 'Professional teeth whitening services in Nepal. Get a brighter smile at the best dental clinics.',
            'keywords': 'teeth whitening Nepal, dental bleaching Kathmandu, smile makeover Nepal',
            'schema': {
                '@context': 'https://schema.org',
                '@type': 'MedicalProcedure',
                'name': 'Teeth Whitening',
                'description': 'Professional dental whitening treatment for a brighter smile.',
                'bodyLocation': 'Teeth',
                'procedureType': 'Non-Surgical',
            }
        },
        'root-canal': {
            'title': 'Root Canal Treatment in Nepal | NepalDental',
            'description': 'Find experienced endodontists for root canal treatment in Nepal. Painless procedures at affordable prices.',
            'keywords': 'root canal Nepal, endodontics Kathmandu, root canal treatment cost Nepal',
            'schema': {
                '@context': 'https://schema.org',
                '@type': 'MedicalProcedure',
                'name': 'Root Canal Treatment',
                'description': 'Endodontic treatment to remove infected pulp and save the tooth.',
                'bodyLocation': 'Teeth',
                'procedureType': 'Surgical',
            }
        },
        'orthodontics': {
            'title': 'Braces & Orthodontics in Nepal | NepalDental',
            'description': 'Find orthodontists in Nepal for braces, Invisalign, and teeth straightening. Compare prices and clinics.',
            'keywords': 'braces Nepal, orthodontics Kathmandu, Invisalign Nepal, teeth straightening',
            'schema': {
                '@context': 'https://schema.org',
                '@type': 'MedicalSpecialty',
                'name': 'Orthodontics',
                'description': 'Dental specialty focused on correcting teeth and jaw alignment.',
            }
        },
    }

    def get(self, request, page_slug=None):
        page_data = self.DENTAL_PAGES.get(page_slug)
        if not page_data:
            return Response({'success': False, 'error': 'SEO page not found.'}, status=404)

        return Response({
            'success': True,
            'data': {
                'slug': page_slug,
                'title': page_data['title'],
                'description': page_data['description'],
                'keywords': page_data['keywords'],
                'schema_markup': page_data['schema'],
                'canonical_url': request.build_absolute_uri(f'/dental/{page_slug}/'),
            }
        })
