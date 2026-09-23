import json
from pathlib import Path
import tempfile
import unittest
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


if __name__=='__main__': unittest.main()
