import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from diagnosis_listeners.full_dataset import main


class SeedPhaseTests(unittest.TestCase):
    def test_train_once_then_evaluate_frozen_library_twice_without_learning(self):
        from clinical_skill_loop.data.archive import sha256_file
        calls=[]
        class Tools:
            def __init__(self, observations):pass
            def physical_examination(self):return 'abdominal pain'
        class Opener:
            def open(self, request, timeout):
                payload=json.loads(request.data)
                if request.full_url.endswith('/tokenize'):
                    return io.BytesIO(json.dumps(dict(count=1000,max_model_len=32768)).encode())
                calls.append(payload)
                messages=payload['messages'];system=messages[0]['content']
                if system.startswith('You are the diagnostic teacher'):
                    if len(messages)==2:content=dict(advice='Check the evidence and uncertainty.')
                    else:
                        context=json.loads(messages[1]['content']);rules=[]
                        for c in context['cases']:
                            e=next(e for e in context['evidence'] if e['case']==c['case'])
                            rules.append(dict(disease_class=c['gold_label'],instruction='Check competing findings.',
                                applicability='When observed findings have competing possible explanations.',
                                evidence_strength='uncertainty',relations=[],rationale='Findings need context.',evidence_ids=[e['id']]))
                        content=dict(rules=rules)
                elif payload.get('tool_choice')=='required':
                    message=dict(content='',tool_calls=[dict(id='call',function=dict(name='physical_examination',arguments='{}'))])
                    return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='tool_calls',message=message)])).encode())
                else:
                    self_outer.assertNotIn('gold_label',messages[1]['content'])
                    content=dict(disease_class='appendicitis',diagnosis='appendicitis',supporting_evidence=[
                        dict(evidence_id='E0000',quote='abdominal pain',interpretation='Finding')])
                return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(content)))])).encode())
        self_outer=self
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);archive=root/'archive';archive.write_bytes(b'synthetic')
            labels=['appendicitis','cholecystitis','pancreatitis','diverticulitis','appendicitis','pancreatitis']
            index=[SimpleNamespace(admission_id=str(i),patient_id=str(i),pathology=l) for i,l in enumerate(labels)]
            split=dict(archive_sha256=sha256_file(archive),train=[dict(admission_id=str(i),pathology=labels[i]) for i in range(4)],
                       holdout=[dict(admission_id=str(i),pathology=labels[i]) for i in range(4,6)])
            (root/'split.json').write_text(json.dumps(split))
            for size,port in [('4',8104),('8',8108)]:
                (root/f'{size}.json').write_text(json.dumps(dict(model=f'Qwen/Qwen3-{size}B',endpoint=f'http://127.0.0.1:{port}/v1')))
            repo=Path(__file__).resolve().parents[2]
            common=['phase-test','--clinical-repo',str(repo),'--archive',str(archive),'--split',str(root/'split.json'),
                '--model','Qwen/Qwen3-4B','--endpoint','http://127.0.0.1:8104/v1','--serving-record',str(root/'4.json'),
                '--teacher-model','Qwen/Qwen3-8B','--teacher-endpoint','http://127.0.0.1:8108/v1',
                '--teacher-serving-record',str(root/'8.json'),'--max-skills','40','--no-thinking','--no-skill-snapshots']
            fake_archive=SimpleNamespace(index=lambda:index)
            repository=SimpleNamespace(get=lambda admission:SimpleNamespace(history='abdominal pain'))
            with patch('clinical_skill_loop.data.archive.CDMArchive',return_value=fake_archive), \
                 patch('clinical_skill_loop.agent.tools.ObservationRepository',return_value=repository), \
                 patch('clinical_skill_loop.agent.tools.ClinicalTools',Tools), \
                 patch('diagnosis_listeners.client.build_opener',return_value=Opener()), patch('sys.stdout',new_callable=io.StringIO):
                training=root/'training'
                with patch.object(sys,'argv',common+['--training-only','--seed','42','--output',str(training)]):main()
                self.assertTrue(json.loads((training/'audit.json').read_text())['passed'])
                hashes=[];seeds=[]
                for seed in [0,1]:
                    before=len(calls);output=root/f'eval-{seed}'
                    with patch.object(sys,'argv',common+['--frozen-from',str(training),'--seed',str(seed),'--output',str(output)]):main()
                    self.assertTrue(json.loads((output/'audit.json').read_text())['passed'])
                    self.assertEqual(len(calls)-before,10)
                    self.assertTrue(all('MAIN diagnostic agent' in c['messages'][0]['content'] for c in calls[before:]))
                    self.assertFalse((output/'windows').exists())
                    self.assertEqual(json.loads((output/'progress.json').read_text())['teacher_requests'],0)
                    hashes.append(json.loads((output/'complete.json').read_text())['final_skill_hash'])
                    seeds.append(json.loads((output/'cases/00004/main-agent/result.json').read_text())['seed'])
                self.assertEqual(hashes[0],hashes[1]);self.assertEqual(seeds,[4000,4001])
