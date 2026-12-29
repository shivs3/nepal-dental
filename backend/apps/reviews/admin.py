from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, StackedInline
from unfold.decorators import display
from .models import Review, ReviewReply, ReviewHelpful


class ReviewReplyInline(StackedInline):
    model = ReviewReply
    extra = 0
    fields = ('replied_by', 'body')


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = (
        'patient', 'clinic', 'dentist', 'display_rating',
        'title', 'display_approved', 'display_verified', 'helpful_count', 'created_at',
    )
    list_filter = ('rating', 'is_approved', 'is_verified_visit')
    search_fields = ('title', 'body', 'patient__email', 'clinic__name', 'dentist__full_name')
    readonly_fields = ('id', 'helpful_count', 'created_at', 'updated_at', 'deleted_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    inlines = [ReviewReplyInline]

    fieldsets = (
        (_('Identity'), {'fields': ('id', 'patient', 'clinic', 'dentist', 'appointment')}),
        (_('Content'), {'fields': ('rating', 'title', 'body', 'pros', 'cons')}),
        (_('Status'), {'fields': ('is_approved', 'is_verified_visit', 'helpful_count', 'deleted_at')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['approve_reviews', 'reject_reviews']

    @display(description=_('Rating'), label={
        '5': 'success',
        '4': 'success',
        '3': 'warning',
        '2': 'danger',
        '1': 'danger',
    })
    def display_rating(self, obj):
        return f'{"★" * obj.rating}{"☆" * (5 - obj.rating)} ({obj.rating})'

    @display(description=_('Approved'), boolean=True)
    def display_approved(self, obj):
        return obj.is_approved

    @display(description=_('Verified Visit'), boolean=True)
    def display_verified(self, obj):
        return obj.is_verified_visit

    def _set_approved(self, request, queryset, value):
        # One at a time, so the clinic's rating is worked out again (see directory/signals.py).
        reviews = list(queryset)
        for review in reviews:
            review.is_approved = value
            review.save()
        self.message_user(request, f'{len(reviews)} review(s) {"approved" if value else "rejected"}.')

    @admin.action(description='Approve selected reviews', permissions=['change'])
    def approve_reviews(self, request, queryset):
        self._set_approved(request, queryset, True)

    @admin.action(description='Reject selected reviews', permissions=['change'])
    def reject_reviews(self, request, queryset):
        self._set_approved(request, queryset, False)


@admin.register(ReviewReply)
class ReviewReplyAdmin(ModelAdmin):
    list_display = ('review', 'replied_by', 'created_at')
    search_fields = ('review__title', 'replied_by__email', 'body')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)


@admin.register(ReviewHelpful)
class ReviewHelpfulAdmin(ModelAdmin):
    list_display = ('review', 'user', 'display_helpful', 'created_at')
    list_filter = ('is_helpful',)
    search_fields = ('review__title', 'user__email')
    readonly_fields = ('id', 'created_at', 'updated_at')

    @display(description=_('Helpful'), boolean=True)
    def display_helpful(self, obj):
        return obj.is_helpful
