import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SamePrefixLauncherTests(unittest.TestCase):
    def test_all_48_commands_have_isolated_outputs_and_correct_prefix(self):
        script=Path(__file__).resolve().parents[1]/'scripts/run_same_prefix_miata.py'
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'batch'
            result=subprocess.run([sys.executable,str(script),'--dry-run','--all','--output',str(output)],check=True,capture_output=True,text=True)
            plan=json.loads(result.stdout)
            self.assertFalse(output.exists())
            outputs=[]
            self.assertEqual([x['prefix'] for x in plan['experiments']],[25,50,75])
            for exp in plan['experiments']:
                self.assertEqual(len(exp['matrix']['configurations']),16)
                for config in exp['matrix']['configurations']:
                    command=config['command']
                    self.assertEqual(int(command[command.index('--listener-prefix')+1]),exp['prefix'])
                    self.assertEqual(command[command.index('--evaluation-listeners')+1],'none')
                    outputs.append(command[command.index('--output')+1])
            self.assertEqual(len(set(outputs)),48)

    def test_selected_config_and_prefixes_are_forwarded(self):
        script=Path(__file__).resolve().parents[1]/'scripts/run_same_prefix_miata.py'
        result=subprocess.run([sys.executable,str(script),'--dry-run','--prefixes','50','--configs','s8-l8-t8-r4'],check=True,capture_output=True,text=True)
        plan=json.loads(result.stdout)
        self.assertEqual(len(plan['experiments']),1)
        configs=plan['experiments'][0]['matrix']['configurations']
        self.assertEqual([x['configuration'] for x in configs],['s8-l8-t8-r4'])
