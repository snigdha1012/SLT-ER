import copy
import json
from pathlib import Path
import tempfile
import unittest

from diagnosis_listeners.core import (consensus, from_attempt, from_events, make_prefix,
                                     quote_repair_candidate, validate_answer)
from diagnosis_listeners.runner import run_case, update_skills
from diagnosis_listeners.client import Client as HTTPClient


def answer(label='appendicitis', evidence='E0000', quote='abdominal pain'):
    return dict(disease_class=label, diagnosis=label,
        supporting_evidence=[dict(evidence_id=evidence, quote=quote, interpretation='Supports diagnosis')])


def trajectory(n=4):
    return dict(history='abdominal pain', rounds=[dict(calls=[dict(name='physical_examination',
        arguments={}, result=f'finding {i}')]) for i in range(n)])


class WorkflowTests(unittest.TestCase):
    def test_resume_retains_and_marks_interrupted_request(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / 'requests/00003'
            folder.mkdir(parents=True)
            (folder / 'request.json').write_text('{}')
            client = HTTPClient('http://127.0.0.1:20977/v1', 'test', d, resume=True)
            self.assertEqual(client.sequence, 3)
            self.assertTrue((folder / 'interrupted.json').exists())
            self.assertEqual((folder / 'request.json').read_text(), '{}')
            self.assertFalse((folder / 'response.json').exists())

    def test_prefix_fractions_and_future_exclusion(self):
        t = trajectory()
        for fraction, count in [(0.25, 1), (0.5, 2), (0.75, 3)]:
            prefix = make_prefix(t, fraction)
            self.assertEqual(prefix['prefix_rounds'], count)
            self.assertEqual(len(prefix['evidence']), count + 1)
            self.assertNotIn('finding 3', json.dumps(prefix))

    def test_short_trajectory_records_rounding(self):
        p = make_prefix(trajectory(2), 0.25)
        self.assertEqual(p['actual_fraction'], 0.5)

    def test_final_answer_is_excluded(self):
        a = dict(information_received='history', final_response='SECRET DIAGNOSIS', steps=[
            dict(content='intermediate', reasoning='reason', tool_calls=[
                dict(name='imaging', arguments={}, result='scan')]),
            dict(content='SECRET DIAGNOSIS', tool_calls=[])])
        t = from_attempt(a)
        self.assertNotIn('SECRET DIAGNOSIS', json.dumps(t))
        self.assertNotIn('reason', json.dumps(make_prefix(t, 0.25)))
        self.assertIn('reason', json.dumps(make_prefix(t, 0.25, True)))

    def test_zero_rounds_rejected(self):
        with self.assertRaises(ValueError):
            make_prefix(trajectory(0), 0.25)

    def test_harness_event_pairing(self):
        events = [dict(type='step/start', data={}),
            dict(type='tool/call', data=dict(callId='a', name='mcp__clinical__imaging', arguments='{}')),
            dict(type='tool/result', data=dict(message=dict(source=dict(callId='a'), content=['finding'])))]
        self.assertEqual(from_events(events, 'history')['rounds'][0]['calls'][0]['result'], ['finding'])
        with self.assertRaises(ValueError):
            from_events(events[:-1], 'history')

    def test_unknown_or_fabricated_evidence_rejected(self):
        ev = make_prefix(trajectory(), 0.25)['evidence']
        validate_answer(answer(), ev)
        for bad in [answer(evidence='E9999'), answer(quote='fabricated finding')]:
            with self.assertRaises(ValueError):
                validate_answer(bad, ev)

    def test_consensus_majority_and_abstention(self):
        listeners = [dict(status='completed', answer=answer(x)) for x in
                     ['appendicitis', 'appendicitis', 'pancreatitis']]
        self.assertEqual(consensus(listeners)['disease_class'], 'appendicitis')
        self.assertTrue(consensus(listeners, 'appendicitis')['correct'])
        self.assertFalse(consensus(listeners, 'pancreatitis')['correct'])
        listeners[1]['answer'] = answer('cholecystitis')
        self.assertIsNone(consensus(listeners)['disease_class'])

    def test_single_valid_listener_cannot_win(self):
        listeners = [dict(status='completed', answer=answer()), dict(status='error'), dict(status='error')]
        self.assertIsNone(consensus(listeners)['disease_class'])

    def test_quote_repair_preserves_disease_and_uses_existing_text(self):
        ev = [dict(id='E0000', observation='RUQ tenderness and mild guarding')]
        original = answer('cholecystitis', quote='Mild guarding, No rebound')
        repaired = quote_repair_candidate(original, ev)
        validate_answer(repaired, ev)
        self.assertEqual(repaired['disease_class'], original['disease_class'])
        self.assertEqual(repaired['supporting_evidence'][0]['interpretation'],
                         original['supporting_evidence'][0]['interpretation'])
        self.assertEqual(original['supporting_evidence'][0]['quote'], 'Mild guarding, No rebound')

    def test_separate_histories_tools_frozen_skills_and_published_update(self):
        class Tools:
            def __init__(self):
                self.counter = 0
            def physical_examination(self):
                self.counter += 1
                return 'abdominal pain'
        class Client:
            def __init__(self):
                self.requests = []
            def chat(self, messages, **kwargs):
                self.requests.append(copy.deepcopy(messages))
                if len(self.requests) == 4:
                    return dict(content=json.dumps(dict(instruction='Verify abdominal findings.',
                        evidence_ids=['L0:E0000'], rationale='Observed findings support the class.')))
                return dict(content=json.dumps(answer()))
        instances = []
        def factory():
            instance = Tools()
            instances.append(instance)
            return instance
        with tempfile.TemporaryDirectory() as d:
            client = Client()
            result, skills = run_case(client, trajectory(), factory, [], [], Path(d) / 'case')
            self.assertEqual([t.counter for t in instances], [1, 2, 3])
            self.assertEqual([len(m) for m in client.requests[:3]], [2, 2, 2])
            self.assertEqual(len({r['skill_hash'] for r in result['listeners']}), 1)
            self.assertEqual(len(skills), 1)
            self.assertEqual(result['skill_update']['status'], 'published')
            self.assertEqual(skills[0]['supervision'], 'consensus-pseudo-label')
            for messages in client.requests[:3]:
                self.assertNotIn('expected_label', json.dumps(messages))
            for left, right in zip(result['listeners'], result['listeners'][1:]):
                self.assertLessEqual(left['ended_unix'], right['started_unix'])

    def test_wrong_gold_consensus_skips_update(self):
        class Client:
            def chat(self, *args, **kwargs):
                raise AssertionError('Updater must not be called')
        with tempfile.TemporaryDirectory() as d:
            skills, result = update_skills(Client(), [],
                dict(disease_class='appendicitis', correct=False), [], Path(d))
            self.assertEqual(skills, [])
            self.assertEqual(result['status'], 'skipped')


if __name__ == '__main__':
    unittest.main()
