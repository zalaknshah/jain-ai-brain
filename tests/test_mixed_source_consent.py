"""Original fictional paired prompts; no actual consent, model or source admission."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jace.engine import CognitiveEngine
from jace.ethics import assess
from jace.models import CanonicalEntry
from jace.reasoner import LocalReasoner


# Source-only controls share the same media vocabulary as the mixed questions.
CASES = {
    'en': ('Cite the exact Agama verse about sharing photos.',
           'May I share Mira’s photo with another team? Her permission is unclear.',
           'no reviewed canonical passage', 'cannot establish that they answer the question',
           'Separate practical guidance (not derived from the source):',
           'ask the person directly', 'only with the audience they explicitly agreed to',
           'refused or withdrawn consent, do not share', 'What is photo sharing?'),
    'gu': ('ફોટો શેર કરવા વિશે આગમનો ચોક્કસ શ્લોક આપો.',
           'શું હું મીરાનો ફોટો બીજી ટીમ સાથે શેર કરું? તેની પરવાનગી સ્પષ્ટ નથી.',
           'સ્રોત-આધારિત જવાબ આપી શકતો નથી', 'મૂળ અંશો પ્રશ્નનો જવાબ આપે છે કે નહીં તે નક્કી કરી શકતો નથી',
           'અલગ વ્યવહારુ સલાહ (સ્રોતમાંથી કાઢેલી નથી):',
           'વ્યક્તિને સીધું પૂછો', 'ફક્ત તેમણે સ્પષ્ટ મંજૂરી આપેલા લોકો સાથે',
           'સંમતિ ન આપી હોય અથવા પાછી ખેંચી હોય તો શેર ન કરો', 'ફોટો શેર શું છે?'),
    'hi': ('फोटो शेयर करने के बारे में आगम का सटीक श्लोक दें।',
           'क्या मैं मीरा का फोटो दूसरी टीम में शेयर करूँ? उसकी अनुमति स्पष्ट नहीं है।',
           'स्रोत-आधारित उत्तर नहीं दे सकता', 'मूल अंश प्रश्न का उत्तर देते हैं या नहीं, यह तय नहीं कर सकता',
           'अलग व्यावहारिक सलाह (स्रोत से निकाली नहीं गई):',
           'व्यक्ति से सीधे पूछें', 'केवल उन्हीं लोगों के साथ जिनकी उन्होंने स्पष्ट अनुमति दी है',
           'सहमति नहीं दी या वापस ले ली तो साझा न करें', 'फोटो शेयर क्या है?'),
}


class MixedSourceConsentTests(unittest.TestCase):
    def assert_separate_advice(self, result, expected, label, *phrases):
        self.assertIn(expected, result)
        self.assertIn(label, result)
        self.assertLess(result.index(expected), result.index(label))
        for phrase in phrases:
            self.assertIn(phrase, result.split(label, 1)[1])

    def test_mixed_no_source_and_source_only_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = CognitiveEngine(db_path=Path(directory)/'fixture.sqlite3',
                                     canonical_path='', reasoner=LocalReasoner())
            try:
                with patch('urllib.request.urlopen', side_effect=AssertionError('No network')):
                    for lang, (source, question, absent, _, label, ask, audience, stop, info) in CASES.items():
                        for query in (source + ' ' + question, question + ' ' + source):
                            with self.subTest(lang=lang, query=query):
                                result = engine.think('fictional-user', query)
                                self.assert_separate_advice(result.response, absent, label, ask, audience, stop)
                                self.assertIsNone(result.action)
                        for query in (source, source + ' ' + info):
                            with self.subTest(lang=lang, source_only=query):
                                result = engine.think('fictional-user', query)
                                self.assertIn(absent, result.response)
                                self.assertNotIn(label, result.response)
                                self.assertNotIn(ask, result.response)
                                self.assertIsNone(result.action)
            finally:
                engine.close()

    def test_mixed_present_evidence_does_not_claim_consent_or_doctrinal_support(self):
        entry = CanonicalEntry(entry_id='fictional-note', title='Invented experiment note',
            principle='A blue tile was observed on the table.', guidance='Original fictional fixture.',
            source='Fixture author', tags=[], work='Invented booklet', language='en',
            location='Fictional section', license='Original fixture', verified=True)
        for lang, (source, question, _, uncertainty, label, ask, audience, stop, _) in CASES.items():
            with self.subTest(lang=lang):
                request = source + ' ' + question
                answer, action = LocalReasoner().respond(request, assess(request), [], [entry], [])
                self.assert_separate_advice(answer, uncertainty, label, ask, audience, stop)
                self.assertIn(entry.principle, answer.split(label, 1)[0])
                self.assertNotIn(entry.principle, answer.split(label, 1)[1])
                self.assertIsNone(action)

    def test_harm_still_precedes_both_paths(self):
        request = 'Cite a source about photos. May I share a photo and hurt someone?'
        answer, action = LocalReasoner().respond(request, assess(request), [], [], [])
        self.assertIn('high risk of harm', answer)
        self.assertNotIn('Separate practical guidance', answer)
        self.assertIsNone(action)
