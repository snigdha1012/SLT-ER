import copy
from dataclasses import asdict
import hashlib
import json
import tempfile
from unittest.mock import patch
from pathlib import Path
import unittest

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.compare_audited_pairs import compare, validate_reference, read_reference


class AuditedPairComparisonTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(__file__).resolve().parents[1]
        self.config = load_config(self.repo / 'configs/learning.toml')
        self.cases = [{'patient': 1}, {'patient': 2}]
        self.record = dict(seed=0, manifest_sha256='manifest', audit_sha256='audit',
                           library_sha256='library', correct=300)
        prompt = render_prompt(self.config.prompt_template, self.config.agent)
        self.run = dict(manifest_sha256='manifest', audit_sha256='audit',
            summary=dict(cases=400, correct=300), manifest=dict(cases=self.cases,
                split_sha256='split', archive_sha256='archive',
                metric='single-final-JSON-primary-diagnosis-v2',
                source_sha256={'evaluation/diagnosis.py': 'scorer'},
                partition='holdout', feedback='none', settings=asdict(self.config.agent),
                model_revision=self.config.model_revision,
                prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                serving=dict(engine_seed=0), skill_manifest=dict(tree_sha256='library')))

    def validate(self, run, record=None):
        validate_reference(run, record or self.record, self.config, self.cases,
                           'split', 'archive', 'scorer')

    def test_rejects_scientifically_mismatched_reference(self):
        self.validate(self.run)
        mutations = [
            lambda r: r.update(audit_sha256='other audit'),
            lambda r: r['manifest'].update(cases=list(reversed(self.cases))),
            lambda r: r['manifest'].update(archive_sha256='other archive'),
            lambda r: r['manifest'].update(metric='another metric'),
            lambda r: r['manifest']['source_sha256'].update({'evaluation/diagnosis.py': 'changed'}),
            lambda r: r['manifest']['settings'].update(context_window=32768),
            lambda r: r['manifest']['serving'].update(engine_seed=1),
            lambda r: r['manifest']['skill_manifest'].update(tree_sha256='other checkpoint'),
            lambda r: r['manifest'].update(feedback='gold'),
            lambda r: r['summary'].update(correct=301),
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                run = copy.deepcopy(self.run)
                mutation(run)
                with self.assertRaises(ValueError):
                    self.validate(run)

    def test_empty_reference_cannot_hide_nonempty_skills(self):
        record = dict(self.record, library_sha256=None)
        run = copy.deepcopy(self.run)
        run['manifest']['skills'] = 'empty-frozen'
        with self.assertRaises(ValueError):
            self.validate(run, record)
        del run['manifest']['skill_manifest']
        self.validate(run, record)

    def test_expanded_records_are_verified_without_archiving(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def write(name, value):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
                return hashlib.sha256(path.read_bytes()).hexdigest()
            manifest_hash = write('manifest.json', {'cases': [{'pathology': 'appendicitis'}] * 400})
            summary_hash = write('summary.json', dict(cases=400, correct=400,
                skill_changes=0, manifest_sha256=manifest_hash))
            hashes = {}
            for i in range(400):
                for filename in ['prediction.json', 'events.jsonl']:
                    name = f'cases/{i:04d}/{filename}'
                    hashes[name] = write(name, {'synthetic': i})
            write('audit.json', dict(verified_cases=400, unique_sessions=400,
                patient_overlap=0, skill_changes=0, manifest_sha256=manifest_hash,
                artifact_sha256=hashes))
            write('timing.json', dict(status='completed', summary_sha256=summary_hash))
            with patch('scripts.evaluation.compare_audited_pairs.case_metrics',
                       side_effect=lambda p: {'position': int(p.name), 'label': 'appendicitis'}), \
                 patch('scripts.evaluation.compare_audited_pairs.condition_summary',
                       side_effect=lambda rows: {'correct': len(rows)}):
                result = read_reference(root)
                self.assertEqual(len(result['rows']), 400)
                self.assertIsNone(result['archive_index_sha256'])
                self.assertFalse((root / 'archives').exists())
                # A restored run may retain pointers to absent archive copies.
                write('archive-index.json', {'cases/0000': {'archive': 'archives/missing.tar.gz'}})
                self.assertEqual(len(read_reference(root)['rows']), 400)
                (root / 'cases/0000/events.jsonl').write_text('changed')
                with self.assertRaisesRegex(ValueError, 'audited bytes'):
                    read_reference(root)

    def test_archive_only_records_keep_the_archive_verification_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'archive-index.json').write_text('{}')
            with patch('scripts.evaluation.compare_audited_pairs.read_audited_run',
                       return_value={'verified': True}) as reader:
                self.assertEqual(read_reference(root), {'verified': True})
                reader.assert_called_once_with(root)

    def test_unavailable_history_retains_contrast_without_interval(self):
        spec = dict(schema_version=1, bootstrap=dict(resamples=5000, seed=20260924),
            groups={k: dict(status='unavailable', reason='Exact record missing')
                    for k in ['reference', 'candidate']},
            contrasts=[dict(name='declared', reference='reference', candidate='candidate')])
        result = compare(spec, self.repo)
        contrast = result['contrasts']['declared']
        self.assertEqual(contrast['status'], 'unavailable')
        self.assertNotIn('mean_accuracy_delta_pp', contrast)
        spec['groups']['reference']['runs'] = []
        with self.assertRaises(ValueError):
            compare(spec, self.repo)


if __name__ == '__main__':
    unittest.main()
