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
from diagnosis_listeners.windows import (training_windows, validate_proposal, update_window,
    teacher_response_format, audit_window, window_payload)


def policy_rules(rules):
    return [dict(r, applicability='When observed findings are nonspecific and alternative diagnoses remain.',
                 evidence_strength='uncertainty', relations=[]) for r in rules]


class Tools:
    def __init__(self, observations): pass
    def physical_examination(self): return 'abdominal pain'


class WindowTests(unittest.TestCase):
    def test_routing_windows_gold_freezing_resume_and_audit(self, independent=False, fixed_prefix=None, thinking=True, skill_snapshots=True):
        calls=[]; lock=threading.Lock()
        class Opener:
            def open(self, request, timeout):
                payload=json.loads(request.data)
                if request.full_url.endswith('/tokenize'):
                    return io.BytesIO(json.dumps(dict(count=1000,max_model_len=32768)).encode())
                messages=payload['messages']; system=messages[0]['content']
                with lock: calls.append((request.full_url,copy.deepcopy(payload)))
                if 'You are the diagnostic teacher' in system and len(messages)==2:
                    self_check=json.loads(messages[1]['content'])
                    assert all('gold_label' in c for c in self_check['cases'])
                    content=dict(advice='Check competing diagnoses and uncertainty across all cases.')
                elif 'You are the diagnostic teacher' in system:
                    context=json.loads(messages[1]['content'])
                    rules=[]
                    for c in context['cases']:
                        e=next(e for e in context['evidence'] if e['case']==c['case'])
                        rules.append(dict(disease_class=c['gold_label'],instruction='Check the differential.',
                                          rationale='Pain is nonspecific.',evidence_ids=[e['id']]))
                    content=dict(rules=policy_rules(rules))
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
            args=SimpleNamespace(output=root,seed=42,max_steps=8,max_skills=120,window_size=2,
                listener_workers=3,case_workers=2,max_inflight=8,window_context_chars=100000,teacher_max_tokens=2048,
                listener_prefix=fixed_prefix,thinking=thinking,skill_snapshots=skill_snapshots)
            student=Client('http://127.0.0.1:8107/v1','Qwen/Qwen3-4B',root,max_inflight=8,enable_thinking=thinking)
            teacher=Client('http://127.0.0.1:8108/v1','Qwen/Qwen3-8B',root/'teacher',enable_thinking=thinking)
            role_manifest=None
            if independent:
                for size,port in [('4',8107),('8',8108)]:
                    (root/f'{size}.json').write_text(json.dumps(dict(model=f'Qwen/Qwen3-{size}B',endpoint=f'http://127.0.0.1:{port}/v1')))
                args.model='Qwen/Qwen3-8B';args.endpoint='http://127.0.0.1:8108/v1';args.serving_record=root/'8.json'
                args.teacher_model='Qwen/Qwen3-4B';args.teacher_endpoint='http://127.0.0.1:8107/v1'
                args.listener_model='Qwen/Qwen3-4B';args.listener_endpoint='http://127.0.0.1:8107/v1';args.listener_serving_record=root/'4.json'
                args.teacher_max_tokens=2048;args.max_tokens=2048;args.resume=False;args.execution_segment='sequential-original'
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
            partial['skill_update']=dict(status='deferred',reason='Teacher update at training window boundary')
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
            if not skill_snapshots:
                self.assertEqual(list(root.rglob('skills-before.json')),[])
                self.assertEqual(list(root.rglob('skills-after.json')),[])
                self.assertEqual(len(list((root/'skill-versions').glob('*.json'))),3)
                # A completed holdout checkpoint is reusable without inference or snapshot files.
                count=len(calls)
                restored=resolve_case(plan[3],student,repository,[dict(type='function')],Tools,skills,args)
                self.assertEqual(restored[1],skills);self.assertFalse(restored[2]);self.assertEqual(len(calls),count)
                original=args.skill_snapshots
                args.skill_snapshots=True
                with self.assertRaisesRegex(ValueError,'Snapshot setting changed'):
                    list(training_windows(plan[:3],student,teacher,repository,[dict(type='function')],Tools,[],args))
                args.skill_snapshots=original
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
            teacher_calls=[p for url,p in calls if 'You are the diagnostic teacher' in p['messages'][0]['content'] and len(p['messages'])==2]
            self.assertTrue(all(p['chat_template_kwargs']['enable_thinking']==thinking for url,p in calls))
            update_calls=[p for url,p in calls if 'You are the diagnostic teacher' in p['messages'][0]['content'] and len(p['messages'])>=4]
            self.assertEqual(len(teacher_calls),2); self.assertEqual(len(update_calls),2)
            self.assertTrue(all(p['model']==('Qwen/Qwen3-4B' if independent else 'Qwen/Qwen3-8B') and not p.get('tools') for p in teacher_calls))
            self.assertTrue(all(p['model']==('Qwen/Qwen3-4B' if independent else 'Qwen/Qwen3-8B') and p['max_tokens']==2048 for p in update_calls))
            if independent:
                for url,payload in calls:
                    system=payload['messages'][0]['content']
                    expected='Qwen/Qwen3-8B' if 'MAIN diagnostic agent' in system else 'Qwen/Qwen3-4B'
                    self.assertEqual(payload['model'],expected)
                    self.assertIn(':8108/' if expected.endswith('8B') else ':8107/',url)
            self.assertFalse((root/'reflection').exists())
            self.assertFalse(any('student' in key or 'reflection' in key for key in (role_manifest or {}).get('roles', {})))
            for request in update_calls:
                context=json.loads(request['messages'][1]['content'])
                self.assertEqual(request['response_format'],teacher_response_format(context))
            self.assertEqual([len(json.loads(p['messages'][1]['content'])['cases']) for p in teacher_calls],[2,1])
            split=dict(train=[dict(admission_id=str(i)) for i in range(3)],holdout=[dict(admission_id='3')])
            (root/'split.json').write_text(json.dumps(split))
            manifest=dict(arguments=dict(clinical_repo=d,archive='fake',split=str(root/'split.json'),max_inflight=8,case_workers=2,thinking=thinking,skill_snapshots=skill_snapshots),
                archive_sha256='hash',scope='preflight',plan=plan,max_skills=120,feedback='gold-supervised',window_size=2,
                protocol='windowed-teacher-rule-store-v3',model='Qwen/Qwen3-4B',evaluation_listeners='none',roles=dict(
                    speaker=dict(model='Qwen/Qwen3-4B'), listener=dict(model='Qwen/Qwen3-4B'),
                    teacher=dict(model='Qwen/Qwen3-8B')),
                fractions=[25,50,75] if fixed_prefix is None else [fixed_prefix]*3)
            if independent:manifest.update(role_manifest,model='Qwen/Qwen3-8B')
            (root/'manifest.json').write_text(json.dumps(manifest))
            (root/'complete.json').write_text(json.dumps(dict(processed_cases=4,final_skill_hash=digest(skills))))
            last_store=json.loads((root/'windows/00001/result.json').read_text())['rule_store_after']
            (root/'final-rule-store.json').write_text(json.dumps(last_store))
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

    def test_snapshots_disabled_preserves_training_holdout_resume_and_audit(self):
        self.test_routing_windows_gold_freezing_resume_and_audit(independent=True,thinking=False,skill_snapshots=False)

    def test_same_prefix_all_three_levels_preserve_isolation_freezing_resume_and_audit(self):
        for prefix in [25,50,75]:
            with self.subTest(prefix=prefix):
                self.test_routing_windows_gold_freezing_resume_and_audit(fixed_prefix=prefix)

    def test_independent_three_role_routing(self):
        self.test_routing_windows_gold_freezing_resume_and_audit(independent=True)

    def test_thinking_disabled_for_all_three_roles(self):
        self.test_routing_windows_gold_freezing_resume_and_audit(independent=True,thinking=False)

    def test_teacher_updates_repair_in_same_conversation_and_resume(self):
        payload=self.payload()
        good=self.proposal()
        bad=copy.deepcopy(good);bad['rules'][0]['evidence_ids']=['FAKE']
        class Teacher:
            def __init__(self):self.messages=[]
            def chat(self,messages,**kwargs):
                self.messages.append(copy.deepcopy(messages))
                content=[dict(advice='Check uncertainty.'),bad,'bad json',good][len(self.messages)-1]
                return dict(content=content if isinstance(content,str) else json.dumps(content))
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            teacher=Teacher();args=self.args(d);folder=Path(d)/'window';items=[dict(case='00000')]
            result=update_window(teacher,items,[],folder,args)
            self.assertEqual(result['status'],'published')
            self.assertEqual(result['teacher_format_repairs'],2)
            self.assertEqual([len(m) for m in teacher.messages],[2,4,6,8])
            for messages in teacher.messages[1:]:
                self.assertEqual(messages[:2],teacher.messages[0])
                self.assertEqual(messages[2],dict(role='assistant',content=json.dumps(dict(advice='Check uncertainty.'))))
            self.assertTrue(all(r['updated_by']=='teacher' for r in result['rules']))
            self.assertNotIn('student_proposal',result)
            self.assertEqual(update_window(teacher,items,[],folder,args),result)
            self.assertEqual(len(teacher.messages),4)

    def test_invalid_updates_skip_without_changing_skills_and_resume_is_stable(self):
        payload=self.payload();bad=self.proposal();bad['rules'][0]['evidence_ids']=['FAKE']
        class Teacher:
            calls=0
            def chat(self,messages,**kwargs):
                self.calls+=1
                return dict(content=json.dumps(dict(advice='Check uncertainty.') if len(messages)==2 else bad))
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=payload):
            args=self.args(d);teacher=Teacher();folder=Path(d)/'window';items=[dict(case='00000')];before=[]
            result=update_window(teacher,items,before,folder,args)
            self.assertEqual(result['status'],'skipped');self.assertEqual(result['skills_after'],before)
            self.assertEqual(result['rules'],[]);self.assertEqual(result['teacher_format_repairs'],2)
            self.assertEqual(update_window(teacher,items,before,folder,args),result)
            self.assertEqual(teacher.calls,4)
            from diagnosis_listeners.windows import validate_window_commit
            validate_window_commit(result,json.loads((folder/'input.json').read_text()),before,folder,120)
            artifact=folder/'teacher-attempt-00.json';data=json.loads(artifact.read_text())
            data['response']['content']=json.dumps(self.proposal());artifact.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'valid teacher submission'):
                validate_window_commit(result,json.loads((folder/'input.json').read_text()),before,folder,120)

    def test_service_failure_preserves_advice_but_does_not_commit(self):
        class Teacher:
            calls=0
            def chat(self,messages,**kwargs):
                self.calls+=1
                if len(messages)==2:return dict(content=json.dumps(dict(advice='Check uncertainty.')))
                raise URLError('Offline')
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=self.payload()):
            folder=Path(d)/'window';teacher=Teacher();args=self.args(d)
            for _ in range(2):
                with self.assertRaises(URLError):update_window(teacher,[dict(case='00000')],[],folder,args)
            self.assertEqual(teacher.calls,3)  # Advice is not generated again on resume.
            self.assertTrue((folder/'teacher-advice.json').exists())
            self.assertFalse((folder/'result.json').exists())
            self.assertFalse((folder/'skills-after.json').exists())

    def test_rules_must_cite_matching_gold_and_available_evidence(self):
        good=self.proposal();self.assertEqual(validate_proposal(good,self.payload()),good['rules'])
        for mode in ['id','class','empty','extra']:
            bad=copy.deepcopy(good)
            if mode=='id':bad['rules'][0]['evidence_ids']=['FAKE']
            if mode=='class':bad['rules'][0]['disease_class']='pancreatitis'
            if mode=='empty':bad['rules']=[]
            if mode=='extra':bad['advice_assessment']='old reflection output'
            with self.subTest(mode=mode),self.assertRaises(ValueError):validate_proposal(bad,self.payload())
        good['rules']*=2
        self.assertEqual(len(validate_proposal(good,self.payload())),2)
        mixed=self.payload();mixed['cases'].append(dict(case='00001',gold_label='pancreatitis'))
        good['rules'][0]['disease_class']='pancreatitis'
        with self.assertRaisesRegex(ValueError,'cites only cases'):validate_proposal(good,mixed)

    def test_skipped_window_does_not_block_later_teacher_updates(self):
        class DiagnosticClient:
            def chat(self, messages, **kwargs):
                if kwargs.get('tool_choice') == 'required':
                    return dict(content='', tool_calls=[dict(id='call', function=dict(
                        name='physical_examination', arguments='{}'))])
                return dict(content=json.dumps(dict(disease_class='appendicitis', diagnosis='appendicitis',
                    supporting_evidence=[dict(evidence_id='E0000', quote='abdominal pain', interpretation='Finding')])))
        class Teacher:
            def chat(self, messages, **kwargs):
                if len(messages) == 2:
                    return dict(content=json.dumps(dict(advice='Check uncertainty.')))
                payload = json.loads(messages[1]['content'])
                rules = [dict(disease_class=c['gold_label'], instruction='Check uncertainty.', rationale='Finding.',
                    evidence_ids=[next(e['id'] for e in payload['evidence'] if e['case'] == c['case'])])
                    for c in payload['cases']]
                if payload['cases'][0]['case'] == '00002':
                    rules[0]['evidence_ids'] = [rules[1]['evidence_ids'][0]]
                return dict(content=json.dumps(dict(rules=policy_rules(rules))))
        with tempfile.TemporaryDirectory() as d:
            args = self.args(d)
            args.window_size=2; args.case_workers=2; args.listener_workers=1; args.max_steps=8
            plan = [dict(case=f'{i:05d}', admission_id=str(i), gold=label, partition='train')
                for i, label in enumerate(['appendicitis', 'cholecystitis', 'pancreatitis',
                                           'diverticulitis', 'appendicitis', 'cholecystitis'])]
            repository = SimpleNamespace(get=lambda admission: SimpleNamespace(history='abdominal pain'))
            batches = list(training_windows(plan, DiagnosticClient(), Teacher(), repository,
                [dict(type='function')], Tools, [], args))
            self.assertEqual([results[-1][0]['skill_update']['status'] for results, skills in batches],
                             ['published', 'skipped', 'published'])
            self.assertEqual(batches[0][1], batches[1][1])
            self.assertEqual(len(batches[2][1]), 2)
            self.assertTrue(all(len(r['case_ids']) == 2 for r in batches[2][1]))
            audit_window(Path(d)/'windows/00001', plan[2:4], Path(d), batches[0][1], batches[1][1],
                         batches[1][0][-1][0]['skill_update'], 120)

    def test_advice_stage_must_precede_rule_publication(self):
        class Teacher:
            def chat(self,*a,**k):return dict(content=json.dumps(dict(advice='Advice',rules=[])))
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.windows.window_payload',return_value=self.payload()):
            with self.assertRaisesRegex(ValueError,'without skill edits'):
                update_window(Teacher(),[dict(case='00000')],[],Path(d)/'window',self.args(d))

    def test_historical_student_commit_remains_validatable_without_a_client(self):
        from diagnosis_listeners.legacy_window_audit import published_rules, validate_window_commit
        payload = self.payload()
        proposal = dict(**self.proposal(), advice_assessment='Accept the evidence check.')
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            rules = published_rules(proposal, payload, folder)
            result = dict(status='published', student_proposal=proposal, rules=rules, skills_after=rules)
            self.assertEqual(validate_window_commit(result, payload, [], folder, 12), rules)
            result['rules'][0]['instruction'] = 'Tampered'
            with self.assertRaisesRegex(ValueError, 'Only validated student rules'):
                validate_window_commit(result, payload, [], folder, 12)

    @staticmethod
    def payload():
        return dict(cases=[dict(case='00000',gold_label='appendicitis')],
            evidence=[dict(id='C00000:S:E0000',case='00000',gold_label='appendicitis',observation='abdominal pain')],previous_skills=[])

    @staticmethod
    def proposal():
        return dict(rules=policy_rules([dict(disease_class='appendicitis',instruction='Check uncertainty.',
            rationale='Findings need context.',evidence_ids=['C00000:S:E0000'])]))

    @staticmethod
    def args(d):
        return SimpleNamespace(output=Path(d),seed=42,max_skills=120,window_context_chars=100000,teacher_max_tokens=2048)


if __name__=='__main__':unittest.main()
