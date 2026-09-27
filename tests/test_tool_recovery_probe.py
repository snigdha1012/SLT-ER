from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.agent.skills import snapshot
from scripts.evaluation.analyze_tool_recovery import recovery_row
from scripts.evaluation.collect_tool_recovery_probe import context_config, validate_deletion, validate_tasks


def call(identifier, name):
    return {'type': 'tool/call', 'data': {'callId': identifier, 'name': name}}


def result(identifier, error=None):
    data = {'message': {'source': {'callId': identifier}, 'content': []}}
    if error:
        data['error'] = {'code': error}
    return {'type': 'tool/result', 'data': data}


class ToolRecoveryProbeTests(unittest.TestCase):
    def test_context_extension_only_changes_declared_context(self):
        repo = Path(__file__).resolve().parents[1]
        self.assertEqual(context_config({}, repo)[1].agent.context_window, 16384)
        self.assertEqual(context_config({'context_window': 32768}, repo)[1].agent.context_window, 32768)
        with self.assertRaisesRegex(ValueError, 'Undeclared context'):
            context_config({'context_window': 65536}, repo)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'configs').mkdir()
            for name in ['learning.toml', 'diagnosis-32k-probe.toml']:
                content = (repo/'configs'/name).read_text()
                # Make prompt paths absolute for this isolated configuration copy.
                content = content.replace('../src/', str(repo/'src')+'/')
                if name.startswith('diagnosis'):
                    content = content.replace('max_tokens = 4096', 'max_tokens = 8192')
                (root/'configs'/name).write_text(content)
            with self.assertRaisesRegex(ValueError, 'changes another setting'):
                context_config({'context_window': 32768}, root)

    def metric(self, events):
        prediction = {'position': 0, 'expected_label': 'pancreatitis', 'status': 'completed',
                      'score': {'correct': False, 'predicted_label': None}}
        return recovery_row(events, prediction)

    def test_correction_requires_a_later_correct_name(self):
        wrong = [call('bad', 'laboratory_tests'), result('bad', 'UNKNOWN_TOOL')]
        good = [call('good', 'mcp__clinical__laboratory_tests'), result('good')]
        self.assertEqual(self.metric(wrong + good)['corrected'], ['laboratory_tests'])
        before = self.metric(good + wrong)
        self.assertEqual(before['corrected'], [])
        self.assertEqual(before['recognized'], ['laboratory_tests'])
        self.assertEqual(self.metric(wrong)['recognized'], [])

    def test_attempt_and_success_are_different(self):
        events = [call('a', 'laboratory_tests'), result('a', 'UNKNOWN_TOOL'),
                  call('b', 'mcp__clinical__laboratory_tests'), result('b', 'EXECUTION_FAILED')]
        row = self.metric(events)
        self.assertEqual(row['corrected'], ['laboratory_tests'])
        self.assertEqual(row['recognized'], [])

    def test_other_unknown_tools_are_not_lab_errors(self):
        row = self.metric([call('x', 'some-skill'), result('x', 'UNKNOWN_TOOL')])
        self.assertEqual(row['unknown'], [])

    def test_fixed_tasks_reject_missing_pair_and_reassignment(self):
        tasks = [dict(condition=c, seed=s, gpu=g, port=8000+g, name=f'run{i}')
                 for i, (c,s,g) in enumerate([('intact',0,0),('delete-stop',0,1),('intact',1,2),('delete-stop',1,0)])]
        validate_tasks(tasks)
        with self.assertRaises(ValueError):
            validate_tasks(tasks[:-1])
        changed = deepcopy(tasks); changed[0]['gpu'] = 1
        with self.assertRaises(ValueError):
            validate_tasks(changed)

    def test_deletion_preserves_every_other_byte(self):
        record = json.loads((Path(__file__).resolve().parents[1] / 'results/tool-recovery-intervention.json').read_text())
        sentence = record['deleted_sentence']
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); source = base/'source'; target = record['changed_file']
            (source/target).parent.mkdir(parents=True)
            (source/target).write_text('Before. '+sentence+'After.\n')
            (source/'other.md').write_text('Unchanged clinical rule.\n')
            record['intact'] = snapshot(source, base/'intact')
            (source/target).write_text('Before. After.\n')
            record['delete_stop'] = snapshot(source, base/'deleted')
            validate_deletion(base/'intact', base/'deleted', record)
            (source/'other.md').write_text('Modified clinical rule.\n')
            record['delete_stop'] = snapshot(source, base/'changed')
            with self.assertRaisesRegex(ValueError, 'Another skill changed'):
                validate_deletion(base/'intact', base/'changed', record)
