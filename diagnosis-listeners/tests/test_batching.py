from concurrent.futures import ThreadPoolExecutor
import copy
import io
import json
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from diagnosis_listeners.client import Client
from diagnosis_listeners.core import digest
from diagnosis_listeners.full_dataset import configure_execution, one_case
from diagnosis_listeners.full_dataset_audit import peak_concurrency


class BatchingTests(unittest.TestCase):
    def test_client_keeps_unique_request_logs_and_bounds_network_concurrency(self):
        lock = threading.Lock()
        active, peak = 0, 0
        class Opener:
            def open(self, request, timeout):
                nonlocal active, peak
                with lock:
                    active += 1
                    peak = max(peak, active)
                time.sleep(.03)
                with lock:
                    active -= 1
                return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='stop',
                    message=dict(content='done'))])).encode())
        with tempfile.TemporaryDirectory() as d, patch('diagnosis_listeners.client.build_opener', return_value=Opener()):
            client = Client('http://127.0.0.1:20977/v1', 'model', d, max_inflight=2, execution_segment='batch-test')
            with ThreadPoolExecutor(max_workers=6) as pool:
                replies = list(pool.map(lambda i: client.chat([dict(role='user', content=str(i))], seed=i), range(12)))
            folders = sorted((Path(d) / 'requests').iterdir())
            self.assertEqual(len(replies), 12)
            self.assertEqual([p.name for p in folders], [f'{i:05d}' for i in range(1, 13)])
            self.assertEqual({json.loads((p / 'request.json').read_text())['seed'] for p in folders}, set(range(12)))
            self.assertEqual(peak, 2)
            self.assertTrue(all((p / 'response.json').exists() for p in folders))
            self.assertTrue(all(json.loads((p / 'execution.json').read_text())['segment_id'] == 'batch-test' for p in folders))

    def test_three_listeners_overlap_and_update_waits_for_all(self):
        barrier = threading.Barrier(3)
        counters = []
        class Tools:
            def __init__(self, observations):
                self.count = 0
                counters.append(self)
            def physical_examination(self):
                self.count += 1
                return 'abdominal pain'
        class FakeClient:
            def chat(self, messages, tools=None, **kwargs):
                system = messages[0]['content']
                if 'You revise reusable diagnostic skills' in system:
                    self.updated = True
                    return dict(content=json.dumps(dict(instruction='Verify evidence', evidence_ids=['L0:E0000'], rationale='Finding')))
                if kwargs.get('tool_choice') == 'required':
                    return dict(content='', tool_calls=[dict(id='call', type='function',
                        function=dict(name='physical_examination', arguments='{}'))])
                if 'MAIN diagnostic agent' not in system:
                    barrier.wait(timeout=3)
                return dict(content=json.dumps(dict(disease_class='appendicitis', diagnosis='appendicitis',
                    supporting_evidence=[dict(evidence_id='E0000', quote='abdominal pain', interpretation='Finding')])) )
        with tempfile.TemporaryDirectory() as d:
            args = SimpleNamespace(output=Path(d), seed=42, max_steps=8, max_skills=12,
                listener_workers=3, case_workers=4, max_inflight=8, execution_segment='batch-test')
            client = FakeClient()
            item = dict(case='00000', admission_id='1', gold='appendicitis', partition='train')
            record, learned = one_case(item, client, SimpleNamespace(history='abdominal pain'),
                                       [dict(type='function')], Tools, [], args)
            self.assertTrue(client.updated)
            self.assertEqual(sorted(t.count for t in counters), [1, 2, 3, 4])
            self.assertEqual(len(learned), 1)
            intervals = [(r['started_unix'], r['ended_unix']) for r in record['listeners']]
            self.assertEqual(peak_concurrency(intervals), 3)
            self.assertGreaterEqual(record['update_started_unix'], max(end for _, end in intervals))
            self.assertEqual({r['skill_hash'] for r in record['listeners']}, {digest([])})
            self.assertEqual(record['execution']['case_workers'], 1)

    def test_explicit_migration_preserves_manifest_and_rejects_diagnostic_changes(self):
        flags = ('--model', '--served-model-name', '--dtype', '--seed', '--tensor-parallel-size',
                 '--max-model-len', '--tool-call-parser', '--default-chat-template-kwargs')
        argv = [value for flag in flags for value in (flag, 'same')]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            old = dict(arguments=dict(seed=42, model='model', serving_record='old'), archive_sha256='a',
                split_sha256='b', plan=[dict(case='00000')], code_sha256={'core.py': 'a', 'runner.py': 'b'},
                serving_record=dict(argv=argv), started_unix=1)
            (root / 'manifest.json').write_text(json.dumps(old))
            (root / 'cases/00000').mkdir(parents=True)
            (root / 'cases/00000/record.json').write_text('{}')
            new = copy.deepcopy(old)
            new['arguments'].update(serving_record='new', listener_workers=3, case_workers=4, max_inflight=8)
            args = SimpleNamespace(output=root, resume=True, migrate_execution=True)
            segment = configure_execution(new, args)
            self.assertTrue(segment.startswith('batch-'))
            self.assertEqual(json.loads((root / 'manifest.json').read_text()), old)
            journal = json.loads((root / 'execution-segments.json').read_text())
            self.assertEqual(journal[-1]['processed_before'], 1)
            changed = copy.deepcopy(new)
            changed['arguments']['seed'] = 99
            with self.assertRaises(ValueError):
                configure_execution(changed, args)
            changed = copy.deepcopy(new)
            changed['code_sha256']['runner.py'] = 'changed'
            with self.assertRaises(ValueError):
                configure_execution(changed, args)


if __name__ == '__main__':
    unittest.main()
