import json
from pathlib import Path
import tempfile
import unittest

from scripts.evaluation.collect_tool_interface_probe import event_metrics, interaction
from scripts.experiments.prepare_tool_interface_probe import prepare


class ToolInterfaceProbeTests(unittest.TestCase):
    def test_transport_duplicates_and_repeated_loads_are_distinct(self):
        events = []
        for ident in ['first', 'second']:
            call = {'type': 'tool/call', 'data': {'callId': ident, 'name': 'skill',
                    'arguments': json.dumps({'name': 'skill-usage-clarification'})}}
            result = {'type': 'tool/result', 'data': {'message': {'source': {'callId': ident},
                      'content': [{'text': '<skill_content name="skill-usage-clarification">'}]}}}
            events.extend([call, call, result, result])
        events.extend([
            {'type': 'tool/call', 'data': {'callId': 'bad', 'name': 'not-a-tool', 'arguments': '{}'}},
            {'type': 'tool/result', 'data': {'message': {'source': {'callId': 'bad'}},
                                          'error': {'code': 'UNKNOWN_TOOL'}}}])
        result = event_metrics(events, {'not-a-tool'})
        self.assertEqual(result['tool_calls'], 3)
        self.assertEqual(result['successful_skill_loads'], 2)
        self.assertEqual(result['repeated_skill_loads'], 1)
        self.assertEqual(result['calls_to_skill_names'], 1)
        self.assertEqual(result['unknown_tool_results'], 1)
        events.append({'type': 'tool/call', 'data': {'callId': 'bad', 'name': 'different'}})
        with self.assertRaises(ValueError):
            event_metrics(events, set())

    def test_interaction_and_alignment(self):
        groups = {name: {seed: [{'position': 0, 'label': 'appendicitis', 'correct': correct}]
                         for seed in (0, 1)}
                  for name, correct in [('intact', False), ('remove-tool-protocol', False),
                                        ('remove-loading-rule', False), ('remove-both', True)]}
        self.assertEqual(interaction(groups, 100)['interaction_pp'], 100)
        groups['remove-both'][1][0]['position'] = 1
        with self.assertRaises(ValueError):
            interaction(groups, 100)

    def test_preparation_rejects_wrong_library(self):
        from clinical_skill_loop.agent.skills import snapshot
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'empty').mkdir()
            snapshot(root / 'empty', root / 'source')
            with self.assertRaises(ValueError):
                prepare(root / 'source', root / 'output')
            self.assertFalse((root / 'output').exists())
