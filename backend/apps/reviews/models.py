import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from utils.models import TimestampedModel


class Review(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='reviews',
        limit_choices_to={'role': 'patient'},
    )
    clinic = models.ForeignKey(
        'clinics.Clinic',
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    dentist = models.ForeignKey(
        'dentists.Dentist',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews',
    )
    appointment = models.ForeignKey(
        'appointments.Appointment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews',
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Rating from 1 to 5 stars.',
    )
    title = models.CharField(max_length=255)
    body = models.TextField()
    pros = models.JSONField(default=list, blank=True, help_text='List of pros strings.')
    cons = models.JSONField(default=list, blank=True, help_text='List of cons strings.')
    is_verified_visit = models.BooleanField(
        default=False,
        help_text='True if linked to a completed appointment.',
    )
    is_approved = models.BooleanField(default=False, help_text='Shown publicly and counted in ratings only once approved.')
    helpful_count = models.PositiveIntegerField(default=0)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'reviews_reviews'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['patient', 'clinic'],
                condition=models.Q(deleted_at__isnull=True),
                name='unique_patient_clinic_review',
            )
        ]
        indexes = [
            models.Index(fields=['clinic', 'is_approved', 'deleted_at']),
            models.Index(fields=['dentist', 'is_approved']),
            models.Index(fields=['rating']),
            models.Index(fields=['patient']),
        ]

    def __str__(self):
        return f'{self.patient} reviewed {self.clinic} — {self.rating}★'

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save(update_fields=['deleted_at'])

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def update_helpful_count(self):
        self.helpful_count = self.helpful_votes.filter(is_helpful=True).count()
        self.save(update_fields=['helpful_count'])


class ReviewReply(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.OneToOneField(
        Review,
        on_delete=models.CASCADE,
        related_name='reply',
    )
    replied_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='review_replies',
        help_text='Clinic owner who replied.',
    )
    body = models.TextField()

    class Meta:
        db_table = 'reviews_replies'
        ordering = ['-created_at']

    def __str__(self):
        return f'Reply to review {self.review_id} by {self.replied_by}'


class ReviewHelpful(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name='helpful_votes',
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='helpful_votes',
    )
    is_helpful = models.BooleanField(default=True)

    class Meta:
        db_table = 'reviews_helpful'
        unique_together = ('review', 'user')
        indexes = [
            models.Index(fields=['review', 'is_helpful']),
        ]

    def __str__(self):
        return f'{self.user} marked review {self.review_id} as {"helpful" if self.is_helpful else "not helpful"}'
