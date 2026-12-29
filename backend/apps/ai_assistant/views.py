import uuid
import logging
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.throttling import ScopedRateThrottle
from .models import AIConversation
from .serializers import ChatMessageSerializer, ConversationSerializer, SymptomAssessmentSerializer
from .services import DISCLAIMER, DentalAIService

logger = logging.getLogger(__name__)


class ChatView(viewsets.ViewSet):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'ai_assistant'

    def get_permissions(self):
        return [AllowAny()]

    @action(detail=False, methods=['post'], url_path='chat')
    def chat(self, request):
        serializer = ChatMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id') or str(uuid.uuid4())
        user = request.user if request.user.is_authenticated else None

        try:
            ai_service = DentalAIService()
            result = ai_service.chat(session_id=session_id, user_message=message, user=user)
            return Response({
                'success': True,
                'data': {
                    'session_id': session_id,
                    'response': result['response'],
                    'is_ai': result['is_ai'],
                    'urgency_level': result['urgency_level'],
                    'recommended_specializations': result['recommended_specializations'],
                    'recommended_clinics': result['recommended_clinics'],
                    'disclaimer': DISCLAIMER,
                },
            })
        except Exception:
            logger.exception('AI chat error for session %s', session_id)
            return Response({'success': False, 'message': 'The assistant is not available right now.'}, status=503)

    @action(detail=False, methods=['post'], url_path='symptom-check')
    def symptom_check(self, request):
        serializer = SymptomAssessmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        symptoms = serializer.validated_data['symptoms']
        severity = serializer.validated_data.get('severity', 'moderate')

        try:
            ai_service = DentalAIService()
            assessment = ai_service.assess_symptoms(symptoms, severity=severity)
            return Response({
                'success': True,
                'data': {
                    **assessment,
                    'disclaimer': DISCLAIMER,
                },
            })
        except Exception:
            logger.exception('Symptom check error')
            return Response({'success': False, 'message': 'Assessment failed. Please try again.'}, status=500)


class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'delete']

    def get_queryset(self):
        return AIConversation.objects.filter(
            user=self.request.user, is_active=True
        ).order_by('-updated_at')

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active'])
