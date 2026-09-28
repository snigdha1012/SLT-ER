import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from scripts.evaluation.review_early_imaging_predictions import audited_prediction


class EarlyImagingPredictionReviewTests(unittest.TestCase):
    def test_rehashed_archive_cannot_replace_original_audited_prediction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'case.tar.gz'
            original=json.dumps({'position':16,'score':{'diagnosis':'Epiploic appendagitis'}}).encode()
            audit={'artifact_sha256':{'cases/0016/prediction.json':hashlib.sha256(original).hexdigest()}}
            def write(raw):
                with tarfile.open(path,'w:gz') as archive:
                    entry=tarfile.TarInfo('./prediction.json');entry.size=len(raw)
                    archive.addfile(entry,io.BytesIO(raw))
                return {'cases/0016':{'archive':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}}
            index=write(original)
            self.assertEqual(audited_prediction(root,audit,index,16)['position'],16)
            changed=json.dumps({'position':16,'score':{'diagnosis':'Acute pancreatitis'}}).encode()
            index=write(changed)
            with self.assertRaises(ValueError):audited_prediction(root,audit,index,16)
