import json
from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.agent.skills import snapshot
from scripts.evaluation.collect_stronger_chole_intervention import validate_variants, validate_tasks


class StrongerCholeInterventionTests(unittest.TestCase):
    def test_deletion_rejects_even_rehashed_unrelated_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = root / 'original'
            for name in ('acute-cholecystitis-management', 'other'):
                p = files / name / 'SKILL.md'
                p.parent.mkdir(parents=True)
                p.write_text(name)
            source_path = 'results/skills/qwen38-editor-trajectory-only-learning1/v35'
            source = snapshot(files, root / source_path)
            out = root / 'results/skills/interventions/stronger-chole'
            intact = snapshot(files, out / 'intact')
            (files / 'acute-cholecystitis-management/SKILL.md').unlink()
            deleted = snapshot(files, out / 'delete-chole')
            record = dict(source_path=source_path, source_snapshot=source,
                          deleted_skill='acute-cholecystitis-management',
                          conditions={'intact': intact, 'delete-chole': deleted})
            validate_variants(root, record)
            (out / 'delete-chole/skills/other/SKILL.md').write_text('changed')
            with self.assertRaises(ValueError):
                validate_variants(root, record)
            changed = snapshot(out / 'delete-chole/skills', root / 'rehashed')
            (out / 'delete-chole/manifest.json').write_text(json.dumps(changed))
            record['conditions']['delete-chole'] = changed
            with self.assertRaises(ValueError):
                validate_variants(root, record)

    def test_fixed_tasks_need_both_cohorts_and_fresh_pairs(self):
        from scripts.evaluation.collect_stronger_chole_intervention import COHORTS, CONDITIONS
        tasks = [dict(cohort=cohort, condition=c, seed=seed, gpu=i % 3, name=f'run-{i}',
                      config=COHORTS[cohort][0], split=COHORTS[cohort][1])
                 for i, (cohort, seed, c) in enumerate(
                     (cohort, seed, c) for cohort in COHORTS for seed in (0, 1) for c in CONDITIONS)]
        validate_tasks(tasks)
        with self.assertRaises(ValueError):
            validate_tasks(tasks[:-1])
        tasks[-1]['split'] = tasks[0]['split']
        with self.assertRaises(ValueError):
            validate_tasks(tasks)
