"""Gold supervision must not cross score-only feedback boundaries."""
import json
import tempfile
import unittest
from pathlib import Path
from clinical_skill_loop.learning.feedback import FeedbackReader, visible_prediction


class FeedbackModeTests(unittest.TestCase):
    def test_score_only_allowlist_preserves_answer_and_removes_future_gold_fields(self):
        original = {'position': 3, 'status': 'completed', 'final_response': 'Own answer',
                    'expected_label': 'PRIVATE_GOLD', 'future_answer_explanation': 'PRIVATE_GOLD',
                    'score': {'correct': False, 'future_gold_detail': 'PRIVATE_GOLD'}}
        visible = visible_prediction(original, 'score-only-trajectory')
        self.assertEqual(visible, {'position': 3, 'status': 'completed', 'final_response': 'Own answer',
                                  'score': {'correct': False}})
        self.assertEqual(original['expected_label'], 'PRIVATE_GOLD')
        self.assertEqual(visible_prediction(original, 'score-gold-trajectory'), original)
        with self.assertRaises(ValueError):
            visible_prediction(original, 'typo')

    def test_old_history_and_paged_evidence_do_not_reveal_gold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); cases = []
            for i in range(2):
                case = root / str(i); case.mkdir(); cases.append(str(case))
                (case/'prediction.json').write_text(json.dumps({'expected_label': 'PRIVATE_GOLD',
                    'score': {'correct': i == 0}, 'final_response': 'Own diagnosis'}))
                (case/'trajectory.json').write_text('Clinical evidence. ' * 500)
            reader = FeedbackReader({'cases': cases, 'library': str(root),
                'feedback_mode': 'score-only-trajectory'}, root/'access.jsonl')
            self.assertEqual(reader.list_history(), [{'position': 0, 'score': {'correct': True}},
                                                    {'position': 1, 'score': {'correct': False}}])
            first = reader.read_case(0); second = reader.read_case(0, first['next_offset'])
            self.assertNotIn('PRIVATE_GOLD', json.dumps([first, second, reader.list_history()]))
            self.assertEqual(first['trajectory'] + second['trajectory'], 'Clinical evidence. ' * 500)
            with self.assertRaises(ValueError):
                reader.read_case(2)
            with self.assertRaises(ValueError):
                FeedbackReader({'feedback_mode': 'unknown'}, root/'access.jsonl')
