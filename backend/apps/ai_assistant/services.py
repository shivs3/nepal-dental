"""
NepalDental AI Service

Powered by OpenAI GPT-4o-mini via LangChain.
Falls back gracefully when dependencies are not installed.
"""
import logging
import uuid
from django.conf import settings

logger = logging.getLogger(__name__)

DISCLAIMER = (
    'This AI assistant provides informational guidance only and is not a medical diagnosis. '
    'Always consult a licensed dentist for proper diagnosis and treatment.'
)

SYSTEM_PROMPT = """You are NepalDental AI, a helpful dental health assistant for Nepal.
You help patients understand symptoms, treatments, and find appropriate dental care.

IMPORTANT: Always add this disclaimer at the end of every response:
"This AI assistant provides informational guidance only and is not a medical diagnosis.
Always recommend consulting a licensed dentist for proper diagnosis and treatment."

For emergencies, direct patients to call 102 (Nepal Ambulance) or visit the nearest dental emergency clinic.

You are knowledgeable about:
- Common dental symptoms: toothache, sensitivity, swelling, bleeding gums, broken teeth
- Dental procedures common in Nepal: scaling, fillings, root canal, extractions, braces, implants
- Dental specialists: general dentist, orthodontist, oral surgeon, periodontist, endodontist, pediatric dentist
- Nepal-specific context: Nepalese Rupee (NPR) pricing, local clinics, available treatments
- Emergency situations: severe swelling, trauma, knocked-out tooth, abscess

URGENCY CLASSIFICATION (include in your response when symptoms are described):
- LOW: Minor sensitivity, mild discomfort — schedule routine appointment
- MEDIUM: Persistent pain, sensitivity to hot/cold — see dentist within a week
- HIGH: Severe pain, significant swelling — see dentist within 24 hours
- EMERGENCY: Facial swelling spreading to neck/eye, difficulty breathing/swallowing,
  knocked-out tooth (within 1 hour window), uncontrolled bleeding — call 102 or go to ER immediately

When assessing urgency, include a line like: "URGENCY: [LOW|MEDIUM|HIGH|EMERGENCY]"
"""

# Urgency keyword mappings for simple extraction
URGENCY_KEYWORDS = {
    'emergency': ['emergency', 'severe swelling', 'difficulty breathing', 'knocked out', 'uncontrolled bleeding'],
    'high': ['high', 'severe pain', 'significant swelling', 'abscess', 'within 24 hours'],
    'medium': ['medium', 'persistent pain', 'within a week', 'sensitivity to hot'],
    'low': ['low', 'minor', 'mild discomfort', 'routine'],
}

# Specialization keywords for recommendation extraction
SPECIALIZATION_MAP = {
    'Orthodontics': ['braces', 'alignment', 'crooked teeth', 'misaligned', 'orthodont'],
    'Oral Surgery': ['extraction', 'wisdom tooth', 'oral surgery', 'impacted', 'jaw surgery'],
    'Periodontics': ['gum disease', 'periodont', 'gum bleeding', 'gum recession'],
    'Endodontics': ['root canal', 'endodont', 'pulp', 'nerve pain'],
    'Pediatric Dentistry': ['child', 'children', 'pediatric', 'baby teeth', 'kid'],
    'Prosthodontics': ['denture', 'crown', 'bridge', 'prosthodont', 'missing teeth'],
    'Implantology': ['implant', 'dental implant', 'osseointegrat'],
    'General Dentistry': ['cleaning', 'filling', 'cavity', 'scaling', 'checkup', 'general'],
}


def _extract_urgency(response_text: str) -> str:
    """Parse urgency level from AI response text."""
    text_lower = response_text.lower()
    if 'urgency: emergency' in text_lower:
        return 'emergency'
    if 'urgency: high' in text_lower:
        return 'high'
    if 'urgency: medium' in text_lower:
        return 'medium'
    # Fallback: check keywords
    for level, keywords in URGENCY_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                return level
    return 'low'


def _extract_specializations(response_text: str) -> list:
    """Extract likely specialist recommendations from AI response text."""
    text_lower = response_text.lower()
    found = []
    for spec, keywords in SPECIALIZATION_MAP.items():
        for kw in keywords:
            if kw in text_lower:
                found.append(spec)
                break
    return list(dict.fromkeys(found))  # deduplicate preserving order


