import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.run_fifo_ablation_miata import verify_service_bindings


class ServiceBindingTests(unittest.TestCase):
    def check(self, changed=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = SimpleNamespace(service_bindings=root/'bindings.json',
                endpoint_4b='http://127.0.0.1:8104/v1', endpoint_8b='http://127.0.0.1:20977/v1')
            args.service_bindings.write_text(json.dumps({s:dict(endpoint=f'http://127.0.0.1:{port}/v1',gpu=4)
                                                       for s,port in [('4',8104),('8',8108)]}))
            originals = {}
            for size in ('4','8'):
                record = dict(argv=['python','--model','same-weights-'+size,'--served-model-name','Qwen/Qwen3-'+size+'B',
                    '--dtype','bfloat16','--seed','42','--max-model-len','32768',
                    '--gpu-memory-utilization','0.85'], gpu=7)
                path = root/f'service-{size}b.json'
                path.write_text(json.dumps(record)); originals[size] = path.read_bytes()
            def verify(command, **kwargs):
                size = '4' if command[command.index('--model')+1].endswith('4B') else '8'
                record = json.loads(originals[size]); record['gpu'] = 4
                argv = record['argv'];argv[argv.index('--gpu-memory-utilization')+1] = '0.55'
                if changed: argv[argv.index('--dtype')+1] = 'float16'
                Path(command[command.index('--output')+1]).write_text(json.dumps(record))
            class Opener:
                def open(self,url,timeout):
                    size = '4' if ':8104' in url else '8'
                    return io.BytesIO(json.dumps(dict(data=[dict(id='Qwen/Qwen3-'+size+'B')])).encode())
            with patch('scripts.run_fifo_ablation_miata.subprocess.run',side_effect=verify), \
                 patch('urllib.request.build_opener',return_value=Opener()):
                if changed:
                    with self.assertRaisesRegex(ValueError,'would change --dtype'):
                        verify_service_bindings(args,root)
                else:
                    result = verify_service_bindings(args,root)
                    self.assertEqual(set(result),{'4','8'})
                    self.assertEqual(len(list((root/'service-migrations').glob('*/verified.json'))),1)
            for size in ('4','8'):
                self.assertEqual((root/f'service-{size}b.json').read_bytes(),originals[size])

    def test_relocation_is_journaled_and_original_records_are_preserved(self):
        self.check()

    def test_generation_setting_change_is_rejected(self):
        self.check(changed=True)
