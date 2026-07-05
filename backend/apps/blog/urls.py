from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BlogCategoryViewSet, BlogPostViewSet, BlogCommentViewSet, SEOPageView

router = DefaultRouter()
router.register(r'categories', BlogCategoryViewSet, basename='blog-category')
router.register(r'posts', BlogPostViewSet, basename='blog-post')
router.register(r'comments', BlogCommentViewSet, basename='blog-comment')

urlpatterns = [
    path('seo/<slug:page_slug>/', SEOPageView.as_view(), name='seo-page'),
    path('', include(router.urls)),
]
