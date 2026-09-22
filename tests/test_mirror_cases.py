import json
import tempfile
import unittest
from pathlib import Path
from scripts.experiments.mirror_cases import mirror, verify
from scripts.experiments.mirror_learning import digest


class CaseMirrorTests(unittest.TestCase):
    def prepare(self, root):
        source, destination = root / 'source', root / 'destination'
        for name in ['0000', '0001']:
            (source / 'cases' / name).mkdir(parents=True)
        (source / 'manifest.json').write_text('{}')
        # Restored runtime roots can retain old storage metadata.
        (source / 'archive-index.json').write_text('{"obsolete": {}}')
        prediction = source / 'cases/0000/prediction.json'
        prediction.write_text('{"synthetic": true}')
        (source / 'cases/0001/events.jsonl').write_text('unfinished')
        (source / 'audit.json').write_text(json.dumps({
            'verified_cases': 1, 'manifest_sha256': digest(source / 'manifest.json'),
            'artifact_sha256': {'cases/0000/prediction.json': digest(prediction)}}))
        return source, destination

    def test_complete_case_round_trip_omits_unfinished_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, destination = self.prepare(Path(tmp))
            mirror(source, destination)
            result = verify(destination)
            self.assertEqual(result['verified_cases'], 1)
            self.assertEqual(result['verified_files'], 1)
            index = json.loads((destination / 'archive-index.json').read_text())
            self.assertEqual(set(index), {'cases/0000'})

    def test_corrupt_archive_and_wrong_audited_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, destination = self.prepare(Path(tmp))
            mirror(source, destination)
            index = json.loads((destination / 'archive-index.json').read_text())
            packed = destination / index['cases/0000']['archive']
            original = packed.read_bytes()
            packed.write_bytes(original + b'changed')
            with self.assertRaisesRegex(ValueError, 'Archive bytes changed'):
                verify(destination)
            packed.write_bytes(original)
            audit = json.loads((destination / 'audit.json').read_text())
            audit['artifact_sha256']['cases/0000/prediction.json'] = 'wrong'
            (destination / 'audit.json').write_text(json.dumps(audit))
            with self.assertRaisesRegex(ValueError, 'Audited file changed'):
                verify(destination)


if __name__ == '__main__':
    unittest.main()
