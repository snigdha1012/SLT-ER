import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.run_agent_matrix import record_services


class GroupedGPU7Tests(unittest.TestCase):
    def test_both_conditions_have_exact_gpu7_grouped_protocol_without_side_effects(self):
        script=Path(__file__).resolve().parents[1]/'scripts/run_grouped_gpu7_8b.py'
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'batch'
            result=subprocess.run([sys.executable,str(script),'--dry-run','--output',str(output)],check=True,capture_output=True,text=True)
            plans=json.loads(result.stdout)['groups'];self.assertFalse(output.exists())
            self.assertEqual([x['group'] for x in plans],['mixed','prefix-25'])
            for job in plans:
                matrix=job['matrix'];config=matrix['configurations'][0];cmd=config['command']
                self.assertEqual(config['configuration'],'s8-l8-t8')
                self.assertEqual(len(matrix['configurations']),1)
                self.assertTrue(cmd[cmd.index('--split')+1].endswith('train1000-holdout1400-grouped-seed42.json'))
                self.assertEqual(cmd[cmd.index('--max-skills')+1],'60')
                self.assertIn('--no-skill-snapshots',cmd);self.assertIn('--no-thinking',cmd)
                self.assertNotIn('--limit',cmd)
                for role in ['', 'listener-', 'teacher-']:
                    self.assertEqual(cmd[cmd.index('--'+role+'model')+1],'Qwen/Qwen3-8B')
                    self.assertEqual(cmd[cmd.index('--'+role+'endpoint')+1],'http://127.0.0.1:20977/v1')
                if job['group']=='mixed':self.assertNotIn('--listener-prefix',cmd)
                else:self.assertEqual(cmd[cmd.index('--listener-prefix')+1],'25')

    def test_service_verification_uses_only_required_model(self):
        args=SimpleNamespace(endpoint_4b='http://unused/v1',gpu_4b=6,
                             endpoint_8b='http://127.0.0.1:20977/v1',gpu_8b=7)
        with tempfile.TemporaryDirectory() as d,patch('scripts.run_agent_matrix.subprocess.run') as run:
            records=record_services(args,Path(d),False,{'8'})
            self.assertEqual(set(records),{'8'});self.assertEqual(run.call_count,1)
            command=run.call_args.args[0]
            self.assertEqual(command[command.index('--gpu')+1],'7')
            self.assertEqual(command[command.index('--model')+1],'Qwen/Qwen3-8B')
