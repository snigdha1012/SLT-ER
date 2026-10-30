from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from diagnosis_listeners.core import digest
from diagnosis_listeners.skill_snapshots import load_snapshot, save_snapshot


class SkillSnapshotTests(unittest.TestCase):
    def test_concurrent_cases_share_one_immutable_version(self):
        skills=[dict(disease_class='appendicitis',instruction='Example rule')]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def save(i):
                folder=root/'cases'/str(i)
                save_snapshot(folder,'before',skills,root,False)
                save_snapshot(folder,'after',skills,root,False)
                self.assertEqual(load_snapshot(folder,'after',root,digest(skills),False),skills)
            with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(save,range(32)))
            self.assertEqual(len(list((root/'skill-versions').iterdir())),1)
            self.assertEqual(list(root.rglob('skills-before.json')),[])
            self.assertEqual(list(root.rglob('skills-after.json')),[])
            version=root/'skill-versions'/f'{digest(skills)}.json'
            version.write_text('[]')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                load_snapshot(root/'cases/0','after',root,digest(skills),False)
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                save_snapshot(root/'cases/1','before',skills,root,False)

    def test_default_mode_retains_readable_snapshots(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);folder=root/'cases/0'
            for phase in ['before','after']:
                save_snapshot(folder,phase,[],root)
                self.assertEqual(load_snapshot(folder,phase,root,digest([])),[])
                self.assertTrue((folder/f'skills-{phase}.json').exists())
            self.assertFalse((root/'skill-versions').exists())

    def test_matrix_cli_forwards_snapshot_toggle_without_starting_runs(self):
        script=Path(__file__).resolve().parents[1]/'scripts/run_agent_matrix.py'
        for option in ['--skill-snapshots','--no-skill-snapshots']:
            with self.subTest(option=option),tempfile.TemporaryDirectory() as d:
                output=Path(d)/'batch'
                p=subprocess.run([sys.executable,str(script),'--configs','s4-l4-t8',option,
                    '--dry-run','--output',str(output)],check=True,capture_output=True,text=True)
                cmd=json.loads(p.stdout)['configurations'][0]['command']
                self.assertIn(option,cmd);self.assertFalse(output.exists())
