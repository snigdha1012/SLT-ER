"""Feedback-value reports reject mislabeled historical results and empty controls."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import unittest
from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_feedback_value import published_reference, validate_condition, response_outcomes


class FeedbackValueReportTests(unittest.TestCase):
    def test_response_outcomes_partition_without_relabeling_unmatched_answers(self):
        base = {'status': 'completed', 'correct': False, 'valid_format': True,
                'prediction': None, 'label': 'pancreatitis'}
        rows = [dict(base, correct=True, prediction='pancreatitis'),
                dict(base, status='error'), dict(base, valid_format=False),
                dict(base), dict(base, prediction='cholecystitis')]
        counts = response_outcomes(rows)
        self.assertEqual(set(counts.values()), {1})
        self.assertEqual(sum(counts.values()), len(rows))
        self.assertEqual(counts['completed_valid_unmatched'], 1)
        for row in [dict(base, correct=True), dict(base, prediction='pancreatitis'),
                    dict(base, valid_format=False, prediction='cholecystitis')]:
            with self.assertRaises(ValueError):
                response_outcomes([row])

    def fixture(self):
        config = load_config(Path(__file__).resolve().parents[1] / 'configs/diagnosis-32k-probe.toml')
        flags = {'--max-model-len': '32768', '--max-num-seqs': '4', '--tensor-parallel-size': '1',
                 '--seed': '0', '--port': '8002', '--gpu-memory-utilization': '0.92', '--kv-cache-dtype': 'auto',
                 '--tool-call-parser': 'hermes', '--served-model-name': config.agent.model,
                 '--revision': config.model_revision, '--default-chat-template-kwargs': json.dumps({'enable_thinking': False})}
        argv = ['python', 'vllm', 'serve', 'pinned-model']
        for flag, value in flags.items():
            argv += [flag, value]
        cases = [{'patient': 1}]
        manifest = {'cases': cases, 'split_sha256': 'split', 'partition': 'holdout', 'feedback': 'none',
                    'settings': asdict(config.agent), 'model_revision': config.model_revision,
                    'config_sha256': 'config', 'skills': 'empty-frozen',
                    'prompt_sha256': hashlib.sha256(render_prompt(config.prompt_template, config.agent).encode()).hexdigest(),
                    'workers_per_endpoint': 4, 'source_sha256': {}, 'packages': {}, 'archive_sha256': 'archive',
                    'serving': {'engine_seed': 0, 'servers': [{'gpu_ids': '2', 'argv': argv}], 'packages': {},
                        'driver': 'pinned', 'generation_defaults': {'temperature': 1.0, 'top_p': .95, 'top_k': 20,
                        'enable_thinking': False, 'reasoning_effort': None}}}
        return manifest, (config, 'config', None, cases, 'split', 0, 2)

    def test_empty_control_requires_no_snapshot_and_does_not_modify_manifest(self):
        manifest, args = self.fixture()
        before = deepcopy(manifest)
        validate_condition(manifest, *args)
        self.assertEqual(manifest, before)
        manifest['skill_manifest'] = {'tree_sha256': 'accidental-skills'}
        with self.assertRaisesRegex(ValueError, 'Empty control'):
            validate_condition(manifest, *args)

    def test_precision_or_context_drift_rejected(self):
        manifest, args = self.fixture()
        argv = manifest['serving']['servers'][0]['argv']
        argv[argv.index('--kv-cache-dtype') + 1] = 'fp8'
        with self.assertRaisesRegex(ValueError, 'precision'):
            validate_condition(manifest, *args)
        manifest, args = self.fixture()
        manifest['settings']['context_window'] = 16384
        with self.assertRaisesRegex(ValueError, 'Diagnosis settings'):
            validate_condition(manifest, *args)

    def test_historical_hash_must_belong_to_the_requested_feedback_and_checkpoint(self):
        published = [{'replicate': 1, 'training_cases': 100, 'inference_seed': 0,
            'feedback': 'gold', 'manifest_sha256': 'manifest', 'audit_sha256': 'audit', 'correct': 340}]
        run = {'manifest_sha256': 'manifest', 'audit_sha256': 'audit', 'summary': {'correct': 340}}
        self.assertEqual(published_reference(published, run, 1, 100, 0, 'gold'), published[0])
        for cutoff, feedback in [(250, 'gold'), (100, 'correctness-only')]:
            with self.assertRaisesRegex(ValueError, 'specified published'):
                published_reference(published, run, 1, cutoff, 0, feedback)
        run['audit_sha256'] = 'different-audit'
        with self.assertRaisesRegex(ValueError, 'audit differs'):
            published_reference(published, run, 1, 100, 0, 'gold')
