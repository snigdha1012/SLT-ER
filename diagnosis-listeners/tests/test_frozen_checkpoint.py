import json
from pathlib import Path
import tempfile
import unittest

from diagnosis_listeners.core import digest
from diagnosis_listeners.frozen_checkpoint import load_frozen_checkpoint


class FrozenCheckpointTests(unittest.TestCase):
    def source(self, directory):
        root=Path(directory);settings=dict(model='Qwen/Qwen3-4B',max_tokens=2048,max_steps=8,thinking=False,max_skills=40,seed=42)
        skills=[dict(disease_class='appendicitis',instruction='Check competing findings.')]
        manifest=dict(arguments=settings,expected_cases=100,split_sha256='split',archive_sha256='archive',
                      plan=[dict(partition='train')])
        for name,value in [('manifest.json',manifest),('complete.json',dict(processed_cases=100,final_skill_hash=digest(skills))),
                           ('audit.json',dict(passed=True,errors=[])),('final-skills.json',skills)]:
            (root/name).write_text(json.dumps(value))
        return root,settings,skills

    def test_two_inference_seeds_reuse_identical_frozen_library(self):
        with tempfile.TemporaryDirectory() as d:
            root,settings,expected=self.source(d)
            results=[]
            for seed in [0,1]:
                skills,source=load_frozen_checkpoint(root,'split','archive',dict(settings,seed=seed))
                self.assertEqual(skills,expected);self.assertEqual(source['training_seed'],42)
                results.append(source['skill_hash'])
            self.assertEqual(results[0],results[1])

    def test_rejects_changed_source_dataset_generation_or_incomplete_training(self):
        with tempfile.TemporaryDirectory() as d:
            root,settings,_=self.source(d)
            for changed in [dict(settings,model='Qwen/Qwen3-8B'),dict(settings,thinking=True)]:
                with self.assertRaisesRegex(ValueError,'would change'):
                    load_frozen_checkpoint(root,'split','archive',changed)
            with self.assertRaisesRegex(ValueError,'dataset and split'):
                load_frozen_checkpoint(root,'other','archive',settings)
            (root/'final-skills.json').write_text('[]')
            with self.assertRaisesRegex(ValueError,'skills changed'):
                load_frozen_checkpoint(root,'split','archive',settings)
            self.source(d);(root/'audit.json').write_text(json.dumps(dict(passed=False,errors=['failed'])))
            with self.assertRaisesRegex(ValueError,'completed and audited'):
                load_frozen_checkpoint(root,'split','archive',settings)


if __name__=='__main__':unittest.main()
