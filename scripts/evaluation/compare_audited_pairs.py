"""Compare explicitly specified audited seed pairs without pooling cohorts.

The specification names groups, exact published manifest/audit hashes and
preselected contrasts. Missing historical records must be declared unavailable;
read failures or inconsistent metadata are errors, never silently dropped.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import (read, digest, read_audited_run, require,
    case_metrics, condition_summary)


def read_reference(root):
    """Prefer audited expanded records, including restored historical runs.

    Restored directories can retain an archive index after the archive copies
    have moved. Expanded predictions and events still have to match every
    original audit hash; partial or corrupted expansions are never accepted.
    """
    if not (root / 'cases/0000/prediction.json').exists() and (root / 'archive-index.json').exists():
        return read_audited_run(root)
    manifest, raw, audit = (read(root / name) for name in
                            ['manifest.json', 'summary.json', 'audit.json'])
    require(len(manifest['cases']) == raw['cases'] == audit['verified_cases']
            == audit['unique_sessions'] == 400, 'Incomplete expanded evaluation')
    require(audit['patient_overlap'] == audit['skill_changes'] == raw['skill_changes'] == 0,
            'Patient isolation or frozen-library audit failed')
    require(raw['manifest_sha256'] == audit['manifest_sha256'] == digest(root / 'manifest.json'),
            'Expanded manifest differs from audit')
    rows = []
    for position in range(400):
        relative = f'cases/{position:04d}'
        folder = root / relative
        for filename in ['prediction.json', 'events.jsonl']:
            require(digest(folder / filename) == audit['artifact_sha256'][relative + '/' + filename],
                    'Expanded case differs from audited bytes')
        row = case_metrics(folder)
        require(row['position'] == position
                and row['label'] == manifest['cases'][position]['pathology'], 'Case order changed')
        rows.append(row)
    summary = condition_summary(rows)
    require(summary['correct'] == raw['correct'], 'Expanded summary score mismatch')
    timing = read(root / 'timing.json')
    require(timing['status'] == 'completed'
            and timing['summary_sha256'] == digest(root / 'summary.json'), 'Timing mismatch')
    return {'manifest': manifest, 'rows': rows, 'summary': summary, 'timing': timing,
            'manifest_sha256': digest(root / 'manifest.json'),
            'audit_sha256': digest(root / 'audit.json'), 'archive_index_sha256': None}


def validate_reference(run, record, config, cases, split_hash, archive_hash, scorer_hash):
    manifest = run['manifest']
    for key in ['manifest_sha256', 'audit_sha256']:
        require(run[key] == record[key], f'Wrong recorded evaluation: {key}')
    require(manifest['cases'] == cases and manifest['split_sha256'] == split_hash,
            'Patient cohort or order changed')
    require(manifest['archive_sha256'] == archive_hash, 'Data archive changed')
    require(manifest['metric'] == 'single-final-JSON-primary-diagnosis-v2'
            and manifest['source_sha256']['evaluation/diagnosis.py'] == scorer_hash,
            'Diagnosis scorer changed')
    require(manifest['partition'] == 'holdout' and manifest['feedback'] == 'none',
            'Comparison requires feedback-free holdout evaluations')
    require(manifest['settings'] == asdict(config.agent)
            and manifest['model_revision'] == config.model_revision, 'Diagnosis settings changed')
    prompt = render_prompt(config.prompt_template, config.agent)
    require(manifest['prompt_sha256'] == hashlib.sha256(prompt.encode()).hexdigest(),
            'Diagnosis prompt changed')
    require(record['seed'] in (0, 1) and manifest['serving']['engine_seed'] == record['seed'],
            'Inference seed changed')
    if record['library_sha256'] is None:
        require(manifest['skills'] == 'empty-frozen' and 'skill_manifest' not in manifest,
                'Empty reference contains skills')
    else:
        require(manifest.get('skill_manifest', {}).get('tree_sha256') == record['library_sha256'],
                'Wrong frozen skill library')
    require(run['summary']['correct'] == record['correct'] and run['summary']['cases'] == 400,
            'Recorded score or denominator changed')


def compare(specification, repo):
    require(specification['schema_version'] == 1, 'Unsupported specification')
    require(specification['bootstrap'] == {'resamples': 5000, 'seed': 20260924},
            'Undeclared bootstrap settings')
    groups, metadata, unavailable = {}, {}, {}
    for name, group in specification['groups'].items():
        if group.get('status') == 'unavailable':
            require(bool(group.get('reason')) and 'runs' not in group,
                    'Unavailable group requires a reason and no partial seed pair')
            unavailable[name] = group['reason']
            continue
        records = group['runs']
        require(len(records) == 2 and {r['seed'] for r in records} == {0, 1},
                'Each group needs both distinct inference seeds')
        require(len({r['library_sha256'] for r in records}) == 1,
                'Seed pair uses different frozen libraries')
        split_path, config_path = repo / group['split'], repo / group['config']
        require(digest(split_path) == group['split_sha256'], 'Specified split changed')
        require(digest(config_path) == group['config_sha256'], 'Specified config changed')
        config = load_config(config_path)
        split = read(split_path)
        cases = split['holdout']
        rows, provenance = {}, []
        for record in records:
            run = read_reference(Path(record['path']))
            validate_reference(run, record, config, cases, group['split_sha256'],
                split['archive_sha256'], digest(repo / 'src/clinical_skill_loop/evaluation/diagnosis.py'))
            rows[record['seed']] = run['rows']
            provenance.append({k: record[k] for k in
                ['seed', 'manifest_sha256', 'audit_sha256', 'library_sha256', 'correct']})
        groups[name] = rows
        metadata[name] = {'split_sha256': group['split_sha256'],
            'config_sha256': group['config_sha256'], 'runs': provenance}
    results = {}
    for contrast in specification['contrasts']:
        name, reference, candidate = (contrast[k] for k in ['name', 'reference', 'candidate'])
        require(name not in results and reference != candidate, 'Duplicate or self comparison')
        require(reference in specification['groups'] and candidate in specification['groups'],
                'Undefined comparison group')
        missing = {g: unavailable[g] for g in [reference, candidate] if g in unavailable}
        if missing:
            results[name] = {'status': 'unavailable', 'reference': reference,
                'candidate': candidate, 'missing_groups': missing}
            continue
        require(metadata[reference]['split_sha256'] == metadata[candidate]['split_sha256']
                and metadata[reference]['config_sha256'] == metadata[candidate]['config_sha256'],
                'Cannot pair different cohorts or diagnosis budgets')
        results[name] = {'status': 'complete', 'reference': reference, 'candidate': candidate,
            **paired_seeds(groups[reference], groups[candidate], 5000, 20260924)}
    return {'schema_version': 1, 'groups': metadata, 'unavailable_groups': unavailable,
        'contrasts': results, 'notes': [
            'Each contrast is candidate minus reference; both seeds remain together per patient.',
            'Intervals condition on frozen libraries, not independent learning trajectories.',
            'All specified contrasts are retained; unavailable history has no manufactured interval.',
            'Historical deployment may differ. No multiplicity adjustment is applied.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('specification', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = compare(read(args.specification), Path(__file__).resolve().parents[2])
    result['specification_sha256'] = digest(args.specification)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
