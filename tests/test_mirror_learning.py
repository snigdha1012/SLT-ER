import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.experiments.mirror_learning import digest, mirror


class LearningMirrorTests(unittest.TestCase):
    def prepare(self, root):
        source = root / 'source'
        for name in ['steps/0000', 'steps/0001', 'skills/v0', 'skills/v1', 'skills/v2']:
            (source / name).mkdir(parents=True)
            (source / name / 'evidence.txt').write_text(name)
        (source / 'manifest.json').write_text('{}')
        # Restored runtime roots can retain old storage metadata.
        (source / 'archive-index.json').write_text('{"obsolete": {}}')
        (source / 'skills/v0/manifest.json').write_text('{}')
        (source / 'steps/0000/step.json').write_text(json.dumps(
            {'version_before': 0, 'version_after': 1}))
        return source, root / 'destination'

    def test_committed_evidence_round_trip_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, destination = self.prepare(Path(tmp))
            mirror(source, destination)
            index = json.loads((destination / 'archive-index.json').read_text())
            self.assertEqual(set(index), {'steps/0000', 'skills/v0', 'skills/v1'})
            for relative, record in index.items():
                archive = destination / record['archive']
                self.assertEqual(digest(archive), record['sha256'])
                with tarfile.open(archive) as stream:
                    self.assertEqual(stream.extractfile('./evidence.txt').read().decode(), relative)
            with patch('scripts.experiments.mirror_learning.subprocess.run',
                       side_effect=AssertionError('Committed archives must not be rewritten')):
                mirror(source, destination)

    def test_failed_copy_verification_does_not_publish_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, destination = self.prepare(Path(tmp))
            with patch('scripts.experiments.mirror_learning.digest',
                       side_effect=lambda p: 'bad' if p.suffix == '.tmp' else 'good'):
                with self.assertRaisesRegex(RuntimeError, 'verification failed'):
                    mirror(source, destination)
            self.assertFalse((destination / 'archive-index.json').exists())


if __name__ == '__main__':
    unittest.main()
