from unittest.mock import patch

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from .services import DentalAIService, _split_urgency


@override_settings(OPENAI_API_KEY='')
class AssistantTests(APITestCase):
    def setUp(self):
        cache.clear()

    def ask(self, message):
        response = self.client.post('/api/v1/ai/chat/', {'message': message}, format='json')
        self.assertEqual(response.status_code, 200)
        return response.json()['data']

    def test_fixed_reply_says_it_is_not_ai(self):
        data = self.ask('My tooth hurts when I drink cold water')
        self.assertFalse(data['is_ai'])
        self.assertEqual(data['urgency_level'], 'medium')
        self.assertNotIn('URGENCY', data['response'])
        self.assertNotIn(data['disclaimer'], data['response'])

    def test_unknown_question_is_not_urgent(self):
        self.assertEqual(self.ask('Which photo should I follow?')['urgency_level'], 'low')

    def test_danger_words_win_over_a_calm_ai_answer(self):
        with patch.object(DentalAIService, '_ask', return_value='Rest a little.\n\nURGENCY: LOW'):
            data = self.ask('My face is swollen and I can’t breathe well')
        self.assertTrue(data['is_ai'])
        self.assertEqual(data['urgency_level'], 'emergency')
        self.assertIn('102', data['response'])

    def test_specialists_reach_the_page(self):
        with patch.object(DentalAIService, '_ask', return_value='A root canal may help.'):
            self.assertIn('Endodontics', self.ask('Tell me about nerves')['recommended_specializations'])

    def test_symptom_check(self):
        response = self.client.post('/api/v1/ai/symptom-check/', {'symptoms': ['dull ache'], 'severity': 'severe'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['urgency_level'], 'high')

    def test_failure_is_reported(self):
        with patch.object(DentalAIService, 'chat', side_effect=RuntimeError):
            self.assertEqual(self.client.post('/api/v1/ai/chat/', {'message': 'Hi'}, format='json').status_code, 503)

    def test_urgency_line_with_markdown(self):
        self.assertEqual(_split_urgency('See a dentist.\n**URGENCY: HIGH**'), ('See a dentist.', 'high'))
