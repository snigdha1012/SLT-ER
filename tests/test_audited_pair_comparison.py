import copy
from dataclasses import asdict
import hashlib
from pathlib import Path
import unittest

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.compare_audited_pairs import compare, validate_reference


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
