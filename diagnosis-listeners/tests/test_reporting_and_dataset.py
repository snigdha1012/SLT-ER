import json
import csv
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from diagnosis_listeners.full_dataset import build_plan, infrastructure_failure, one_case, role
from diagnosis_listeners.reporting import condition_summary, fraction_report
from diagnosis_listeners.runner import update_skills
from diagnosis_listeners.core import digest


def record(case, gold, labels, partition='train', source='appendicitis'):
    return dict(case=case, gold=gold, partition=partition, source_label=source, source_status='completed',
        consensus=dict(disease_class=labels[0]), skill_update=dict(status='disabled'),
        listeners=[dict(status='completed' if label else 'error', answer=dict(disease_class=label),
            source_rounds=4, prefix_rounds=i + 1, actual_fraction=(i + 1) / 4, artifact=f'{case}/{i}')
            for i, label in enumerate(labels)])


class FractionTests(unittest.TestCase):
    def test_unscheduled_holdout_outputs_are_not_failures_or_accuracy_denominators(self):
        train=record('0','appendicitis',['appendicitis']*3)
        heldout=record('1','appendicitis',[None]*3,partition='holdout')
        for listener in heldout['listeners']:listener['status']='not_run';listener.pop('answer')
        heldout['consensus']=dict(status='not_run',disease_class=None)
        both=condition_summary([train,heldout],0)
        self.assertEqual((both['cases'],both['correct'],both['failures'],both['not_run']),(1,1,0,1))
        self.assertEqual(both['accuracy'],1.0)
        only=condition_summary([heldout],0)
        self.assertIsNone(only['accuracy'])
        self.assertEqual((only['cases'],only['failures']),(0,0))
        with tempfile.TemporaryDirectory() as d:
            s=fraction_report([train,heldout],Path(d),2,complete=True)
            self.assertEqual(s['main_agent']['holdout']['accuracy'],1.0)
            self.assertEqual(s['consensus_cases'],1)
            self.assertEqual(s['consensus_abstentions'],0)
            with (Path(d)/'fraction-25/predictions.csv').open() as stream:rows=list(csv.DictReader(stream))
            self.assertEqual(rows[1]['status'],'not_run')
            self.assertEqual(rows[1]['correct'],'')

    def test_fractions_are_reported_independently_and_failures_count(self):
        rows = [record('0', 'appendicitis', ['appendicitis', 'cholecystitis', None]),
                record('1', 'cholecystitis', ['cholecystitis', 'cholecystitis', 'cholecystitis'], 'holdout')]
        a, b, c = [condition_summary(rows, i) for i in range(3)]
        self.assertEqual((a['accuracy'], b['accuracy'], c['accuracy']), (1.0, 0.5, 0.5))
        self.assertEqual(c['cases'], 2)
        self.assertEqual(c['failures'], 1)
        self.assertEqual(c['confusion_matrix']['appendicitis']['invalid'], 1)

    def test_partitioned_files_and_incomplete_status(self):
        rows = [record('0', 'appendicitis', ['appendicitis'] * 3)]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = fraction_report(rows, root, expected_cases=2400)
            self.assertEqual(result['status'], 'running')
            self.assertEqual(result['processed_cases'], 1)
            for fraction in (25, 50, 75):
                self.assertTrue((root / f'fraction-{fraction}/predictions.csv').exists())
                summary = json.loads((root / f'fraction-{fraction}/summary.json').read_text())
                self.assertEqual(summary['all']['cases'], 1)
                self.assertEqual(summary['frozen_evaluation']['cases'], 0)

    def test_full_plan_covers_unused_cases_and_train_precedes_evaluation(self):
        index = [SimpleNamespace(admission_id=str(i), pathology='appendicitis') for i in range(4)]
        split = dict(train=[dict(admission_id='1', pathology='appendicitis')],
                     holdout=[dict(admission_id='2', pathology='appendicitis')])
        plan = build_plan(index, split, 42, case_scope='archive')
        self.assertEqual(len(plan), 4)
        self.assertEqual(plan[0]['partition'], 'train')
        self.assertEqual({r['admission_id'] for r in plan}, {'0', '1', '2', '3'})
        self.assertEqual(sum(r['partition'] == 'remaining' for r in plan), 2)

    def test_default_plan_uses_only_saved_split_and_preserves_both_orders(self):
        index = [SimpleNamespace(admission_id=str(i), pathology='appendicitis') for i in range(8)]
        split = dict(train=[dict(admission_id=str(i), pathology='appendicitis') for i in [4,1]],
                     holdout=[dict(admission_id=str(i), pathology='appendicitis') for i in [6,2]])
        plan = build_plan(index, split, 42)
        self.assertEqual([c['admission_id'] for c in plan], ['4','1','6','2'])
        self.assertEqual([c['partition'] for c in plan], ['train','train','holdout','holdout'])
        self.assertEqual(plan, build_plan(index, split, 999))

    def test_duplicate_holdout_is_rejected(self):
        index = [SimpleNamespace(admission_id='1', pathology='appendicitis')]
        row = dict(admission_id='1', pathology='appendicitis')
        with self.assertRaises(ValueError):
            build_plan(index, dict(train=[], holdout=[row,row]), 42)

    def test_split_overlap_is_rejected(self):
        index = [SimpleNamespace(admission_id='1', pathology='appendicitis')]
        row = dict(admission_id='1', pathology='appendicitis')
        with self.assertRaises(ValueError):
            build_plan(index, dict(train=[row], holdout=[row]), 42)

    def test_completed_role_is_reused_without_new_inference(self):
        with tempfile.TemporaryDirectory() as d:
            result = dict(seed=42, skill_hash=digest([]), status='completed')
            (Path(d) / 'result.json').write_text(json.dumps(result))
            def fail():
                raise AssertionError('Completed role must not be repeated')
            self.assertEqual(role(Path(d), [], 42, fail), result)
            with self.assertRaises(ValueError):
                role(Path(d), [], 43, fail)

    def test_infrastructure_failure_distinguishes_input_budget_errors(self):
        self.assertTrue(infrastructure_failure(dict(error_type='HTTPError', http_status=503)))
        self.assertTrue(infrastructure_failure(dict(error_type='URLError')))
        self.assertFalse(infrastructure_failure(dict(error_type='HTTPError', http_status=400)))
        self.assertFalse(infrastructure_failure(dict(error_type='ValueError')))

    def test_skill_library_is_bounded_without_erasing_provenance(self):
        class Client:
            def chat(self, *args, **kwargs):
                return dict(content=json.dumps(dict(instruction='New rule', evidence_ids=['L0:E0000'], rationale='Reason')))
        old = [dict(instruction=f'Rule {i}', disease_class='appendicitis') for i in range(12)]
        listeners = [dict(status='completed', answer=dict(disease_class='appendicitis',
            supporting_evidence=[dict(evidence_id='E0000', quote='pain', interpretation='Reason')]),
            evidence=[dict(id='E0000', observation='pain')])]
        c = dict(disease_class='appendicitis', correct=None, supervision='consensus-pseudo-label')
        with tempfile.TemporaryDirectory() as d:
            updated, result = update_skills(Client(), listeners, c, old, Path(d), max_skills=12, compact=True)
            self.assertEqual(len(updated), 12)
            self.assertEqual(updated[0], old[1])
            self.assertEqual(result['evicted_rules'], old[:1])
            self.assertEqual(updated[-1]['evidence_ids'], ['L0:E0000'])

    def test_training_then_frozen_case_uses_same_skills_without_an_update(self):
        class Tools:
            def __init__(self, observations):
                pass
            def physical_examination(self):
                return 'abdominal pain'
        class Client:
            def __init__(self):
                self.updates = 0
                self.calls = 0
            def chat(self, messages, tools=None, **kwargs):
                self.calls += 1
                if 'You revise reusable diagnostic skills' in messages[0]['content']:
                    self.updates += 1
                    return dict(content=json.dumps(dict(instruction='Verify findings',
                        evidence_ids=['L0:E0000'], rationale='Evidence supports class')))
                if kwargs.get('tool_choice') == 'required':
                    return dict(content='', tool_calls=[dict(id='call', type='function',
                        function=dict(name='physical_examination', arguments='{}'))])
                return dict(content=json.dumps(dict(disease_class='appendicitis', diagnosis='appendicitis',
                    supporting_evidence=[dict(evidence_id='E0000', quote='abdominal pain', interpretation='Finding')])) )
        with tempfile.TemporaryDirectory() as d:
            args = SimpleNamespace(output=Path(d), seed=42, max_steps=8, max_skills=12)
            client = Client()
            schemas = [dict(type='function')]
            train = dict(case='00000', admission_id='1', gold='appendicitis', partition='train')
            test = dict(case='00001', admission_id='2', gold='appendicitis', partition='holdout')
            _, learned = one_case(train, client, SimpleNamespace(history='abdominal pain'), schemas, Tools, [], args)
            previous_calls=client.calls
            record, frozen = one_case(test, client, SimpleNamespace(history='abdominal pain'), schemas, Tools, learned, args)
            self.assertEqual(client.calls-previous_calls,5)  # Four main-agent tool turns plus its final answer.
            self.assertEqual([r['status'] for r in record['listeners']],['not_run']*3)
            self.assertEqual(record['consensus']['status'],'not_run')
            self.assertEqual(client.updates, 1)
            self.assertEqual(frozen, learned)
            self.assertEqual(record['skill_update']['status'], 'disabled')
            self.assertTrue(all(r['source_rounds'] == 4 for r in record['listeners']))
            self.assertTrue(all(r['skill_hash'] == digest(learned) for r in record['listeners']))

    def test_source_failure_is_retained_in_every_fraction_denominator(self):
        class Client:
            def chat(self, *args, **kwargs):
                raise ValueError('Invalid model generation')
        class Tools:
            def __init__(self, observations):
                pass
        with tempfile.TemporaryDirectory() as d:
            args = SimpleNamespace(output=Path(d), seed=42, max_steps=8, max_skills=12)
            item = dict(case='00000', admission_id='1', gold='pancreatitis', partition='train')
            failed, skills = one_case(item, Client(), SimpleNamespace(history='pain'), [], Tools, [], args)
            self.assertEqual(skills, [])
            self.assertEqual(failed['skill_update']['status'], 'skipped')
            self.assertEqual([r['status'] for r in failed['listeners']], ['source_failed'] * 3)
            for index in range(3):
                summary = condition_summary([failed], index)
                self.assertEqual(summary['cases'], 1)
                self.assertEqual(summary['accuracy'], 0)
                self.assertEqual(summary['confusion_matrix']['pancreatitis']['invalid'], 1)


if __name__ == '__main__':
    unittest.main()
