from pathlib import Path
import json
import tempfile
import unittest

from clinical_skill_loop.agent.skills import snapshot
from scripts.evaluation.collect_stronger_chole_gate import (
    CONDITIONS, COHORTS, SOURCE, VARIANTS, TARGET, remove_negative_rule, validate_variants, validate_tasks)

RAW = (b'frontmatter\n#### Imaging Decision Rule (Apply BEFORE finalizing diagnosis REMOVE\n'
       b'- **US shows at least one inflammatory finding** KEEP-POSITIVE\n'
       b'**Why this matters:** REMOVE\n#### Diagnostic Criteria KEEP-CRITERIA\n'
       b'Note: Meeting categories A and B without category C REMOVE\n'
       b'Additionally, if the only imaging finding KEEP-EXCEPTION\n'
       b'- Do not diagnose acute cholecystitis on pain, risk factors, and labs alone without supporting imaging findings.\n'
       b'- A single US finding KEEP-LIMIT\ntail\n')


class StrongerCholeGateTests(unittest.TestCase):
    def test_exact_removal_preserves_other_guidance_and_rejects_ambiguity(self):
        changed, spans = remove_negative_rule(RAW)
        self.assertEqual(len(spans), 4)
        self.assertNotIn(b'REMOVE', changed)
        for text in (b'KEEP-POSITIVE', b'KEEP-CRITERIA', b'KEEP-EXCEPTION', b'KEEP-LIMIT', b'tail'):
            self.assertIn(text, changed)
        with self.assertRaises(ValueError):
            remove_negative_rule(RAW + b'**Why this matters:**')
        with self.assertRaises(ValueError):
            remove_negative_rule(RAW.replace(b'#### Diagnostic Criteria', b'missing'))

    def test_rehashed_undeclared_target_change_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            files = root / 'files'
            (files / TARGET).parent.mkdir(parents=True)
            (files / TARGET).write_bytes(RAW)
            (files / 'other').mkdir()
            (files / 'other/SKILL.md').write_text('unrelated')
            source = snapshot(files, root / SOURCE)
            changed, spans = remove_negative_rule(RAW)
            record = dict(source_path=SOURCE, source_snapshot=source, target=TARGET,
                          removed_spans=spans, conditions={})
            for condition in CONDITIONS:
                if condition == 'delete-negative-rule':
                    (files / TARGET).write_bytes(changed)
                if condition == 'delete-document':
                    (files / TARGET).unlink()
                record['conditions'][condition] = snapshot(files, root / VARIANTS / condition)
            validate_variants(root, record)
            variant = root / VARIANTS / 'delete-negative-rule'
            (variant / 'skills' / TARGET).write_bytes(changed + b'UNDECLARED')
            rehashed = snapshot(variant / 'skills', root / 'rehashed')
            (variant / 'manifest.json').write_text(json.dumps(rehashed))
            record['conditions']['delete-negative-rule'] = rehashed
            with self.assertRaises(ValueError):
                validate_variants(root, record)

    def test_complete_rotating_task_assignment(self):
        tasks = [dict(cohort=c, seed=s, condition=k, gpu=(i % 3 + i // 3) % 3,
                      name=f'run-{i}', config=COHORTS[c][0], split=COHORTS[c][1])
                 for i, (c, s, k) in enumerate((c, s, k) for c in COHORTS
                                               for s in (0, 1) for k in CONDITIONS)]
        validate_tasks(tasks)
        with self.assertRaises(ValueError):
            validate_tasks(tasks[:-1])
        tasks[-1]['gpu'] = (tasks[-1]['gpu'] + 1) % 3
        with self.assertRaises(ValueError):
            validate_tasks(tasks)
