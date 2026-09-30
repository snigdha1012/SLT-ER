import json
from pathlib import Path
import tempfile
import unittest
from clinical_skill_loop.agent.skills import snapshot
from scripts.evaluation.collect_appendix_capacity import (
    SOURCE, DONOR, VARIANTS, TARGET, DISPLACED, CONDITIONS, validate_variants)


class AppendixCapacityTests(unittest.TestCase):
    def test_exact_restore_and_swap_and_rehashed_undeclared_change(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); files=root/'files'
            def put(name, value):
                p=files/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value)
            put(DISPLACED,'replacement');put('other/SKILL.md','unchanged')
            source=snapshot(files,root/SOURCE)
            put(TARGET,'original appendix')
            donor=snapshot(files,root/DONOR)
            (files/TARGET).unlink()
            record=dict(source_path=SOURCE,donor_path=DONOR,source_snapshot=source,
                        donor_snapshot=donor,conditions={})
            for condition in CONDITIONS:
                if condition!='intact':put(TARGET,'original appendix')
                if condition=='swap-12':(files/DISPLACED).unlink()
                record['conditions'][condition]=snapshot(files,root/VARIANTS/condition)
            validate_variants(root,record)
            bad=root/VARIANTS/'swap-12'
            (bad/'skills/other/SKILL.md').write_text('silently edited')
            changed=snapshot(bad/'skills',root/'rehashed')
            (bad/'manifest.json').write_text(json.dumps(changed))
            record['conditions']['swap-12']=changed
            with self.assertRaises(ValueError):validate_variants(root,record)
