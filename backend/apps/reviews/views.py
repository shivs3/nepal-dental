from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from utils.permissions import IsPatient, IsClinicOwner, IsAdminUser
from .models import Review, ReviewReply, ReviewHelpful
from .serializers import (
    ReviewCreateSerializer,
    ReviewUpdateSerializer,
    ReviewListSerializer,
    ReviewDetailSerializer,
    ReviewReplySerializer,
    ReviewReplyCreateSerializer,
    ReviewModerateSerializer,
)


class ReviewViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = Review.objects.filter(deleted_at__isnull=True).select_related(
            'patient', 'clinic', 'dentist', 'appointment'
        ).prefetch_related('reply', 'helpful_votes')

        # Filters
        clinic_id = self.request.query_params.get('clinic_id')
        dentist_id = self.request.query_params.get('dentist_id')
        min_rating = self.request.query_params.get('min_rating')
        ordering = self.request.query_params.get('ordering', '-created_at')

        if clinic_id:
            qs = qs.filter(clinic_id=clinic_id)
        if dentist_id:
            qs = qs.filter(dentist_id=dentist_id)
        if min_rating:
            try:
                qs = qs.filter(rating__gte=int(min_rating))
            except (ValueError, TypeError):
                pass

        # Admin/staff sees unapproved reviews too
        user = self.request.user
        if not user.is_platform_admin:
            qs = qs.filter(is_approved=True)

        allowed_orderings = ['-created_at', 'created_at', '-rating', 'rating', '-helpful_count']
        if ordering in allowed_orderings:
            qs = qs.order_by(ordering)
        else:
            qs = qs.order_by('-created_at')

        return qs

    def get_serializer_class(self):
        if self.action == 'create':
            return ReviewCreateSerializer
        if self.action == 'retrieve':
            return ReviewDetailSerializer
        return ReviewListSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsPatient()]
        if self.action == 'moderate':
            return [IsAuthenticated(), IsAdminUser()]
        if self.action == 'reply':
            return [IsAuthenticated(), IsClinicOwner()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = ReviewCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        review = serializer.save()

        # Update clinic rating asynchronously
        try:
            from apps.reviews.tasks import update_clinic_rating
            update_clinic_rating.delay(str(review.clinic_id))
        except Exception:
            pass

        detail = ReviewDetailSerializer(review, context={'request': request})
        return Response(
            {'success': True, 'data': detail.data, 'message': 'Thank you. Your review will be shown once we have checked it.'},
            status=status.HTTP_201_CREATED,
        )

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = ReviewListSerializer(queryset, many=True, context={'request': request})
        return Response({
            'success': True,
            'data': serializer.data,
            'count': queryset.count(),
        })

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = ReviewDetailSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def partial_update(self, request, *args, **kwargs):
        # An author must be able to reach a review that is still waiting for approval.
        review = get_object_or_404(Review, pk=kwargs['pk'], patient=request.user, deleted_at__isnull=True)
        serializer = ReviewUpdateSerializer(review, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(is_approved=False)
        return Response({
            'success': True, 'data': ReviewDetailSerializer(review, context={'request': request}).data,
            'message': 'Review updated. It will be shown again once we have checked it.',
        })

    def destroy(self, request, *args, **kwargs):
        review = self.get_object()
        # Only patient who wrote it or admin can delete
        if review.patient != request.user and not request.user.is_platform_admin:
            return Response(
                {'success': False, 'message': 'You do not have permission to delete this review.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        review.soft_delete()
        return Response({'success': True, 'message': 'Review deleted.'})

    @action(detail=True, methods=['post'], url_path='reply')
    def reply(self, request, pk=None):
        review = self.get_object()

        # Verify this clinic_owner owns the clinic being reviewed
        if request.user.role == 'clinic_owner':
            if review.clinic.owner != request.user:
                return Response(
                    {'success': False, 'message': 'You can only reply to reviews for your own clinic.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        serializer = ReviewReplyCreateSerializer(
            data=request.data, context={'request': request, 'review': review}
        )
        serializer.is_valid(raise_exception=True)

        reply = ReviewReply.objects.create(
            review=review,
            replied_by=request.user,
            body=serializer.validated_data['body'],
        )
        return Response(
            {'success': True, 'data': ReviewReplySerializer(reply).data, 'message': 'Reply posted.'},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'], url_path='helpful')
    def mark_helpful(self, request, pk=None):
        review = self.get_object()
        is_helpful = request.data.get('is_helpful', True)

        vote, created = ReviewHelpful.objects.get_or_create(
            review=review,
            user=request.user,
            defaults={'is_helpful': is_helpful},
        )
        if not created:
            if vote.is_helpful == is_helpful:
                # Toggle off — remove the vote
                vote.delete()
                action_msg = 'Vote removed.'
            else:
                vote.is_helpful = is_helpful
                vote.save(update_fields=['is_helpful'])
                action_msg = 'Vote updated.'
        else:
            action_msg = 'Vote recorded.'

        review.update_helpful_count()
        return Response({
            'success': True,
            'message': action_msg,
            'helpful_count': review.helpful_count,
        })

    @action(detail=True, methods=['post'], url_path='moderate', permission_classes=[IsAuthenticated, IsAdminUser])
    def moderate(self, request, pk=None):
        review = self.get_object()
        serializer = ReviewModerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        review.is_approved = serializer.validated_data['is_approved']
        review.save(update_fields=['is_approved'])

        action_label = 'approved' if review.is_approved else 'rejected'
        return Response({'success': True, 'message': f'Review {action_label}.'})


class ReviewStatsView(APIView):
    """GET /api/reviews/stats/?clinic_id=<uuid>"""
    permission_classes = [AllowAny]

    def get(self, request):
        clinic_id = request.query_params.get('clinic_id')
        if not clinic_id:
            return Response(
                {'success': False, 'message': 'clinic_id query parameter is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reviews = Review.objects.filter(
            clinic_id=clinic_id,
            is_approved=True,
            deleted_at__isnull=True,
        )
        total = reviews.count()
        if total == 0:
            return Response({
                'success': True,
                'data': {
                    'clinic_id': clinic_id,
                    'total_reviews': 0,
                    'average_rating': 0,
                    'distribution': {str(i): 0 for i in range(1, 6)},
                },
            })

        agg = reviews.aggregate(avg_rating=Avg('rating'))
        distribution = {}
        for i in range(1, 6):
            distribution[str(i)] = reviews.filter(rating=i).count()

        return Response({
            'success': True,
            'data': {
                'clinic_id': clinic_id,
                'total_reviews': total,
                'average_rating': round(agg['avg_rating'] or 0, 2),
                'distribution': distribution,
            },
        })
