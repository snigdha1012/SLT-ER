import json
from pathlib import Path
import tempfile
import unittest
from scripts.evaluation.verify_library_appraisal import initial_feedback


class LibraryFeedbackAuditTests(unittest.TestCase):
    def test_reads_first_feedback_not_later_model_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'events.jsonl'
            feedback = {'expected_label': 'synthetic-label', 'correct': False}
            event = {'type': 'agent/inbox/spliced', 'data': {'inserted': [
                {'content': [{'type': 'text', 'text': 'The score and gold diagnosis follow:\n' + json.dumps(feedback)}]}]}}
            path.write_text(json.dumps(event) + '\n' + json.dumps({'type': 'agent/response', 'text': 'correct'}) + '\n')
            self.assertEqual(initial_feedback(path), feedback)
            event['data']['inserted'][0]['content'][0]['text'] = 'No gold diagnosis here.'
            path.write_text(json.dumps(event) + '\n')
            with self.assertRaises(ValueError):
                initial_feedback(path)
