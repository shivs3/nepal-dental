from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import AIConversation, DentalKnowledgeBase, SymptomAssessment


class SymptomAssessmentInline(TabularInline):
    model = SymptomAssessment
    extra = 0
    fields = ('urgency_level', 'assessment_text', 'recommended_action', 'specialist_type', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(AIConversation)
class AIConversationAdmin(ModelAdmin):
    list_display = (
        'user', 'title', 'display_urgency', 'display_active',
        'session_id', 'created_at', 'updated_at',
    )
    list_filter = ('urgency_level', 'is_active')
    search_fields = ('user__email', 'title', 'symptom_summary', 'session_id')
    readonly_fields = ('id', 'session_id', 'created_at', 'updated_at')
    ordering = ('-updated_at',)
    date_hierarchy = 'created_at'
    inlines = [SymptomAssessmentInline]

    fieldsets = (
        (_('Identity'), {'fields': ('id', 'user', 'session_id', 'title', 'is_active')}),
        (_('Assessment'), {'fields': ('urgency_level', 'symptom_summary', 'recommended_specializations', 'recommended_clinics')}),
        (_('Messages'), {'fields': ('messages', 'context')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    @display(description=_('Urgency'), label={
        'low': 'success',
        'medium': 'warning',
        'high': 'danger',
        'emergency': 'danger',
    })
    def display_urgency(self, obj):
        return obj.urgency_level

    @display(description=_('Active'), boolean=True)
    def display_active(self, obj):
        return obj.is_active

    actions = ['deactivate_conversations']

    def deactivate_conversations(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'{queryset.count()} conversation(s) deactivated.')
    deactivate_conversations.short_description = 'Deactivate selected conversations'


@admin.register(DentalKnowledgeBase)
class DentalKnowledgeBaseAdmin(ModelAdmin):
    list_display = ('title', 'display_category', 'tags', 'created_at')
    list_filter = ('category',)
    search_fields = ('title', 'content', 'tags')
    readonly_fields = ('id', 'embedding_id', 'created_at', 'updated_at')
    ordering = ('category', 'title')

    fieldsets = (
        (_('Content'), {'fields': ('id', 'category', 'title', 'content', 'tags')}),
        (_('Vector Store'), {'fields': ('embedding_id',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
    )

    @display(description=_('Category'), label={
        'symptom': 'danger',
        'treatment': 'success',
        'procedure': 'info',
        'medication': 'warning',
        'prevention': 'success',
    })
    def display_category(self, obj):
        return obj.category


@admin.register(SymptomAssessment)
class SymptomAssessmentAdmin(ModelAdmin):
    list_display = ('conversation', 'display_urgency', 'specialist_type', 'created_at')
    list_filter = ('urgency_level',)
    search_fields = ('conversation__user__email', 'assessment_text', 'specialist_type')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    @display(description=_('Urgency'), label={
        'low': 'success',
        'medium': 'warning',
        'high': 'danger',
        'emergency': 'danger',
    })
    def display_urgency(self, obj):
        return obj.urgency_level
