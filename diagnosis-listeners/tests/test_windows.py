import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import URLError

from diagnosis_listeners.client import Client
from diagnosis_listeners.roles import configure_roles, create_clients
from diagnosis_listeners.core import digest
from diagnosis_listeners.full_dataset import resolve_case
from diagnosis_listeners.full_dataset_audit import audit
from diagnosis_listeners.reporting import fraction_report
from diagnosis_listeners.windows import (training_windows, validate_proposal, reflect_window,
    student_response_format, audit_window, window_payload)


class Tools:
    def __init__(self, observations): pass
    def physical_examination(self): return 'abdominal pain'


class WindowTests(unittest.TestCase):
    def test_transport_failure_is_not_silently_committed_as_skipped_update(self):
        payload=dict(cases=[dict(case='00000',gold_label='appendicitis')],
            evidence=[dict(id='C00000:S:E0000',gold_label='appendicitis')],previous_skills=[])
        class Teacher:
            def chat(self,*a,**k):return dict(content=json.dumps(dict(advice='Review evidence.')))
        class Student:
            def chat(self,*a,**k):raise URLError('Inference service unavailable')
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            args=SimpleNamespace(output=Path(d),seed=42,max_skills=12,window_context_chars=100000,reflection_max_tokens=2048)
            folder=Path(d)/'window'
            with self.assertRaises(URLError):
                reflect_window(Student(),Teacher(),[dict(case='00000')],[],folder,args)
            self.assertFalse((folder/'result.json').exists())
            self.assertFalse((folder/'skills-after.json').exists())

    def test_student_repairs_class_placeholder_and_bad_json_in_one_session(self):
        payload=dict(cases=[dict(case='00000',gold_label='cholecystitis')],
            evidence=[dict(id='C00000:S:E0000',gold_label='cholecystitis')],previous_skills=[])
        valid=dict(advice_assessment='Accept the advice to consider competing explanations.',rules=[
            dict(disease_class='cholecystitis',instruction='Check alternative explanations for nonspecific findings.',
                 evidence_ids=['C00000:S:E0000'],rationale='Nonspecific findings need differential checks.')])
        invalid=copy.deepcopy(valid)
        invalid['rules'][0]['disease_class']='appendicitis/cholecystitis/diverticulitis/pancreatitis'
        class Teacher:
            calls=0
            def chat(self,*args,**kwargs):
                self.calls+=1
                return dict(content=json.dumps(dict(advice='Check alternative explanations.')))
        class Student:
            def __init__(self):self.messages=[]
            def chat(self,messages,**kwargs):
                self.messages.append(copy.deepcopy(messages))
                return dict(content=[json.dumps(invalid),'not JSON',json.dumps(valid)][len(self.messages)-1])
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            args=SimpleNamespace(output=Path(d),seed=42,max_skills=12,window_context_chars=100000,reflection_max_tokens=2048)
            teacher=Teacher();student=Student();folder=Path(d)/'window'
            result=reflect_window(student,teacher,[dict(case='00000')],[],folder,args)
            self.assertEqual(teacher.calls,1)
            self.assertEqual(result['student_format_repairs'],2)
            self.assertEqual(result['rules'][0]['disease_class'],'cholecystitis')
            self.assertEqual([len(m) for m in student.messages],[2,4,6])
            self.assertNotIn('appendicitis/cholecystitis/diverticulitis/pancreatitis',student.messages[0][0]['content'])
            self.assertIn('"disease_class": "cholecystitis"',student.messages[0][0]['content'])
            correction=json.loads(student.messages[1][-1]['content'])
            self.assertEqual(correction['allowed_disease_classes'],['cholecystitis'])
            self.assertEqual(correction['evidence_ids_by_class'],{'cholecystitis':['C00000:S:E0000']})
            self.assertTrue((folder/'student-attempt-00.json').exists())
            self.assertTrue((folder/'student-attempt-01.json').exists())
            self.assertEqual(json.loads((folder/'student-submission.json').read_text()),valid)

    def test_independent_models_route_all_four_roles_and_pass_audit(self):
        self.test_routing_windows_gold_freezing_resume_and_audit(independent=True)

    def test_routing_windows_gold_freezing_resume_and_audit(self, independent=False, fixed_prefix=None):
        calls=[]; lock=threading.Lock()
        class Opener:
            def open(self, request, timeout):
                payload=json.loads(request.data)
                if request.full_url.endswith('/tokenize'):
                    return io.BytesIO(json.dumps(dict(count=1000,max_model_len=32768)).encode())
                messages=payload['messages']; system=messages[0]['content']
                with lock: calls.append((request.full_url,copy.deepcopy(payload)))
                if 'You are the diagnostic teacher' in system:
                    self_check=json.loads(messages[1]['content'])
                    assert all('gold_label' in c for c in self_check['cases'])
                    content=dict(advice='Check competing diagnoses and uncertainty across all cases.')
                elif 'You are the student reflecting' in system:
                    context=json.loads(messages[1]['content'])
                    rules=[]
                    for c in context['cases']:
                        e=next(e for e in context['evidence'] if e['case']==c['case'])
                        rules.append(dict(disease_class=c['gold_label'],instruction='Check the differential.',
                                          rationale='Pain is nonspecific.',evidence_ids=[e['id']]))
                    content=dict(advice_assessment='Accept the advice because the observation is nonspecific.',rules=rules)
                elif payload.get('tool_choice')=='required':
                    reply=dict(content='',tool_calls=[dict(id='call',function=dict(name='physical_examination',arguments='{}'))])
                    return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='tool_calls',message=reply)])).encode())
                else:
                    assert 'gold_label' not in messages[1]['content']
                    content=dict(disease_class='appendicitis',diagnosis='appendicitis',supporting_evidence=[
                        dict(evidence_id='E0000',quote='abdominal pain',interpretation='Finding')])
                return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(content)))])).encode())
        with tempfile.TemporaryDirectory() as d, patch('diagnosis_listeners.client.build_opener',return_value=Opener()):
            root=Path(d)
            args=SimpleNamespace(output=root,seed=42,max_steps=8,max_skills=3,window_size=2,
                listener_workers=3,case_workers=2,max_inflight=8,window_context_chars=100000,reflection_max_tokens=2048,
                listener_prefix=fixed_prefix)
            student=Client('http://127.0.0.1:8107/v1','Qwen/Qwen3-4B',root,max_inflight=8)
            teacher=Client('http://127.0.0.1:8108/v1','Qwen/Qwen3-8B',root/'teacher')
            role_manifest=None
            if independent:
                for size,port in [('4',8107),('8',8108)]:
                    (root/f'{size}.json').write_text(json.dumps(dict(model=f'Qwen/Qwen3-{size}B',endpoint=f'http://127.0.0.1:{port}/v1')))
                args.model='Qwen/Qwen3-8B';args.endpoint='http://127.0.0.1:8108/v1';args.serving_record=root/'8.json'
                args.teacher_model='Qwen/Qwen3-4B';args.teacher_endpoint='http://127.0.0.1:8107/v1'
                args.listener_model='Qwen/Qwen3-4B';args.listener_endpoint='http://127.0.0.1:8107/v1';args.listener_serving_record=root/'4.json'
                args.reflection_model='Qwen/Qwen3-8B';args.reflection_endpoint='http://127.0.0.1:8108/v1';args.reflection_serving_record=root/'8.json'
                args.teacher_max_tokens=2048;args.max_tokens=1024;args.resume=False;args.execution_segment='sequential-original'
                role_manifest={};configure_roles(args,role_manifest);student,teacher=create_clients(args,role_manifest)
            labels=['appendicitis','cholecystitis','pancreatitis','diverticulitis']
            plan=[dict(case=f'{i:05d}',admission_id=str(i),gold=label,partition='train' if i<3 else 'holdout')
                  for i,label in enumerate(labels)]
            repository=SimpleNamespace(get=lambda admission:SimpleNamespace(history='abdominal pain'))
            records=[]; skills=[]
            for results, skills in training_windows(plan[:3],student,teacher,repository,[dict(type='function')],Tools,[],args):
                records.extend(r[0] for r in results)
            self.assertEqual(len(skills),3)
            self.assertEqual([r['skill_update']['status'] for r in records],['deferred','published','published'])
            self.assertEqual(records[0]['skill_hash_before'],records[1]['skill_hash_before'])
            self.assertNotEqual(records[1]['skill_hash_before'],records[2]['skill_hash_before'])
            # Simulate interruption after skills-after was projected but before record.json.
            boundary=root/'cases/00001/record.json'
            partial=json.loads(boundary.read_text())
            partial['skill_update']=dict(status='deferred',reason='Reflection at training window boundary')
            partial['skill_hash_after']=partial['skill_hash_before']
            boundary.write_text(json.dumps(partial))
            # Reusing the complete windows performs no diagnosis, teacher, or reflection requests.
            previous=len(calls)
            resumed=list(training_windows(plan[:3],student,teacher,repository,[dict(type='function')],Tools,[],args))
            self.assertEqual(len(calls),previous)
            self.assertEqual(resumed[-1][1],skills)
            before_holdout=len(calls)
            holdout, frozen, _=resolve_case(plan[3],student,repository,[dict(type='function')],Tools,skills,args)
            self.assertEqual(len(calls)-before_holdout,5)
            self.assertTrue(all('MAIN diagnostic agent' in p['messages'][0]['content']
                                for url,p in calls[before_holdout:]))
            self.assertEqual([r['status'] for r in holdout['listeners']],['not_run']*3)
            self.assertEqual(holdout['consensus']['status'],'not_run')
            self.assertEqual(frozen,skills); self.assertEqual(holdout['skill_update']['status'],'disabled')
            records.append(holdout)
            if fixed_prefix is not None:
                for record in records:
                    self.assertEqual([r['requested_fraction'] for r in record['listeners']], [fixed_prefix/100]*3)
                    self.assertEqual(len({r['seed'] for r in record['listeners']}),3)
                    if record['partition']=='train':
                        folder=root/'cases'/record['case']
                        prefixes=[json.loads((folder/f'listener-{f}'/'prefix.json').read_text()) for f in (25,50,75)]
                        self.assertEqual(prefixes[0],prefixes[1]); self.assertEqual(prefixes[1],prefixes[2])
                        self.assertEqual(prefixes[0]['prefix_rounds'],fixed_prefix//25)
                payload=window_payload(plan[:2],root,[])
                self.assertTrue(all(l['fraction']==fixed_prefix for c in payload['cases'] for l in c['listeners']))
            teacher_calls=[p for url,p in calls if 'You are the diagnostic teacher' in p['messages'][0]['content']]
            reflection_calls=[p for url,p in calls if 'You are the student reflecting' in p['messages'][0]['content']]
            self.assertEqual(len(teacher_calls),2); self.assertEqual(len(reflection_calls),2)
            self.assertTrue(all(p['model']==('Qwen/Qwen3-4B' if independent else 'Qwen/Qwen3-8B') and not p.get('tools') for p in teacher_calls))
            self.assertTrue(all(p['model']==('Qwen/Qwen3-8B' if independent else 'Qwen/Qwen3-4B') and p['max_tokens']==2048 for p in reflection_calls))
            if independent:
                for url,payload in calls:
                    system=payload['messages'][0]['content']
                    expected='Qwen/Qwen3-8B' if 'MAIN diagnostic agent' in system or 'You are the student reflecting' in system else 'Qwen/Qwen3-4B'
                    self.assertEqual(payload['model'],expected)
                    self.assertIn(':8108/' if expected.endswith('8B') else ':8107/',url)
            for request in reflection_calls:
                context=json.loads(request['messages'][1]['content'])
                self.assertEqual(request['response_format'],student_response_format(context))
            self.assertEqual([len(json.loads(p['messages'][1]['content'])['cases']) for p in teacher_calls],[2,1])
            split=dict(train=[dict(admission_id=str(i)) for i in range(3)],holdout=[dict(admission_id='3')])
            (root/'split.json').write_text(json.dumps(split))
            manifest=dict(arguments=dict(clinical_repo=d,archive='fake',split=str(root/'split.json'),max_inflight=8,case_workers=2),
                archive_sha256='hash',scope='preflight',plan=plan,max_skills=3,feedback='gold-supervised',window_size=2,
                model='Qwen/Qwen3-4B',evaluation_listeners='none',roles=dict(teacher=dict(model='Qwen/Qwen3-8B')),
                fractions=[25,50,75] if fixed_prefix is None else [fixed_prefix]*3)
            if independent:manifest.update(role_manifest,model='Qwen/Qwen3-8B')
            (root/'manifest.json').write_text(json.dumps(manifest))
            (root/'complete.json').write_text(json.dumps(dict(processed_cases=4,final_skill_hash=digest(skills))))
            summary=fraction_report(records,root,4,complete=True)
            self.assertEqual(summary['published_updates'],2)
            self.assertEqual(summary['published_skill_rules'],3)
            module=ModuleType('clinical_skill_loop.data.archive')
            module.sha256_file=lambda p:'hash'
            module.CDMArchive=lambda p:SimpleNamespace(index=lambda:[
                SimpleNamespace(admission_id=str(i),pathology=label) for i,label in enumerate(labels)])
            old_path=list(sys.path)
            try:
                with patch.dict(sys.modules,{'clinical_skill_loop.data.archive':module}):
                    audited=audit(root)
                    self.assertEqual(audited['errors'],[])
                    self.assertEqual(audited['scheduled_listeners'],9)
                    self.assertEqual(audited['listener_failures'],0)
                    path=root/'windows/00000/teacher-advice.json'
                    advice=json.loads(path.read_text());advice['context_hash']='tampered'
                    path.write_text(json.dumps(advice))
                    self.assertTrue(any('Teacher advice context mismatch' in e for e in audit(root)['errors']))
            finally: sys.path[:]=old_path

    def test_same_prefix_all_three_levels_preserve_isolation_freezing_resume_and_audit(self):
        for prefix in [25,50,75]:
            with self.subTest(prefix=prefix):
                self.test_routing_windows_gold_freezing_resume_and_audit(fixed_prefix=prefix)

    def test_student_validation_rejects_fabricated_ids_wrong_gold_and_unassessed_advice(self):
        payload=dict(cases=[dict(gold_label='pancreatitis')],evidence=[dict(id='C0:S:E0',gold_label='pancreatitis')])
        good=dict(advice_assessment='Accept because of the evidence.',rules=[dict(disease_class='pancreatitis',
            instruction='Verify findings.',rationale='Reason',evidence_ids=['C0:S:E0'])])
        self.assertEqual(validate_proposal(good,payload),good['rules'])
        for mode in ['id','class','assessment','too_many']:
            bad=copy.deepcopy(good)
            if mode=='id':bad['rules'][0]['evidence_ids']=['C9:S:E9']
            if mode=='class':bad['rules'][0]['disease_class']='appendicitis'
            if mode=='assessment':bad['advice_assessment']=''
            if mode=='too_many':bad['rules']*=5
            with self.subTest(mode=mode),self.assertRaises(ValueError):validate_proposal(bad,payload)

    def test_single_class_window_can_publish_multiple_evidence_linked_rules(self):
        payload=dict(cases=[dict(case='00002',gold_label='appendicitis'),dict(case='00003',gold_label='appendicitis')],
            evidence=[dict(id=f'C{case}:S:E0000',gold_label='appendicitis') for case in ['00002','00003']],
            previous_skills=[])
        proposal=dict(advice_assessment='Accept the different differential checks for the two cases.',rules=[
            dict(disease_class='appendicitis',instruction='Check competing explanations for focal findings.',
                 evidence_ids=['C00002:S:E0000'],rationale='Focal findings require a differential.'),
            dict(disease_class='appendicitis',instruction='Reassess uncertainty when observations are missing.',
                 evidence_ids=['C00003:S:E0000'],rationale='Missing observations do not exclude disease.')])
        class Teacher:
            def chat(self,*args,**kwargs):return dict(content=json.dumps(dict(advice='Use both differential checks.')))
        class Student:
            calls=0
            def chat(self,messages,**kwargs):
                self.calls+=1
                self.system=messages[0]['content']
                return dict(content=json.dumps(proposal))
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            args=SimpleNamespace(output=Path(d),seed=42,max_skills=12,window_context_chars=100000,reflection_max_tokens=2048)
            student=Student()
            result=reflect_window(student,Teacher(),[dict(case='00002'),dict(case='00003')],[],Path(d)/'window',args)
            self.assertEqual(result['status'],'published')
            self.assertEqual([r['disease_class'] for r in result['rules']],['appendicitis']*2)
            self.assertEqual(len(result['skills_after']),2)
            self.assertEqual(result['student_format_repairs'],0)
            self.assertEqual(student.calls,1)
            self.assertNotIn('at most one for each',student.system)

    def test_teacher_cannot_submit_skills(self):
        payload=dict(cases=[dict(case='00000',gold_label='appendicitis')],evidence=[],previous_skills=[])
        class Teacher:
            def chat(self,*a,**k):return dict(content=json.dumps(dict(advice='Advice',rules=[dict(instruction='Unauthorized')])))
        class Student:
            def chat(self,*a,**k):raise AssertionError('Student should not run after invalid teacher response')
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            args=SimpleNamespace(output=Path(d),seed=42,max_skills=12,window_context_chars=100000,reflection_max_tokens=2048)
            with self.assertRaisesRegex(ValueError,'without skill edits'):
                reflect_window(Student(),Teacher(),[dict(case='00000')],[],Path(d)/'window',args)
            self.assertFalse((Path(d)/'window/result.json').exists())

    def test_invalid_student_commits_skipped_update_and_resume_does_not_repeat_it(self):
        payload=dict(cases=[dict(case='00000',gold_label='appendicitis')],
            evidence=[dict(id='C00000:S:E0000',gold_label='appendicitis')],previous_skills=[])
        class Teacher:
            calls=0
            def chat(self,*a,**k):
                self.calls+=1
                return dict(content=json.dumps(dict(advice='Check uncertainty.')))
        class Student:
            good=False
            calls=0
            def chat(self,*a,**k):
                self.calls+=1
                rule=dict(disease_class='appendicitis',instruction='Check uncertainty.',rationale='Finding is nonspecific.',
                          evidence_ids=['C00000:S:E0000' if self.good else 'FAKE'])
                return dict(content=json.dumps(dict(advice_assessment='Accept based on observation.',rules=[rule])))
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            args=SimpleNamespace(output=Path(d),seed=42,max_skills=12,window_context_chars=100000,reflection_max_tokens=2048)
            teacher=Teacher();student=Student();folder=Path(d)/'window';items=[dict(case='00000')]
            result=reflect_window(student,teacher,items,[],folder,args)
            self.assertEqual(result['status'],'skipped')
            self.assertEqual(result['rules'],[])
            self.assertEqual(result['skills_after'],[])
            self.assertIn('unavailable evidence',result['error'])
            self.assertTrue((folder/'result.json').exists())
            self.assertEqual(student.calls,3)
            student.good=True
            result=reflect_window(student,teacher,items,[],folder,args)
            self.assertEqual(teacher.calls,1)
            self.assertEqual(result['status'],'skipped')
            self.assertEqual(student.calls,3)
            self.assertEqual(len(result['skills_after']),0)

    def test_wrong_gold_citations_skip_one_window_then_later_windows_continue(self):
        class Teacher:
            calls=0
            def chat(self,*a,**k):
                self.calls+=1
                return dict(content=json.dumps(dict(advice='Check the evidence for each gold diagnosis.')))
        class Student:
            def __init__(self):self.calls=0;self.reflections=0
            def chat(self,messages,**kwargs):
                self.calls+=1;system=messages[0]['content']
                if 'You are the student reflecting' in system:
                    self.reflections+=1
                    context=json.loads(messages[1]['content']);rules=[]
                    for case in context['cases']:
                        # Reproduce the real failure: a pancreatitis rule cites only the other class's case.
                        source='00003' if case['case']=='00002' else case['case']
                        e=next(e for e in context['evidence'] if e['case']==source)
                        rules.append(dict(disease_class=case['gold_label'],instruction='Check competing explanations.',
                                          rationale='Findings require context.',evidence_ids=[e['id']]))
                    return dict(content=json.dumps(dict(advice_assessment='Accept the evidence check.',rules=rules)))
                if kwargs.get('tool_choice')=='required':
                    return dict(content='',tool_calls=[dict(id='call',function=dict(name='physical_examination',arguments='{}'))])
                return dict(content=json.dumps(dict(disease_class='appendicitis',diagnosis='appendicitis',
                    supporting_evidence=[dict(evidence_id='E0000',quote='abdominal pain',interpretation='Finding')])))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=SimpleNamespace(output=root,seed=42,max_steps=8,max_skills=12,window_size=2,
                listener_workers=1,case_workers=2,max_inflight=8,window_context_chars=100000,reflection_max_tokens=2048)
            labels=['appendicitis','cholecystitis','pancreatitis','diverticulitis','appendicitis','cholecystitis']
            plan=[dict(case=f'{i:05d}',admission_id=str(i),gold=label,partition='train') for i,label in enumerate(labels)]
            repository=SimpleNamespace(get=lambda admission:SimpleNamespace(history='abdominal pain'))
            student=Student();teacher=Teacher();batches=list(training_windows(plan,student,teacher,repository,
                [dict(type='function')],Tools,[],args))
            records=[result[0] for batch,skills in batches for result in batch]
            self.assertEqual([r['skill_update']['status'] for r in records],
                             ['deferred','published','deferred','skipped','deferred','published'])
            before=batches[0][1];after=batches[1][1]
            self.assertEqual(before,after)
            self.assertEqual(records[4]['skill_hash_before'],digest(before))
            self.assertEqual(len(batches[2][1]),4)
            self.assertEqual(teacher.calls,3);self.assertEqual(student.reflections,5)
            summary=fraction_report(records,root,6,complete=True)
            self.assertEqual(summary['skipped_window_updates'],1)
            self.assertEqual(summary['published_updates'],2)
            audit_window(root/'windows/00001',plan[2:4],root,before,after,records[3]['skill_update'],12)
            previous=student.calls
            resumed=list(training_windows(plan,student,teacher,repository,[dict(type='function')],Tools,[],args))
            self.assertEqual(student.calls,previous)
            self.assertEqual(resumed[-1][1],batches[-1][1])


if __name__=='__main__':unittest.main()