class DentalAIService:
    """
    Main AI service class that orchestrates conversation management
    and GPT-4o-mini inference via LangChain.
    """

    def __init__(self):
        self._openai_available = False
        self._langchain_available = False
        self._client = None
        self._setup()

    def _setup(self):
        """Try to initialize OpenAI and LangChain clients."""
        try:
            import openai
            openai.api_key = getattr(settings, 'OPENAI_API_KEY', '')
            self._openai_client = openai.OpenAI(api_key=openai.api_key)
            self._openai_available = bool(openai.api_key)
        except ImportError:
            logger.warning('openai package not installed. Run: pip install openai')

        try:
            from langchain_openai import ChatOpenAI
            from langchain.memory import ConversationBufferWindowMemory
            self._ChatOpenAI = ChatOpenAI
            self._Memory = ConversationBufferWindowMemory
            self._langchain_available = True
        except ImportError:
            logger.warning('langchain-openai not installed. Run: pip install langchain-openai')

    def get_or_create_session(self, session_id: str = None, user=None):
        """
        Get or create an AIConversation for the given session_id.
        If session_id is None, a new UUID is generated.
        """
        from apps.ai_assistant.models import AIConversation

        if not session_id:
            session_id = str(uuid.uuid4())

        conversation, created = AIConversation.objects.get_or_create(
            session_id=session_id,
            defaults={
                'user': user if user and user.is_authenticated else None,
                'title': 'Dental Consultation',
                'messages': [],
                'context': {},
            },
        )

        # Associate user if previously anonymous
        if not created and user and user.is_authenticated and not conversation.user:
            conversation.user = user
            conversation.save(update_fields=['user'])

        return conversation, session_id

    def chat(self, session_id: str, user_message: str, user=None) -> dict:
        """
        Process a user message and return an AI response.

        Returns:
            {
                response: str,
                urgency_level: str,
                recommendations: {specializations: list, clinics: list},
                disclaimer: str,
                session_id: str,
            }
        """
        conversation, session_id = self.get_or_create_session(session_id, user)

        # Save user message
        conversation.add_message('user', user_message)

        # Build message history for API
        messages = [{'role': 'system', 'content': SYSTEM_PROMPT}]
        # Include last 10 messages for context window
        recent = (conversation.messages or [])[-20:]
        for msg in recent[:-1]:  # Exclude the one we just added (already counted)
            messages.append({'role': msg['role'], 'content': msg['content']})
        messages.append({'role': 'user', 'content': user_message})

        ai_response = ''
        if self._openai_available:
            try:
                response = self._openai_client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=messages,
                    max_tokens=1024,
                    temperature=0.7,
                )
                ai_response = response.choices[0].message.content
            except Exception as exc:
                logger.error(f'OpenAI API error: {exc}')
                ai_response = self._fallback_response(user_message)
        else:
            ai_response = self._fallback_response(user_message)

        # Save assistant message
        conversation.add_message('assistant', ai_response)

        # Extract urgency and specializations
        urgency = _extract_urgency(ai_response)
        specializations = _extract_specializations(ai_response)

        # Get clinic recommendations
        clinic_ids = self.get_clinic_recommendations(specializations, user=user)

        # Persist extracted info to conversation
        conversation.urgency_level = urgency
        conversation.recommended_specializations = specializations
        conversation.recommended_clinics = clinic_ids
        conversation.save(update_fields=[
            'urgency_level', 'recommended_specializations',
            'recommended_clinics', 'updated_at',
        ])

        return {
            'response': ai_response,
            'urgency_level': urgency,
            'recommendations': {
                'specializations': specializations,
                'clinics': clinic_ids,
            },
            'disclaimer': DISCLAIMER,
            'session_id': session_id,
        }

    def assess_symptoms(self, symptoms_list: list) -> dict:
        """
        Run a structured symptom assessment and classify urgency.

        :param symptoms_list: List of symptom strings
        :return: Assessment dict
        """
        if not symptoms_list:
            return {
                'urgency_level': 'low',
                'assessment_text': 'No symptoms provided.',
                'recommended_action': 'Schedule a routine dental check-up.',
                'specialist_type': 'General Dentistry',
            }

        symptoms_text = ', '.join(symptoms_list)
        prompt = (
            f'A patient in Nepal reports the following dental symptoms: {symptoms_text}.\n\n'
            'Please provide:\n'
            '1. A brief assessment of the symptoms\n'
            '2. Urgency level: LOW, MEDIUM, HIGH, or EMERGENCY\n'
            '3. Recommended immediate action\n'
            '4. Type of dental specialist to consult\n\n'
            'Format your response with clear sections.'
        )

        messages = [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': prompt},
        ]

        assessment_text = ''
        if self._openai_available:
            try:
                response = self._openai_client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=messages,
                    max_tokens=512,
                    temperature=0.3,
                )
                assessment_text = response.choices[0].message.content
            except Exception as exc:
                logger.error(f'OpenAI symptom assessment error: {exc}')
                assessment_text = self._basic_symptom_assessment(symptoms_list)
        else:
            assessment_text = self._basic_symptom_assessment(symptoms_list)

        urgency = _extract_urgency(assessment_text)
        specialist = _extract_specializations(assessment_text)

        return {
            'urgency_level': urgency,
            'assessment_text': assessment_text,
            'recommended_action': self._get_recommended_action(urgency),
            'specialist_type': specialist[0] if specialist else 'General Dentistry',
        }

    def get_clinic_recommendations(self, specializations: list, location: str = None, user=None) -> list:
        """
        Query the Clinic model to find clinics matching the recommended specializations.

        :param specializations: List of specialization strings
        :param location: Optional location/district filter
        :param user: Optional user for location hints
        :return: List of clinic ID strings
        """
        try:
            from apps.clinics.models import Clinic
            from django.db.models import Q

            qs = Clinic.objects.filter(is_active=True, is_verified=True)

            if specializations:
                # Filter clinics that have at least one matching specialization
                spec_filter = Q()
                for spec in specializations[:3]:  # Limit to top 3
                    spec_lower = spec.lower()
                    spec_filter |= Q(specializations__icontains=spec_lower)
                qs = qs.filter(spec_filter)

            if location:
                qs = qs.filter(district__icontains=location)

            # Return top 5 clinic IDs by rating
            clinics = qs.order_by('-average_rating', '-total_reviews')[:5]
            return [str(c.id) for c in clinics]
        except Exception as exc:
            logger.error(f'Clinic recommendation error: {exc}')
            return []

    def _fallback_response(self, user_message: str) -> str:
        """Simple rule-based fallback when OpenAI is unavailable."""
        msg_lower = user_message.lower()

        if any(w in msg_lower for w in ['emergency', 'severe', 'swelling', 'bleeding heavily', 'can\'t breathe']):
            return (
                'Based on your description, this sounds like a dental emergency. '
                'Please call 102 (Nepal Ambulance) immediately or go to the nearest hospital emergency department.\n\n'
                'URGENCY: EMERGENCY\n\n'
                f'{DISCLAIMER}'
            )
        if any(w in msg_lower for w in ['toothache', 'tooth pain', 'severe pain']):
            return (
                'Tooth pain can have several causes including cavities, cracked teeth, or abscesses. '
                'If the pain is severe and persistent, please see a dentist as soon as possible.\n\n'
                'URGENCY: HIGH\n\n'
                f'{DISCLAIMER}'
            )
        if any(w in msg_lower for w in ['sensitivity', 'sensitive', 'cold', 'hot']):
            return (
                'Tooth sensitivity is often caused by enamel erosion, exposed dentin, or gum recession. '
                'A dentist can evaluate the cause and recommend treatment such as desensitizing toothpaste or fluoride treatment.\n\n'
                'URGENCY: MEDIUM\n\n'
                f'{DISCLAIMER}'
            )
        return (
            'Thank you for reaching out to NepalDental AI. For proper dental advice, '
            'please describe your symptoms in detail. I can help you understand your condition '
            'and find appropriate dental care in Nepal.\n\n'
            f'{DISCLAIMER}'
        )

    def _basic_symptom_assessment(self, symptoms: list) -> str:
        """Generate a basic assessment without AI when OpenAI is unavailable."""
        symptoms_text = ', '.join(symptoms)
        emergency_keywords = ['severe swelling', 'can\'t breathe', 'heavy bleeding', 'knocked out']
        high_keywords = ['abscess', 'severe pain', 'facial swelling']
        medium_keywords = ['persistent pain', 'sensitivity', 'gum bleeding']

        urgency = 'LOW'
        for kw in emergency_keywords:
            if any(kw in s.lower() for s in symptoms):
                urgency = 'EMERGENCY'
                break
        if urgency == 'LOW':
            for kw in high_keywords:
                if any(kw in s.lower() for s in symptoms):
                    urgency = 'HIGH'
                    break
        if urgency == 'LOW':
            for kw in medium_keywords:
                if any(kw in s.lower() for s in symptoms):
                    urgency = 'MEDIUM'
                    break

        return (
            f'Symptoms reported: {symptoms_text}.\n\n'
            f'URGENCY: {urgency}\n\n'
            f'Recommended action: {self._get_recommended_action(urgency.lower())}\n\n'
            f'{DISCLAIMER}'
        )

    def _get_recommended_action(self, urgency_level: str) -> str:
        actions = {
            'emergency': 'Call 102 (Nepal Ambulance) immediately or go to the nearest hospital emergency department.',
            'high': 'See a dentist within 24 hours. If unable to reach one, go to a dental emergency clinic.',
            'medium': 'Schedule an appointment with a dentist within the next week.',
            'low': 'Maintain good oral hygiene and schedule a routine dental check-up at your next convenience.',
        }
        return actions.get(urgency_level, actions['low'])
