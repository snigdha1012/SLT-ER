import json
from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.agent.skills import snapshot
from scripts.evaluation.collect_early_imaging_intervention import validate_variants, validate_tasks


class EarlyImagingInterventionTests(unittest.TestCase):
    def test_deletion_rejects_even_rehashed_unrelated_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = root / 'original'
            for name in ('classic-imaging-interpretation', 'other'):
                p = files / name / 'SKILL.md'
                p.parent.mkdir(parents=True)
                p.write_text(name)
            source_path = 'results/skills/self-update-correctness-only-r02/v20'
            source = snapshot(files, root / source_path)
            out = root / 'results/skills/interventions/early-imaging'
            intact = snapshot(files, out / 'intact')
            (files / 'classic-imaging-interpretation/SKILL.md').unlink()
            deleted = snapshot(files, out / 'delete-imaging')
            record = dict(source_path=source_path, source_snapshot=source,
                          deleted_skill='classic-imaging-interpretation',
                          conditions={'intact': intact, 'delete-imaging': deleted})
            validate_variants(root, record)
            (out / 'delete-imaging/skills/other/SKILL.md').write_text('changed')
            with self.assertRaises(ValueError):
                validate_variants(root, record)
            changed = snapshot(out / 'delete-imaging/skills', root / 'rehashed')
            (out / 'delete-imaging/manifest.json').write_text(json.dumps(changed))
            record['conditions']['delete-imaging'] = changed
            with self.assertRaises(ValueError):
                validate_variants(root, record)

    def test_fixed_tasks_need_both_fresh_pairs(self):
        tasks = [dict(condition=c, seed=seed, gpu=i % 3, port=8000+i % 3, name=f'run-{i}')
                 for i, (seed, c) in enumerate((seed, c) for seed in (0, 1)
                                                for c in ('intact', 'delete-imaging'))]
        validate_tasks(tasks)
        with self.assertRaises(ValueError):
            validate_tasks(tasks[:3])
        tasks[3]['name'] = tasks[0]['name']
        with self.assertRaises(ValueError):
            validate_tasks(tasks)
