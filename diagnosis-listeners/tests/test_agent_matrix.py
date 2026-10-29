from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from diagnosis_listeners.client import Client
from diagnosis_listeners.roles import configure_roles
from scripts.run_agent_matrix import configurations, DEFAULTS, command_for


class AgentMatrixTests(unittest.TestCase):
    def test_all_role_combinations_and_presets_have_separate_commands(self):
        configs=configurations()
        self.assertEqual(len(configs),8);self.assertEqual(len(DEFAULTS),5)
        self.assertTrue(set(DEFAULTS)<=set(configs))
        args=SimpleNamespace(clinical_repo=Path('/repo'),archive=Path('/archive.zip'),split=Path('/pilot.json'),
            window_size=2,case_workers=2,seed=42,endpoint_4b='http://127.0.0.1:20977/v1',endpoint_8b='http://127.0.0.1:8108/v1',limit=None)
        for name,config in configs.items():
            cmd=command_for(name,config,args,Path('/runs')/name/'experiment',{'4':Path('/4.json'),'8':Path('/8.json')},4)
            for role,size in config.items():
                prefix='' if role=='speaker' else role+'-'
                self.assertEqual(cmd[cmd.index('--'+prefix+'model')+1],f'Qwen/Qwen3-{size}B')
                self.assertEqual(cmd[cmd.index('--'+prefix+'endpoint')+1],args.endpoint_4b if size=='4' else args.endpoint_8b)
            self.assertEqual(cmd[cmd.index('--case-scope')+1],'split')
            self.assertEqual(cmd[cmd.index('--evaluation-listeners')+1],'none')
            self.assertNotIn('--limit',cmd)
            self.assertIn(name,cmd[cmd.index('--output')+1])
            self.assertEqual(cmd[cmd.index('--max-skills')+1], '120')
            self.assertFalse(any('reflection' in arg for arg in cmd))
            self.assertIn('--thinking',cmd)
            self.assertEqual(cmd[cmd.index('--max-tokens')+1], '2048')
        args.max_skills=24
        cmd=command_for(name,config,args,Path('/rules24/experiment'),
                        {'4':Path('/4.json'),'8':Path('/8.json')},4)
        self.assertEqual(cmd[cmd.index('--max-skills')+1], '24')
        args.thinking=False
        cmd=command_for(name,config,args,Path('/off/experiment'),{'4':Path('/4.json'),'8':Path('/8.json')},4)
        self.assertIn('--no-thinking',cmd)
        self.assertNotIn('--thinking',cmd)

    def test_dry_run_prints_plan_without_creating_outputs_or_contacting_servers(self):
        script=Path(__file__).resolve().parents[1]/'scripts/run_agent_matrix.py'
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'matrix'
            result=subprocess.run([sys.executable,str(script),'--dry-run','--all','--output',str(output)],
                                  check=True,capture_output=True,text=True)
            plan=json.loads(result.stdout)
            self.assertEqual(len(plan['configurations']),8)
            self.assertFalse(output.exists())
            self.assertEqual(len({x['command'][x['command'].index('--output')+1] for x in plan['configurations']}),8)

    def test_shared_endpoint_limit_applies_across_independent_role_clients(self):
        gate=threading.BoundedSemaphore(2);lock=threading.Lock();active=peak=0
        class Opener:
            def open(self,request,timeout):
                nonlocal active,peak
                with lock:active+=1;peak=max(peak,active)
                time.sleep(.01)
                with lock:active-=1
                return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content='done'))])).encode())
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.client.build_opener',return_value=Opener()):
            clients=[Client('http://127.0.0.1:20977/v1','4B',Path(d)/role,max_inflight=2,endpoint_gate=gate)
                     for role in ['speaker','listener','student']]
            with ThreadPoolExecutor(max_workers=9) as pool:
                list(pool.map(lambda i:clients[i%3].chat([dict(role='user',content=str(i))]),range(18)))
            self.assertEqual(peak,2)
            self.assertEqual(sum(c.sequence for c in clients),18)

    def test_partial_role_configuration_is_rejected(self):
        args=SimpleNamespace(model='4B',endpoint='http://127.0.0.1:20977/v1',max_inflight=4,
            teacher_model='8B',teacher_endpoint='http://127.0.0.1:8108/v1',
            listener_model='8B',listener_endpoint=None,listener_serving_record=None)
        with self.assertRaisesRegex(ValueError,'provided together'):configure_roles(args,{})


if __name__=='__main__':unittest.main()
