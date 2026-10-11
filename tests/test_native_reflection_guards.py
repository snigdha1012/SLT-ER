"""Read evidence and source identity cannot be bypassed by a proposal."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from clinical_skill_loop.agent.skills import snapshot
from clinical_skill_loop.learning.feedback import loaded_native_skills
from clinical_skill_loop.learning.library import apply_proposal
from clinical_skill_loop.learning.workshop import SkillWorkshop


class NativeReflectionGuards(unittest.TestCase):
    def test_only_successful_native_loads_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'events.jsonl'
            rows = [
                {'type': 'assistant/message', 'data': {'text': '<skill_content name="fake">'}},
                {'type': 'tool/call', 'data': {'callId': 'a', 'name': 'skill', 'arguments': '{"name":"real"}'}},
                {'type': 'tool/result', 'data': {'message': {'source': {'callId': 'a'}, 'content': [
                    {'text': '<skill_content name="real">body</skill_content>', 'isError': True}]}}},
            ]
            p.write_text('\n'.join(map(json.dumps, rows)))
            self.assertEqual(loaded_native_skills(p), set())
            rows[-1]['data']['message']['content'][0]['isError'] = False
            p.write_text('\n'.join(map(json.dumps, rows)))
            self.assertEqual(loaded_native_skills(p), {'real'})

    def test_empty_change_needs_trajectory_but_not_whole_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); empty = r / 'empty'; empty.mkdir()
            source = r / 'source'
            apply_proposal(empty, source, {'changes': [{'action': 'upsert', 'name': 'existing',
                           'description': 'Synthetic', 'body': 'Original body'}]})
            reflection = r / 'reflection'; reflection.mkdir()
            snapshot(source, reflection / 'source-skills')
            case = r / 'case'; case.mkdir(); (case / 'trajectory.json').write_text('abc')
            workshop = SkillWorkshop({'skill_interface': 'native-v1', 'library': str(source),
                                     'cases': [str(case)]}, reflection)
            # Metadata-only no-change does not require loading irrelevant skill bodies.
            with patch('clinical_skill_loop.learning.workshop.validate_runtime', return_value={'status': 'passed'}):
                result = workshop.validate_skills({'changes': []})
            self.assertEqual(result['status'], 'passed')
            self.assertFalse(result['rationale_provided'])
            self.assertEqual(workshop.submit_skills(result['validation_id'])['status'], 'error')
            (reflection / 'access.jsonl').write_text(json.dumps({'position': 0, 'start': 0, 'stop': 3})+'\n')
            self.assertEqual(workshop.submit_skills(result['validation_id'])['status'], 'submitted')

    def test_delete_requires_read_and_source_change_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); source = r/'source'; (source/'existing').mkdir(parents=True)
            f = source/'existing/SKILL.md'; f.write_text('Original')
            reflection = r/'reflection'; reflection.mkdir(); snapshot(source, reflection/'source-skills')
            workshop = SkillWorkshop({'skill_interface':'native-v1','library':str(source)}, reflection)
            with self.assertRaisesRegex(ValueError, 'Load existing skills'):
                workshop.check_loaded_skills({'changes':[{'action':'delete','name':'existing'}]})
            f.write_text('Changed outside reflection')
            with self.assertRaisesRegex(ValueError, 'Source library changed'):
                workshop.check_loaded_skills({'changes':[]})
