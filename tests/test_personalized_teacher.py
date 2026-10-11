import json
import tempfile
import unittest
from pathlib import Path
from clinical_skill_loop.agent.skills import snapshot
from clinical_skill_loop.learning.library import apply_proposal
from clinical_skill_loop.learning.teacher import validate_advice


class PersonalizedTeacherTests(unittest.TestCase):
    def test_capacity_and_optional_rationale(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); source = r / 'empty'; source.mkdir()
            changes = [{'action': 'upsert', 'name': f'skill-{i}', 'description': 'Test',
                        'body': 'x' * 33000} for i in range(12)]
            apply_proposal(source, r / 'twelve', {'changes': changes})
            self.assertEqual(len(list((r / 'twelve').glob('*/SKILL.md'))), 12)
            changes.append({**changes[0], 'name': 'thirteenth'})
            with self.assertRaisesRegex(ValueError, 'maximum is 12'):
                apply_proposal(source, r / 'thirteen', {'changes': changes})

    def test_full_trajectory_and_native_skill_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); source = r / 'library'; source.mkdir()
            skill = source / 'known'; skill.mkdir(); (skill / 'SKILL.md').write_text('Test body')
            state = snapshot(source, r / 'source-skills')
            case = r / 'case'; case.mkdir(); (case / 'trajectory.json').write_text('abcdef')
            context = {'cases': [str(case)], 'library_hash': state['tree_sha256']}
            advice = dict(experience_pattern='test', test_ordering_experience='test',
                          diagnostic_decision_experience='test', recommended_library_action='REFINE:known - test')
            with self.assertRaisesRegex(ValueError, 'every page'):
                validate_advice(r, context, advice)
            (r / 'access.jsonl').write_text(json.dumps(dict(position=0, start=0, stop=6))+'\n')
            with self.assertRaisesRegex(ValueError, 'Load the existing'):
                validate_advice(r, context, advice)
            rows = [dict(type='tool/call', data=dict(callId='a', name='skill', arguments='{"name":"known"}')),
                    dict(type='tool/result', data=dict(message=dict(source=dict(callId='a'),
                         content=[dict(text='<skill_content name="known">Test body</skill_content>')])))]
            (r / 'events.jsonl').write_text('\n'.join(map(json.dumps, rows)))
            validate_advice(r, context, advice)
            context['library_hash'] = 'wrong'
            with self.assertRaisesRegex(ValueError, 'snapshot'):
                validate_advice(r, context, advice)


if __name__ == '__main__':
    unittest.main()
