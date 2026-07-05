from rest_framework import serializers
from .models import AIConversation, SymptomAssessment, DentalKnowledgeBase


class ChatMessageSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=2000)
    session_id = serializers.CharField(max_length=100, required=False, allow_blank=True)


class ConversationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIConversation
        fields = [
            'id', 'session_id', 'title', 'messages', 'urgency_level',
            'symptom_summary', 'recommended_specializations',
            'recommended_clinics', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'session_id', 'created_at', 'updated_at']


class SymptomAssessmentSerializer(serializers.Serializer):
    symptoms = serializers.ListField(
        child=serializers.CharField(max_length=200),
        min_length=1,
        max_length=20,
    )
    location = serializers.CharField(max_length=100, required=False, allow_blank=True)
    duration = serializers.CharField(max_length=100, required=False, allow_blank=True)
    severity = serializers.ChoiceField(choices=['mild', 'moderate', 'severe'], required=False)


class ChatResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField()
    response = serializers.CharField()
    urgency_level = serializers.CharField()
    recommended_specializations = serializers.ListField(child=serializers.CharField())
    recommended_clinics = serializers.ListField(child=serializers.DictField(), required=False)
    disclaimer = serializers.CharField()
