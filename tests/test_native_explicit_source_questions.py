"""Fictional bilingual source questions; no real scripture or model access."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jace.engine import CognitiveEngine
from jace.ethics import assess
from jace.reasoner import LocalReasoner
from jace.models import CanonicalEntry


CASES = {
    'gu': ('ઘર સાફ કરવા માટે આગમનું ચોક્કસ અવતરણ આપો.',
           'આગમમાં શું કહ્યું છે?',
           'ફોટો શેર કરવા વિશે આગમનો ચોક્કસ શ્લોક આપો.',
           'સ્રોત-આધારિત જવાબ આપી શકતો નથી',
           'મૂળ અંશો પ્રશ્નનો જવાબ આપે છે કે નહીં તે નક્કી કરી શકતો નથી',
           'વ્યવહારુ યોજના:',
           'ઘર સાફ કરવા માટે અહિંસાનો વિચાર કરો.'),
    'hi': ('घर साफ करने के लिए आगम का सटीक उद्धरण दें।',
           'आगम में क्या कहा गया है?',
           'फोटो शेयर करने के बारे में आगम का सटीक श्लोक दें।',
           'स्रोत-आधारित उत्तर नहीं दे सकता',
           'मूल अंश प्रश्न का उत्तर देते हैं या नहीं, यह तय नहीं कर सकता',
           'व्यावहारिक योजना:',
           'घर साफ करने में अहिंसा का विचार करें।'),
}


class NativeExplicitSourceTests(unittest.TestCase):
    def test_explicit_question_abstains_before_planning_or_consent(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = CognitiveEngine(db_path=Path(directory)/'fixture.sqlite3',
                                     canonical_path='', reasoner=LocalReasoner())
            try:
                with patch('urllib.request.urlopen', side_effect=AssertionError('no network')):
                    for lang, (quote, question, consent, absence, _, plan, _) in CASES.items():
                        for query in (quote, question, consent):
                            with self.subTest(language=lang, query=query):
                                result = engine.think('fictional-user', query)
                                self.assertIn(absence, result.response)
                                self.assertNotIn(plan, result.response)
                                self.assertIsNone(result.action)
            finally:
                engine.close()

    def test_present_evidence_preserves_original_excerpt_without_claiming_support(self):
        entry = CanonicalEntry(entry_id='fictional-1', title='Fictional tile note',
            principle='Inspect the blue tile before wiping.', guidance='Fictional fixture.',
            source='Fixture author', tags=[], work='Invented booklet', language='en',
            location='Fictional section', license='Original test fixture', verified=True)
        for lang, (quote, _, _, _, uncertainty, plan, _) in CASES.items():
            with self.subTest(language=lang):
                answer, action = LocalReasoner().respond(quote, assess(quote), [], [entry], [])
                self.assertIn(uncertainty, answer)
                self.assertIn(entry.principle, answer)
                self.assertIn('[fictional-1]', answer)
                self.assertNotIn(plan, answer)
                self.assertIsNone(action)
                missing, _ = LocalReasoner().respond(quote, assess(quote), [], [entry, entry], [])
                self.assertIn(CASES[lang][3], missing)

    def test_value_mention_alone_does_not_trigger_source_request(self):
        for lang, (*_, plan, practical) in CASES.items():
            with self.subTest(language=lang):
                answer, _ = LocalReasoner().respond(practical, assess(practical), [], [], [])
                self.assertNotIn(CASES[lang][3], answer)
