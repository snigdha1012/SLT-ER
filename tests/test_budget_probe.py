"""Context-probe reporting must reject feedback, library, or budget drift."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import unittest
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.agent.settings import render_prompt
from scripts.evaluation.collect_budget_probe import validate_manifest


class BudgetProbeTests(unittest.TestCase):
    def fixture(self):
        config = load_config(Path(__file__).resolve().parents[1] / 'configs/learning.toml')
        snapshot = {'tree_sha256': 'frozen'}
        cases = [{'patient': 1}, {'patient': 2}]
        pairs = {'--max-model-len': '32768', '--max-num-seqs': '4', '--tensor-parallel-size': '1',
                 '--seed': '0', '--port': '8000', '--gpu-memory-utilization': '0.92',
                 '--tool-call-parser': 'hermes', '--served-model-name': config.agent.model,
                 '--revision': config.model_revision, '--default-chat-template-kwargs': json.dumps({'enable_thinking': False})}
        argv = ['python', 'vllm', 'serve', 'pinned-model']
        for k, v in pairs.items():
            argv += [k, v]
        manifest = {'cases': cases, 'split_sha256': 'split', 'partition': 'holdout', 'feedback': 'none',
                    'settings': asdict(config.agent), 'model_revision': config.model_revision,
                    'config_sha256': 'config', 'skill_manifest': snapshot,
                    'prompt_sha256': hashlib.sha256(render_prompt(config.prompt_template, config.agent).encode()).hexdigest(),
                    'workers_per_endpoint': 4, 'source_sha256': {}, 'packages': {}, 'archive_sha256': 'archive',
                    'serving': {'engine_seed': 0, 'servers': [{'gpu_ids': '0', 'argv': argv}], 'packages': {},
                                'driver': 'pinned', 'generation_defaults': {'temperature': 1.0, 'top_p': .95, 'top_k': 20,
                                'enable_thinking': False, 'reasoning_effort': None}}}
        return manifest, (config, 'config', snapshot, cases, 'split', 0)

    def test_valid_control_passes(self):
        manifest, args = self.fixture()
        self.assertEqual(validate_manifest(manifest, *args)['archive_sha256'], 'archive')

    def test_declared_replica_changes_only_gpu_and_port(self):
        manifest, args = self.fixture()
        reference = validate_manifest(manifest, *args)
        server = manifest['serving']['servers'][0]
        server['gpu_ids'] = '2'
        server['argv'][server['argv'].index('--port') + 1] = '8002'
        with self.assertRaises(ValueError):
            validate_manifest(manifest, *args)
        self.assertEqual(reference, validate_manifest(manifest, *args, expected_gpu=2))
        server['argv'][server['argv'].index('--max-model-len') + 1] = '16384'
        with self.assertRaises(ValueError):
            validate_manifest(manifest, *args, expected_gpu=2)

    def test_scientific_drift_is_rejected(self):
        original, args = self.fixture()
        for field, value in [('feedback', 'score-gold-trajectory'), ('cases', list(reversed(original['cases']))),
                             ('skill_manifest', {'tree_sha256': 'edited'}), ('workers_per_endpoint', 1)]:
            with self.subTest(field=field):
                manifest = deepcopy(original); manifest[field] = value
                with self.assertRaises(ValueError):
                    validate_manifest(manifest, *args)
        for field, value in [('max_tokens', 8192), ('max_steps', 40), ('context_window', 32768)]:
            with self.subTest(field=field):
                manifest = deepcopy(original); manifest['settings'][field] = value
                with self.assertRaises(ValueError):
                    validate_manifest(manifest, *args)
