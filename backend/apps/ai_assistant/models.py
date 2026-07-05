import uuid
from django.db import models
from utils.models import TimestampedModel


class AIConversation(TimestampedModel):
    URGENCY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('emergency', 'Emergency'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_conversations',
    )
    session_id = models.CharField(max_length=100, unique=True)
    title = models.CharField(max_length=255, blank=True, default='Dental Consultation')
    messages = models.JSONField(
        default=list,
        blank=True,
        help_text='List of {role, content, timestamp} dicts.',
    )
    context = models.JSONField(
        default=dict,
        blank=True,
        help_text='Arbitrary context state for the conversation.',
    )
    symptom_summary = models.TextField(blank=True)
    urgency_level = models.CharField(
        max_length=20, choices=URGENCY_CHOICES, default='low'
    )
    recommended_specializations = models.JSONField(
        default=list,
        blank=True,
        help_text='E.g. ["Orthodontics", "Oral Surgery"]',
    )
    recommended_clinics = models.JSONField(
        default=list,
        blank=True,
        help_text='List of clinic UUIDs (as strings) recommended.',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'ai_conversations'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['session_id']),
        ]

    def __str__(self):
        return f'Conversation {self.session_id} — {self.urgency_level}'

    def add_message(self, role: str, content: str):
        from django.utils import timezone
        messages = self.messages or []
        messages.append({
            'role': role,
            'content': content,
            'timestamp': timezone.now().isoformat(),
        })
        self.messages = messages
        self.save(update_fields=['messages', 'updated_at'])


class DentalKnowledgeBase(TimestampedModel):
    CATEGORY_CHOICES = [
        ('symptom', 'Symptom'),
        ('treatment', 'Treatment'),
        ('procedure', 'Procedure'),
        ('medication', 'Medication'),
        ('prevention', 'Prevention'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    title = models.CharField(max_length=255)
    content = models.TextField()
    tags = models.JSONField(default=list, blank=True, help_text='E.g. ["toothache", "cavity"]')
    embedding_id = models.CharField(
        max_length=255,
        blank=True,
        help_text='ID used to reference this entry in ChromaDB vector store.',
    )

    class Meta:
        db_table = 'ai_knowledge_base'
        ordering = ['category', 'title']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['embedding_id']),
        ]

    def __str__(self):
        return f'[{self.get_category_display()}] {self.title}'


class SymptomAssessment(TimestampedModel):
    URGENCY_CHOICES = [
        ('low', 'Low — Home care / routine appointment'),
        ('medium', 'Medium — See dentist within a week'),
        ('high', 'High — See dentist within 24 hours'),
        ('emergency', 'Emergency — Go to ER or call 102'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        AIConversation,
        on_delete=models.CASCADE,
        related_name='assessments',
    )
    symptoms = models.JSONField(
        default=list,
        help_text='List of symptom strings reported by the patient.',
    )
    assessment_text = models.TextField(help_text='Full AI-generated assessment narrative.')
    urgency_level = models.CharField(max_length=20, choices=URGENCY_CHOICES)
    recommended_action = models.TextField(blank=True)
    specialist_type = models.CharField(
        max_length=100,
        blank=True,
        help_text='E.g. "Oral Surgeon", "Orthodontist"',
    )

    class Meta:
        db_table = 'ai_symptom_assessments'
        ordering = ['-created_at']

    def __str__(self):
        return f'Assessment for {self.conversation} — {self.urgency_level}'
