"""Create an exact-size deterministic split, retaining whole patient groups.

Unlike the historical one-admission-per-patient sampler, this includes repeat
admissions within a partition, while prohibiting patient overlap across partitions.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from clinical_skill_loop.data.archive import CDMArchive


def make_grouped_split(cases, train, holdout, seed):
    if train < 1 or holdout < 1 or train + holdout != len(cases):
        raise ValueError('Positive train/holdout sizes must cover every archive admission')
    if len({c.admission_id for c in cases}) != len(cases):
        raise ValueError('Duplicate admission IDs')
    groups = defaultdict(list)
    for case in sorted(cases, key=lambda c: c.admission_id):
        if not case.patient_id:
            raise ValueError('Patient ID is required')
        groups[case.patient_id].append(case)
    patient_order = sorted(groups)
    rng = random.Random(seed)
    rng.shuffle(patient_order)
    # Deterministic subset sum: preserve groups and hit the exact admission count.
    # First-discovered solutions follow the seeded patient order; labels are unused.
    reachable = {0: None}
    for patient in patient_order:
        size = len(groups[patient])
        for count in sorted(tuple(reachable), reverse=True):
            new_count = count + size
            if new_count <= train and new_count not in reachable:
                reachable[new_count] = (count, patient)
        if train in reachable:
            break
    if train not in reachable:
        raise ValueError('Exact training admission count is impossible with whole patient groups')
    selected = set()
    count = train
    while count:
        count, patient = reachable[count]
        selected.add(patient)
    partitions = {
        'train': [asdict(c) for p in patient_order if p in selected for c in groups[p]],
        'holdout': [asdict(c) for p in patient_order if p not in selected for c in groups[p]],
    }
    for rows in partitions.values():
        rng.shuffle(rows)
    result = dict(schema_version=1, seed=seed,
        strategy='seeded-patient-groups-exact-admission-count-subset-sum-v1',
        admission_unit='hospital-admission', patient_disjoint=True,
        allow_repeat_patients_within_partition=True, excluded_repeat_admissions=0,
        unused_patient_count=0, **partitions)
    result['counts'] = {name: dict(admissions=len(rows),
        patients=len({r['patient_id'] for r in rows}),
        pathologies=dict(sorted(Counter(r['pathology'] for r in rows).items())))
        for name, rows in partitions.items()}
    return result


def validate_grouped_split(cases, result):
    expected = {c.admission_id: asdict(c) for c in cases}
    rows = result['train'] + result['holdout']
    ids = [r['admission_id'] for r in rows]
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        raise ValueError('Split must contain every admission exactly once')
    if any(expected[r['admission_id']] != r for r in rows):
        raise ValueError('Split metadata differs from archive')
    if {r['patient_id'] for r in result['train']} & {r['patient_id'] for r in result['holdout']}:
        raise ValueError('Patient overlap across partitions')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--train', type=int, default=1000)
    parser.add_argument('--holdout', type=int, default=1400)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    archive = CDMArchive(args.archive)
    audit = archive.audit()  # Verify all supplied dataset member checksums.
    cases = archive.index()
    result = make_grouped_split(cases, args.train, args.holdout, args.seed)
    validate_grouped_split(cases, result)
    if result != make_grouped_split(list(reversed(cases)), args.train, args.holdout, args.seed):
        raise ValueError('Split depends on archive iteration order')
    result['archive_sha256'] = audit['archive_sha256']
    result['verified_member_checksums'] = audit['verified_member_checksums']
    result['generator_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    payload = json.dumps(result, indent=2, sort_keys=True) + '\n'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        if args.output.read_text() != payload:
            raise ValueError('Output already exists with different contents; use a new path')
    else:
        with args.output.open('x') as stream:
            stream.write(payload)
    print(json.dumps(dict(output=str(args.output), seed=args.seed, counts=result['counts'],
        shared_patients=0, sha256=hashlib.sha256(payload.encode()).hexdigest()), indent=2))


if __name__ == '__main__':
    main()
