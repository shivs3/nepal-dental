"""
Answers general dental questions with OpenAI, or with a few fixed replies when OpenAI is not set up.
"""
import logging
import re
import uuid
from django.conf import settings

logger = logging.getLogger(__name__)

DISCLAIMER = (
    'This AI assistant provides informational guidance only and is not a medical diagnosis. '
    'Always consult a licensed dentist for proper diagnosis and treatment.'
)

SYSTEM_PROMPT = """You are NepalDental AI, a helpful dental health assistant for Nepal.
You help patients understand symptoms, treatments, and find appropriate dental care.

Give general information only. Never diagnose, never name a medicine dose, and never promise a result.
Do not quote prices and do not name clinics or dentists: the website shows those from checked records.
Do not write a disclaimer, the website adds one.

For emergencies, direct patients to call 102 (Nepal Ambulance) or visit the nearest dental emergency clinic.

You are knowledgeable about:
- Common dental symptoms: toothache, sensitivity, swelling, bleeding gums, broken teeth
- Dental procedures common in Nepal: scaling, fillings, root canal, extractions, braces, implants
- Dental specialists: general dentist, orthodontist, oral surgeon, periodontist, endodontist, pediatric dentist
- Emergency situations: severe swelling, trauma, knocked-out tooth, abscess

URGENCY CLASSIFICATION (include in your response when symptoms are described):
- LOW: Minor sensitivity, mild discomfort — schedule routine appointment
- MEDIUM: Persistent pain, sensitivity to hot/cold — see dentist within a week
- HIGH: Severe pain, significant swelling — see dentist within 24 hours
- EMERGENCY: Facial swelling spreading to neck/eye, difficulty breathing/swallowing,
  knocked-out tooth (within 1 hour window), uncontrolled bleeding — call 102 or go to ER immediately

When symptoms are described, end with one line on its own: "URGENCY: [LOW|MEDIUM|HIGH|EMERGENCY]"
"""

LEVELS = ['low', 'medium', 'high', 'emergency']

# Words in a visitor's own message that always lead to emergency advice, whatever the AI says.
DANGER_WORDS = [
    "can't breathe", 'cannot breathe', 'hard to breathe', 'difficulty breathing', 'trouble breathing',
    "can't swallow", 'cannot swallow', 'difficulty swallowing', 'trouble swallowing',
    'knocked out', 'bleeding heavily', 'heavy bleeding', 'uncontrolled bleeding', "won't stop bleeding",
    'severe swelling', 'swelling spreading', 'सास फेर्न', 'धेरै रगत',
]
EMERGENCY_REPLY = (
    'This can be an emergency. Call 102 (ambulance) or go to the nearest hospital emergency department now.'
)
URGENCY_LINE = re.compile(r'^[\W_]*urgency[\W_]*(low|medium|high|emergency)\b.*$', re.IGNORECASE | re.MULTILINE)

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


def _is_danger(text: str) -> bool:
    text = text.lower().replace('\u2019', "'")
    return any(word in text for word in DANGER_WORDS)


def _split_urgency(answer: str) -> tuple:
    """The answer without its "URGENCY: ..." line, and the level that line gave."""
    found = URGENCY_LINE.search(answer)
    return URGENCY_LINE.sub('', answer).strip(), found.group(1).lower() if found else 'low'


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
    """Keeps the conversation and asks OpenAI for answers."""

    def __init__(self):
        self._client = None
        if settings.OPENAI_API_KEY:
            import openai
            self._client = openai.OpenAI(api_key=settings.OPENAI_API_KEY, timeout=45, max_retries=1)

    def _ask(self, messages, max_tokens, temperature):
        """The AI's answer, or None when OpenAI is not set up or fails."""
        if not self._client:
            return None
        try:
            response = self._client.chat.completions.create(
                model=settings.OPENAI_MODEL, messages=messages, max_tokens=max_tokens, temperature=temperature,
            )
            return response.choices[0].message.content
        except Exception as exc:
            # The type only: the message can repeat what the visitor wrote.
            logger.error('OpenAI request failed: %s', type(exc).__name__)
            return None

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
        """Answers one message. `is_ai` is False when the reply is one of the fixed ones."""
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

        answer = self._ask(messages, max_tokens=1024, temperature=0.4)
        is_ai = answer is not None
        ai_response, urgency = _split_urgency(answer if is_ai else self._fallback_response(user_message))
        if _is_danger(user_message):
            urgency = 'emergency'
            if EMERGENCY_REPLY not in ai_response:
                ai_response = f'{EMERGENCY_REPLY}\n\n{ai_response}'

        conversation.add_message('assistant', ai_response)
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
            'is_ai': is_ai,
            'recommended_specializations': specializations,
            'recommended_clinics': clinic_ids,
            'disclaimer': DISCLAIMER,
            'session_id': session_id,
        }

    def assess_symptoms(self, symptoms_list: list, severity: str = 'moderate') -> dict:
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
            f'A patient in Nepal reports the following dental symptoms: {symptoms_text}. They call it {severity}.\n\n'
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

        answer = self._ask(messages, max_tokens=512, temperature=0.3)
        is_ai = answer is not None
        assessment_text, urgency = _split_urgency(answer if is_ai else self._basic_symptom_assessment(symptoms_list))
        if severity == 'severe' and LEVELS.index(urgency) < LEVELS.index('high'):
            urgency = 'high'
        if _is_danger(symptoms_text):
            urgency = 'emergency'
        specialist = _extract_specializations(assessment_text)

        return {
            'urgency_level': urgency,
            'is_ai': is_ai,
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

            qs = Clinic.objects.public().filter(is_verified=True)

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
        """Fixed replies for when OpenAI is unavailable."""
        text = user_message.lower()
        if _is_danger(text):
            return f'{EMERGENCY_REPLY}\n\nURGENCY: EMERGENCY'
        pain = (
            'Pain or swelling can have several causes, such as decay, a cracked tooth or an infection. '
            'See a dentist within 24 hours if it is strong or you have swelling. If swelling spreads, or it is hard '
            'to breathe or swallow, call 102 (ambulance).\n\nURGENCY: HIGH'
        )
        if any(w in text for w in ['severe', 'swelling', 'swollen', 'abscess']):
            return pain
        if any(re.search(rf'\b{w}\b', text) for w in ['sensitivity', 'sensitive', 'cold', 'hot']):
            return (
                'Sensitive teeth can come from worn enamel, gums that have pulled back, or decay. '
                'A dentist can find the cause. Book a visit within a week if it goes on.\n\nURGENCY: MEDIUM'
            )
        if any(w in text for w in ['toothache', 'pain', 'hurts']):
            return pain
        return (
            'I can only give a few fixed replies right now, and none fits your question. '
            'The treatment guides and articles on this website may help, or ask a dentist.'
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
            f'Recommended action: {self._get_recommended_action(urgency.lower())}'
        )

    def _get_recommended_action(self, urgency_level: str) -> str:
        actions = {
            'emergency': 'Call 102 (Nepal Ambulance) immediately or go to the nearest hospital emergency department.',
            'high': 'See a dentist within 24 hours. If unable to reach one, go to a dental emergency clinic.',
            'medium': 'Schedule an appointment with a dentist within the next week.',
            'low': 'Maintain good oral hygiene and schedule a routine dental check-up at your next convenience.',
        }
        return actions.get(urgency_level, actions['low'])
