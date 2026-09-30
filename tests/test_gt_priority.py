from pathlib import Path
import json
import tempfile
import unittest

from clinical_skill_loop.agent.skills import snapshot
from scripts.evaluation.collect_gt_priority import (
    CONDITIONS, COHORTS, SOURCE, VARIANTS, TARGET, remove_priority, validate_variants, validate_tasks)

PHRASE_A = b' and takes precedence over pancreatitis diagnosis even with elevated transaminases'
PHRASE_B = b' This diagnosis takes precedence over pancreatitis, even in the presence of elevated transaminases, because the obstructive mechanism is direct and definitive.'
RAW = b'frontmatter KEEP-DESCRIPTION' + PHRASE_A + b'.\nKEEP-BODY\n' + PHRASE_B + b'\nKEEP-TAIL'


class GtPriorityTests(unittest.TestCase):
    def test_exact_removal_preserves_other_guidance_and_rejects_ambiguity(self):
        changed, spans = remove_priority(RAW)
        self.assertEqual(len(spans), 2)
        self.assertEqual(changed, b'frontmatter KEEP-DESCRIPTION.\nKEEP-BODY\n\nKEEP-TAIL')
        with self.assertRaises(ValueError):
            remove_priority(RAW + PHRASE_A)
        with self.assertRaises(ValueError):
            remove_priority(RAW.replace(PHRASE_B, b'missing'))

    def test_rehashed_undeclared_target_change_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            files = root / 'files'
            (files / TARGET).parent.mkdir(parents=True)
            (files / TARGET).write_bytes(RAW)
            (files / 'other').mkdir()
            (files / 'other/SKILL.md').write_text('unrelated')
            source = snapshot(files, root / SOURCE)
            changed, spans = remove_priority(RAW)
            record = dict(source_path=SOURCE, source_snapshot=source, target=TARGET,
                          removed_spans=spans, conditions={})
            for condition in CONDITIONS:
                if condition == 'delete-priority':
                    (files / TARGET).write_bytes(changed)
                if condition == 'delete-document':
                    (files / TARGET).unlink()
                record['conditions'][condition] = snapshot(files, root / VARIANTS / condition)
            validate_variants(root, record)
            variant = root / VARIANTS / 'delete-priority'
            (variant / 'skills' / TARGET).write_bytes(changed + b'UNDECLARED')
            rehashed = snapshot(variant / 'skills', root / 'rehashed')
            (variant / 'manifest.json').write_text(json.dumps(rehashed))
            record['conditions']['delete-priority'] = rehashed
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
