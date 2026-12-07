import copy
import json
from pathlib import Path
import tempfile
import sys
from types import SimpleNamespace, ModuleType
import unittest
from unittest.mock import patch

from diagnosis_listeners.core import consensus, make_prefix, quote_repair_candidate, validate_answer
from diagnosis_listeners.runner import run_listener, update_skills
from diagnosis_listeners.full_dataset import one_case, configure_execution
from diagnosis_listeners.full_dataset_audit import audit
from diagnosis_listeners.reporting import fraction_report
from diagnosis_listeners.core import digest


def answer(label='appendicitis', quote='pain paraphrase'):
    return dict(disease_class=label, diagnosis=label, supporting_evidence=[
        dict(evidence_id='E0000', quote=quote, interpretation='Consider this finding')])


class GoldSupervisionTests(unittest.TestCase):
    def test_quote_correction_is_automatic_recorded_and_preserves_diagnosis(self):
        original = answer()
        class Client:
            def chat(self, *args, **kwargs):
                return dict(content=json.dumps(original))
        prefix = make_prefix(dict(history='Abdominal pain with guarding.', rounds=[dict(calls=[])]), .25)
        with tempfile.TemporaryDirectory() as d:
            r = run_listener(Client(), prefix, object, [], [], Path(d)/'role', 42)
            self.assertEqual(r['status'], 'completed')
            self.assertEqual(r['format_repairs'], 0)
            self.assertEqual(len(r['quote_corrections']), 1)
            self.assertEqual(r['quote_corrections'][0]['original_answer'], original)
            self.assertEqual(r['answer']['supporting_evidence'][0]['quote'], prefix['evidence'][0]['observation'])
            self.assertEqual(r['answer']['disease_class'], original['disease_class'])
            self.assertEqual(r['answer']['supporting_evidence'][0]['interpretation'],
                             original['supporting_evidence'][0]['interpretation'])
            validate_answer(r['answer'], r['evidence'])

    def test_quote_correction_does_not_rescue_bad_class_unknown_id_or_missing_quote(self):
        evidence = [dict(id='E0000', observation={'finding': 'pain'})]
        for change in ['class', 'id', 'missing', 'type']:
            a = answer()
            if change == 'class': a['disease_class'] = 'other'
            if change == 'id': a['supporting_evidence'][0]['evidence_id'] = 'E9999'
            if change == 'missing': a['supporting_evidence'][0].pop('quote')
            if change == 'type': a['supporting_evidence'][0]['quote'] = 123
            with self.subTest(change=change), self.assertRaises((ValueError, TypeError)):
                validate_answer(quote_repair_candidate(a, evidence), evidence)
        good = answer(quote='pain')
        self.assertEqual(quote_repair_candidate(good, evidence), good)
        repaired = quote_repair_candidate(answer(), evidence)
        self.assertEqual(repaired['supporting_evidence'][0]['quote'], json.dumps(evidence[0]['observation']))

    def test_gold_updates_wrong_consensus_and_abstention_using_observations(self):
        for labels in [('appendicitis',)*3, ('appendicitis', 'cholecystitis', 'pancreatitis')]:
            listeners = [dict(status='completed', answer=answer(label, 'pain'),
                             evidence=[dict(id='E0000', observation='pain')]) for label in labels]
            class Client:
                def chat(self, messages, **kwargs):
                    self.payload = json.loads(messages[1]['content'])
                    return dict(content=json.dumps(dict(instruction='Check the differential before choosing diverticulitis.',
                        evidence_ids=['L0:E0000'], rationale='Pain alone is nonspecific.')))
            with self.subTest(labels=labels), tempfile.TemporaryDirectory() as d:
                client = Client()
                updated, record = update_skills(client, listeners, consensus(listeners), [], Path(d),
                                                gold_label='diverticulitis')
                self.assertEqual(record['status'], 'published')
                self.assertEqual(updated[0]['disease_class'], 'diverticulitis')
                self.assertEqual(updated[0]['supervision'], 'gold-supervised')
                self.assertEqual(client.payload['gold_label'], 'diverticulitis')
                self.assertEqual(client.payload['listeners'][0]['answer']['disease_class'], labels[0])
                self.assertEqual(json.loads((Path(d)/'feedback.json').read_text())['gold_label'], 'diverticulitis')

    def test_gold_update_rejects_fabricated_evidence_and_invalid_gold(self):
        listeners = [dict(status='error', evidence=[dict(id='E0000', observation='pain')])]*3
        class Client:
            def chat(self, *args, **kwargs):
                return dict(content=json.dumps(dict(instruction='Rule', evidence_ids=['L0:E9999'], rationale='Reason')))
        with tempfile.TemporaryDirectory() as d:
            updated, record = update_skills(Client(), listeners, consensus(listeners), [], Path(d), gold_label='pancreatitis')
            self.assertEqual(updated, [])
            self.assertEqual(record['status'], 'error')
            with self.assertRaises(ValueError):
                update_skills(Client(), listeners, consensus(listeners), [], Path(d), gold_label='invalid')

    def test_gold_hidden_during_diagnosis_update_carried_to_next_case_and_holdout_frozen(self):
        class Tools:
            def __init__(self, observations): pass
            def physical_examination(self): return 'abdominal pain'
        class Client:
            def __init__(self): self.diagnoses=[]; self.updates=[]
            def chat(self, messages, **kwargs):
                if messages[0]['content'].startswith('You revise reusable diagnostic skills'):
                    self.updates.append(copy.deepcopy(messages))
                    return dict(content=json.dumps(dict(instruction='Check the differential.',
                        evidence_ids=['L0:E0000'], rationale='Pain alone is nonspecific.')))
                self.diagnoses.append(copy.deepcopy(messages))
                if kwargs.get('tool_choice') == 'required':
                    return dict(content='', tool_calls=[dict(id='call', function=dict(name='physical_examination', arguments='{}'))])
                return dict(content=json.dumps(answer(quote='abdominal pain')))
        with tempfile.TemporaryDirectory() as d:
            args=SimpleNamespace(output=Path(d), seed=42, max_steps=8, max_skills=12)
            client=Client(); skills=[]; records=[]; plan=[]
            for i, partition in enumerate(['train','train','holdout']):
                before=copy.deepcopy(skills)
                item=dict(case=f'{i:05d}', admission_id=str(i), gold='diverticulitis', partition=partition)
                plan.append(item)
                record, skills=one_case(item,
                    client, SimpleNamespace(history='abdominal pain'), [dict(type='function')], Tools, skills, args)
                records.append(record)
                if partition=='holdout': self.assertEqual(skills, before)
                else:
                    self.assertEqual(skills[-1]['disease_class'], 'diverticulitis')
                    self.assertEqual(record['consensus']['disease_class'], 'appendicitis')
            self.assertEqual(len(client.updates), 2)
            for messages in client.diagnoses:
                self.assertNotIn('gold_label', json.dumps(messages))
                self.assertNotIn('expected_label', json.dumps(messages))
            self.assertIn('Check the differential.', client.diagnoses[8][0]['content'])
            # Exercise the artifact auditor with the same ordered training/frozen run.
            root=Path(d)
            split=dict(train=[dict(admission_id='0'),dict(admission_id='1')], holdout=[dict(admission_id='2')])
            (root/'split.json').write_text(json.dumps(split))
            (root/'requests').mkdir()
            manifest=dict(arguments=dict(clinical_repo=d, archive='fake.zip', split=str(root/'split.json'),case_scope='split'),
                archive_sha256='test-hash', scope='saved-split', plan=plan, max_skills=12, feedback='gold-supervised',
                evaluation_listeners='none',
                model='test')
            (root/'manifest.json').write_text(json.dumps(manifest))
            (root/'complete.json').write_text(json.dumps(dict(processed_cases=3, final_skill_hash=digest(skills))))
            fraction_report(records, root, expected_cases=3, complete=True)
            module=ModuleType('clinical_skill_loop.data.archive')
            module.sha256_file=lambda p: 'test-hash'
            module.CDMArchive=lambda p: SimpleNamespace(index=lambda: [
                SimpleNamespace(admission_id=str(i), pathology='diverticulitis') for i in range(3)])
            original_path=list(sys.path)
            try:
                with patch.dict(sys.modules, {'clinical_skill_loop.data.archive': module}):
                    self.assertEqual(audit(root)['errors'], [])
                    changed=copy.deepcopy(manifest)
                    changed['plan'][0],changed['plan'][1]=changed['plan'][1],changed['plan'][0]
                    (root/'manifest.json').write_text(json.dumps(changed))
                    self.assertTrue(any('saved train/holdout membership or order' in e for e in audit(root)['errors']))
                    (root/'manifest.json').write_text(json.dumps(manifest))
                    feedback=root/'cases/00000/feedback.json'
                    value=json.loads(feedback.read_text()); value['gold_label']='pancreatitis'
                    feedback.write_text(json.dumps(value))
                    self.assertTrue(any('gold-supervised update label mismatch' in e for e in audit(root)['errors']))
            finally:
                sys.path[:]=original_path

    def test_supervision_change_cannot_be_resumed_as_execution_migration(self):
        with tempfile.TemporaryDirectory() as d:
            args=SimpleNamespace(output=Path(d), resume=False, migrate_execution=False)
            manifest=dict(arguments=dict(feedback_mode='consensus'), code_sha256={}, serving_record={},
                          archive_sha256='a', split_sha256='b', plan=[])
            configure_execution(manifest, args)
            args.resume=True; args.migrate_execution=True
            manifest['arguments']['feedback_mode']='gold-supervised'
            with self.assertRaisesRegex(ValueError, 'diagnostic'):
                configure_execution(manifest, args)


if __name__ == '__main__': unittest.main()
