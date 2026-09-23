import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from clinical_skill_loop.experience.audit import check_diagnosis, check_library
from clinical_skill_loop.evaluation.diagnosis import score_response
from clinical_skill_loop.experience.store import snapshot, load_snapshot, search, parse_experience


class ExperienceTests(unittest.TestCase):
    def entry(self, position, vector):
        return dict(training_case=position, admission_id=str(position), vector=vector,
                    experience=dict(experience_pattern='Observed evidence',
                                    test_ordering_experience='Use available imaging',
                                    diagnostic_decision_experience='Do not invent findings'))

    def test_snapshots_are_immutable_and_reject_future_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'snapshot.json'
            snapshot(p,[self.entry(1,[1.,0.])],1,{})
            self.assertEqual(load_snapshot(p)['through_case'],1)
            with self.assertRaises(ValueError): snapshot(p,[],1,{})
            q=Path(tmp)/'future.json'
            snapshot(q,[self.entry(2,[1.,0.])],1,{})
            with self.assertRaises(ValueError): load_snapshot(q)
            value=json.loads(p.read_text()); value['entries']=[]; p.write_text(json.dumps(value))
            with self.assertRaises(ValueError): load_snapshot(p)

    def test_retrieval_returns_experience_not_private_metadata(self):
        result=search({'entries':[self.entry(1,[1.,0.]),self.entry(2,[0.,1.])]},[0.,1.],1)
        self.assertEqual(result[0]['training_case'],2)
        self.assertNotIn('admission_id',result[0])
        self.assertNotIn('vector',result[0])
        self.assertEqual(search({'entries':[]},[1.,0.]),[])

    def test_malformed_summary_is_rejected(self):
        for text in ['not json','{}','{"experience_pattern":"invented"}']:
            with self.assertRaises(ValueError): parse_experience(text)


    def test_holdout_case_cannot_enter_training_library(self):
        split = {'train': [{'admission_id': 'train-1'}],
                 'holdout': [{'admission_id': 'held-out'}]}
        library = {'through_case': 1, 'entries': [self.entry(1, [1., 0.])]}
        library['entries'][0]['admission_id'] = 'held-out'
        with self.assertRaises(ValueError):
            check_library(library, split)

    def test_failed_session_with_correct_text_must_still_score_incorrect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            library = snapshot(root / 'experience-before.json', [], 0, {})
            case = {'admission_id': 'train-1', 'pathology': 'appendicitis'}
            response = json.dumps({'diagnosis': 'appendicitis', 'treatment': 'Recorded plan'})
            session = {'status': 'incomplete', 'final_response': response}
            result = dict(session, position=0, admission_id='train-1',
                          expected_label='appendicitis', score=score_response(response, 'appendicitis'))
            result['score']['correct'] = False
            (root / 'prediction.json').write_text(json.dumps(result))
            with patch('clinical_skill_loop.experience.audit.check_session', return_value=session):
                self.assertFalse(check_diagnosis(root, case, 0, library, {})['score']['correct'])
                result['score']['correct'] = True
                (root / 'prediction.json').write_text(json.dumps(result))
                with self.assertRaises(ValueError):
                    check_diagnosis(root, case, 0, library, {})


if __name__=='__main__': unittest.main()
