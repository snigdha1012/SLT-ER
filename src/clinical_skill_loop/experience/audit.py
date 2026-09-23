"""Audit chronology, frozen retrieval, source provenance, scores, and trace artifacts."""
import argparse
import json
from pathlib import Path
from ..agent.patch import ALLOWED_TOOLS
from ..data.archive import sha256_file
from ..evaluation.diagnosis import score_response, summarize
from ..experiments.serving import validate_phase_connection
from .store import digest, load_snapshot, parse_experience, write_json


def read(path):
    return json.loads(path.read_text())


def check_library(library, split):
    prefix = split['train'][:library['through_case']]
    if library['through_case'] > 800:
        raise ValueError('Training limit exceeded')
    for entry in library['entries']:
        if entry['admission_id'] != prefix[entry['training_case'] - 1]['admission_id']:
            raise ValueError('Experience case does not match training position')


def check_session(root, settings, allowed):
    result = read(root / 'result.json')
    patch = read(root / 'patch.yml')
    validate_phase_connection(patch, result, settings, result['endpoint'])
    events = [json.loads(line) for line in (root / 'events.jsonl').read_text().splitlines()]
    for event in events:
        if event['type'] == 'request/header' and 'tools' in event['data']['header']:
            names = {tool['name'] for tool in event['data']['header']['tools']}
            if names != allowed:
                raise ValueError('Unexpected visible tools')
        if event['type'] == 'tool/call' and event['data']['name'] not in allowed:
            raise ValueError('Unexpected tool call')
    if result['skill_hash_before'] != result['skill_hash_after']:
        raise ValueError('Skills changed in the experience-only condition')
    for directory in ['skills-before/skills', 'skills-after/skills', 'working-skills']:
        if any(p.is_file() for p in (root / directory).rglob('*')):
            raise ValueError('Learned skills were present')
    if not (root / 'trace.md').exists():
        raise ValueError('Readable trace missing')
    return result


def check_diagnosis(root, case, position, library, settings):
    result = check_session(root, settings, ALLOWED_TOOLS | {'mcp__experience__search_experience'})
    prediction = read(root / 'prediction.json')
    if any(prediction.get(k) != v for k, v in result.items()):
        raise ValueError('Prediction differs from session result')
    if prediction['admission_id'] != case['admission_id'] or prediction['position'] != position:
        raise ValueError('Incorrect diagnosis case or position')
    if prediction['expected_label'] != case['pathology']:
        raise ValueError('Incorrect expected diagnosis')
    expected = score_response(prediction['final_response'], case['pathology'])
    if prediction['status'] != 'completed': expected['correct'] = False
    if prediction['score'] != expected:
        raise ValueError('Recorded score differs from fixed scorer')
    if load_snapshot(root / 'experience-before.json') != library:
        raise ValueError('Diagnosis used a different experience snapshot')
    records = root / 'retrievals.jsonl'
    if records.exists():
        entries = {e['training_case']: e for e in library['entries']}
        for line in records.read_text().splitlines():
            retrieval = json.loads(line)
            if retrieval['snapshot_sha256'] != library['sha256'] or retrieval['through_case'] != library['through_case']:
                raise ValueError('Retrieval used a different snapshot')
            if len(retrieval['results']) > 10:
                raise ValueError('Too many retrieved experiences')
            for item in retrieval['results']:
                entry = entries[item['training_case']]
                if any(item.get(k) != v for k, v in entry['experience'].items()):
                    raise ValueError('Retrieved text differs from frozen experience')
    return prediction


def audit(root, split_path):
    manifest = read(root / 'manifest.json')
    split = read(split_path)
    if sha256_file(split_path) != manifest['split_sha256']:
        raise ValueError('Split differs from recorded manifest')
    if {c['patient_id'] for c in split['train']} & {c['patient_id'] for c in split['holdout']}:
        raise ValueError('Training and holdout patients overlap')
    source = Path(__file__).resolve().parents[1]
    for relative, expected in manifest['source_sha256'].items():
        if sha256_file(source / relative) != expected:
            raise ValueError(f'Source changed: {relative}')
    if digest((root / 'diagnosis-prompt.md').read_text()) != manifest['prompt_sha256']:
        raise ValueError('Diagnosis prompt hash mismatch')
    results = []
    if manifest['mode'] == 'train':
        previous = load_snapshot(root / 'snapshots/after-0000.json')
        if previous['entries'] or previous['through_case'] != 0:
            raise ValueError('Training did not start empty')
        steps = sorted(root.glob('steps/*/step.json'))
        for position, path in enumerate(steps):
            step = read(path); directory = path.parent; case = split['train'][position]
            if step['training_case'] != position + 1 or step['admission_id'] != case['admission_id']:
                raise ValueError('Training order changed')
            if step['before_sha256'] != previous['sha256']:
                raise ValueError('Broken experience chain')
            results.append(check_diagnosis(directory / 'solve', case, position, previous, manifest['settings']))
            feedback = check_session(directory / 'summary', manifest['summary_settings'], set())
            current = load_snapshot(root / 'snapshots' / f'after-{position+1:04d}.json')
            check_library(current, split)
            if current['sha256'] != step['after_sha256'] or current['through_case'] != position + 1:
                raise ValueError('Incorrect post-case snapshot')
            count = len(previous['entries'])
            if current['entries'][:count] != previous['entries']:
                raise ValueError('Historical experience was modified')
            if step['published']:
                if feedback['status'] != 'completed' or len(current['entries']) != count + 1:
                    raise ValueError('Invalid published experience')
                entry = current['entries'][-1]
                if entry['experience'] != parse_experience(feedback['final_response']):
                    raise ValueError('Experience differs from summary answer')
                if entry['source_prediction_sha256'] != sha256_file(directory / 'solve/prediction.json'):
                    raise ValueError('Experience source hash mismatch')
            elif current['entries'] != previous['entries']:
                raise ValueError('Rejected summary changed the library')
            previous = current
        summary = read(root / 'summary.json')
        if summary['training_cases'] != len(steps) or summary['experiences'] != len(previous['entries']):
            raise ValueError('Training summary count mismatch')
    else:
        library = load_snapshot(root / 'experience-library.json'); check_library(library, split)
        if library['sha256'] != manifest['snapshot_sha256']:
            raise ValueError('Evaluation library changed')
        for position, case in enumerate(split['holdout']):
            results.append(check_diagnosis(root / 'cases' / f'{position:04d}', case, position, library, manifest['settings']))
        if len(results) != 400:
            raise ValueError('Incomplete 400-case evaluation')
        summary = read(root / 'summary.json')
        if any(summary[k] != v for k, v in summarize(results).items()):
            raise ValueError('Evaluation summary differs from case scores')
        if read(root / 'timing.json')['summary_sha256'] != sha256_file(root / 'summary.json'):
            raise ValueError('Timing belongs to a different summary')
    if len({r['session_id'] for r in results}) != len(results):
        raise ValueError('Reused diagnosis sessions')
    hashes = {str(p.relative_to(root)): sha256_file(p) for p in root.rglob('*')
              if p.is_file() and '.runtime' not in p.parts and p.name != 'audit.json'}
    report = dict(status='passed', mode=manifest['mode'], cases=len(results), artifact_sha256=hashes,
                  scope='Recorded source, patient split, chronology, session tools, frozen retrieved text, scores, timing and artifacts; not clinical quality of advice')
    write_json(root / 'audit.json', report)
    return {k: v for k, v in report.items() if k != 'artifact_sha256'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--split', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.run, args.split)))
