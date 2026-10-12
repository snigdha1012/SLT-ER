"""Bind a new run to the historical archive's actual committed training order."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from clinical_skill_loop.data.archive import CDMArchive, sha256_file
from clinical_skill_loop.data.validation import validate_split


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--historical', type=Path, required=True)
    p.add_argument('--confirmation', type=Path, required=True)
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    with tarfile.open(args.historical) as tar:
        roots = [m.name for m in tar.getmembers() if m.name.count('/') == 1 and m.name.endswith('/manifest.json')]
        if len(roots) != 1:
            raise ValueError('Expected exactly one historical run manifest')
        prefix = roots[0].rsplit('/', 1)[0]
        old = json.load(tar.extractfile(roots[0]))
        steps = json.load(tar.extractfile(prefix + '/steps.json'))
        if len(steps) != 250 or [s['position'] for s in steps] != list(range(250)):
            raise ValueError('Historical run must contain 250 consecutive committed cases')
        cases = old['cases'][:250]
        for i, case in enumerate(cases):
            prediction = json.load(tar.extractfile(f'{prefix}/steps/{i:04d}/solve/prediction.json'))
            if str(prediction['admission_id']) != str(case['admission_id']):
                raise ValueError('Saved case order differs from actual historical predictions')
    confirmation = json.loads(args.confirmation.read_text())
    validate_split(CDMArchive(args.archive), confirmation)
    if cases != confirmation['train'][:250] or len(confirmation['holdout']) != 400:
        raise ValueError('Historical training prefix or confirmation size mismatch')
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'training-order.json').write_text(json.dumps(cases, indent=2) + '\n')
    (args.output / 'confirmation.json').write_bytes(args.confirmation.read_bytes())
    record = {'protocol': 'native-teacher-advice-v1', 'historical_archive_sha256': sha256_file(args.historical),
        'historical_run': prefix, 'historical_data_sha256': old['archive_sha256'],
        'current_data_sha256': confirmation['archive_sha256'], 'historical_split_sha256': old['split_sha256'],
        'confirmation_split_sha256': sha256_file(args.confirmation),
        'training_order_sha256': sha256_file(args.output / 'training-order.json'),
        'training_order_canonical_sha256': hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest(),
        'historical_settings': {k:v for k,v in old.items() if 'settings' in k},
        'historical_engine_seeds': {k: v.get('engine_seed') for k,v in old.items() if 'serving' in k and isinstance(v,dict)},
        'historical_generation_defaults': {k:v.get('generation_defaults') for k,v in old.items() if 'serving' in k and isinstance(v,dict)},
        'planned_training_cases': 250, 'initial_library': 'empty',
        'data_difference': 'Archive bytes differ; case identities, labels and saved order match. User authorized reuse; not asserted byte-identical.',
        'second_historical_run': 'not verified; this preparation covers only the supplied run'}
    (args.output / 'provenance.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
