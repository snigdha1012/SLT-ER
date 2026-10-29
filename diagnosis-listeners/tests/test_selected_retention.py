import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SelectedRetentionTests(unittest.TestCase):
    def test_exact_eight_selected_conditions_have_120_cap_and_isolated_outputs(self):
        expected={('mixed','s8-l8-t8'),('mixed','s8-l4-t8'),('mixed','s8-l8-t4'),
                  ('prefix-25','s8-l8-t4'),('prefix-25','s8-l8-t8'),
                  ('prefix-50','s8-l4-t4'),('prefix-50','s8-l4-t8'),
                  ('prefix-75','s8-l8-t8'),('prefix-75','s8-l8-t8')}
        script=Path(__file__).resolve().parents[1]/'scripts/run_selected_retention_miata.py'
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'batch'
            p=subprocess.run([sys.executable,str(script),'--dry-run','--output',str(output)],check=True,capture_output=True,text=True)
            plan=json.loads(p.stdout); actual=set(); outputs=[]
            self.assertFalse(output.exists())
            for group in plan['groups']:
                for config in group['matrix']['configurations']:
                    cmd=config['command'];actual.add((group['group'],config['configuration']))
                    self.assertEqual(cmd[cmd.index('--max-skills')+1],'120')
                    self.assertEqual(cmd[cmd.index('--evaluation-listeners')+1],'none')
                    self.assertIn('--thinking',cmd)
                    self.assertFalse(any('reflection' in arg for arg in cmd))
                    if group['prefix'] is None:self.assertNotIn('--listener-prefix',cmd)
                    else:self.assertEqual(int(cmd[cmd.index('--listener-prefix')+1]),group['prefix'])
                    outputs.append(cmd[cmd.index('--output')+1])
            self.assertEqual(actual,expected);self.assertEqual(len(set(outputs)),8)
