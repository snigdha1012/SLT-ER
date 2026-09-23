"""Sequential experience accumulation and frozen two-seed evaluation commands."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import time

from ..agent.tools import ObservationRepository
from ..data.archive import CDMArchive, sha256_file
from ..data.validation import validate_split
from ..evaluation.diagnosis import score_response, summarize
from ..experiments.config import load_config
from ..experiments.serving import validate_serving
from .agent import diagnose, summarize_case
from .store import digest, embed, load_snapshot, parse_experience, snapshot, write_json


def read(path):
    return json.loads(path.read_text())


def persist_manifest(path, value):
    if path.exists() and read(path) != value:
        raise ValueError('Resume configuration or source differs from saved manifest')
    if not path.exists():
        write_json(path, value)


def prediction(case, position, directory, repo, endpoint, config, library, embedding_endpoint):
    if (directory / 'prediction.json').exists():
        saved = read(directory / 'prediction.json')
        if saved['admission_id'] != case['admission_id'] or saved['position'] != position:
            raise ValueError('Saved diagnosis belongs to a different case')
        if read(directory / 'experience-before.json')['sha256'] != library['sha256']:
            raise ValueError('Saved diagnosis used a different experience library')
        return saved
    if (directory / 'result.json').exists():
        result = read(directory / 'result.json')
    else:
        result = diagnose(repo.get(case['admission_id']), directory, endpoint, config,
                          library, embedding_endpoint)
    result.update(position=position, admission_id=case['admission_id'], expected_label=case['pathology'])
    result['score'] = score_response(result['final_response'], case['pathology'])
    if result['status'] != 'completed':
        result['score']['correct'] = False
    write_json(directory / 'prediction.json', result)
    return result


def training(args, repo, split, config, editor, embedding):
    root = args.output
    state = snapshot(root / 'snapshots/after-0000.json', [], 0, embedding)
    steps = []
    started = time.time()
    for position, case in enumerate(split['train'][:args.stop_after]):
        number = position + 1
        step = root / 'steps' / f'{position:04d}'
        if (step / 'step.json').exists():
            record = read(step / 'step.json')
            if record['before_sha256'] != state['sha256'] or record['admission_id'] != case['admission_id']:
                raise ValueError('Experience history does not match saved case order')
            state = load_snapshot(root / 'snapshots' / f'after-{number:04d}.json')
            if state['sha256'] != record['after_sha256']:
                raise ValueError('Experience history hash mismatch')
            steps.append(record)
            continue
        if args.stop_file and args.stop_file.exists():
            break
        tick = time.time()
        step.mkdir(parents=True, exist_ok=True)
        result = prediction(case, position, step / 'solve', repo, args.endpoints[0], config,
                            state, args.embedding_endpoint)
        summary_dir = step / 'summary'
        if (summary_dir / 'result.json').exists():
            feedback = read(summary_dir / 'result.json')
        else:
            events = (step / 'solve/trace.md').read_text()
            message = ('Completed training case. Gold is revealed after submission.\n\n'
                       + 'Patient history:\n' + repo.get(case['admission_id']).history
                       + '\n\nEvaluation record:\n' + json.dumps(result, indent=2)
                       + '\n\nFull recorded diagnosis events:\n' + events)
            feedback = summarize_case(summary_dir, args.endpoints[0], editor, message)
        entries = list(state['entries'])
        error = None
        try:
            if feedback['status'] != 'completed':
                raise ValueError(f"Summary session did not complete: {feedback['finish_reason']}")
            experience = parse_experience(feedback['final_response'])
        except (ValueError, TypeError) as exc:
            error = str(exc)
        if error is None:
            # Embedding transport failures stop the runner; do not count them as model failures.
            vector = embed(args.embedding_endpoint, experience['experience_pattern'], embedding)
            entries.append(dict(training_case=number, admission_id=case['admission_id'],
                                experience=experience, vector=vector,
                                source_prediction_sha256=sha256_file(step / 'solve/prediction.json')))
        previous = state['sha256']
        state = snapshot(root / 'snapshots' / f'after-{number:04d}.json', entries, number, embedding)
        record = dict(training_case=number, admission_id=case['admission_id'],
                      before_sha256=previous, after_sha256=state['sha256'],
                      published=error is None, rejection_reason=error,
                      correct=result['score']['correct'], elapsed_seconds=time.time()-tick)
        write_json(step / 'step.json', record)
        steps.append(record)
        write_json(root / 'progress.json', dict(completed=number, experiences=len(entries)))
        print(json.dumps(dict(completed=number, experiences=len(entries))), flush=True)
    result = dict(training_cases=len(steps), experiences=len(state['entries']),
                  rejected_summaries=sum(not s['published'] for s in steps),
                  cumulative_case_seconds=sum(s['elapsed_seconds'] for s in steps),
                  invocation_seconds=time.time()-started, snapshot_sha256=state['sha256'])
    write_json(root / 'summary.json', result)
    return result


def evaluation(args, repo, split, config):
    library = load_snapshot(args.snapshot)
    permitted = {c['admission_id'] for c in split['train'][:library['through_case']]}
    if not 0 < library['through_case'] <= 800:
        raise ValueError('Evaluation library must come from at most 800 training cases')
    if any(e['admission_id'] not in permitted for e in library['entries']):
        raise ValueError('Library contains a case outside the training prefix')
    if len(split['holdout']) != 400:
        raise ValueError('Evaluate all 400 holdout patients')
    snapshot(args.output / 'experience-library.json', library['entries'], library['through_case'], library['embedding'])
    started = time.time()

    def worker(endpoint, assigned):
        return [prediction(case, position, args.output / 'cases' / f'{position:04d}', repo,
                           endpoint, config, library, args.embedding_endpoint)
                for position, case in assigned]

    with ThreadPoolExecutor(max_workers=len(args.endpoints)) as pool:
        tasks = [pool.submit(worker, endpoint, list(enumerate(split['holdout']))[i::len(args.endpoints)])
                 for i, endpoint in enumerate(args.endpoints)]
        results = sorted([r for task in tasks for r in task.result()], key=lambda r: r['position'])
    if len(results) != 400 or len({r['session_id'] for r in results}) != 400:
        raise ValueError('Missing or reused holdout sessions')
    summary = summarize(results)
    summary.update(snapshot_sha256=library['sha256'], manifest_sha256=sha256_file(args.output / 'manifest.json'))
    write_json(args.output / 'summary.json', summary)
    write_json(args.output / 'timing.json', dict(started_unix=started, finished_unix=time.time(),
               wall_seconds=time.time()-started, status='completed',
               scope='holdout cases and summary; model startup excluded',
               summary_sha256=sha256_file(args.output / 'summary.json')))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['train', 'evaluate'])
    parser.add_argument('archive', type=Path)
    parser.add_argument('--split', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=Path('configs/experience/solve.toml'))
    parser.add_argument('--summary-config', type=Path, default=Path('configs/experience/summarize.toml'))
    parser.add_argument('--embedding-identity', type=Path, required=True)
    parser.add_argument('--embedding-endpoint', default='http://127.0.0.1:8011')
    parser.add_argument('--endpoints', nargs='+', required=True)
    parser.add_argument('--serving-manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stop-after', type=int, default=800)
    parser.add_argument('--stop-file', type=Path)
    parser.add_argument('--snapshot', type=Path)
    args = parser.parse_args()
    if not 1 <= args.stop_after <= 800:
        parser.error('Training is capped at 800 cases')
    if not 1 <= len(args.endpoints) <= 6 or len(set(args.endpoints)) != len(args.endpoints):
        parser.error('Use one to six distinct endpoints')
    if args.mode == 'train' and len(args.endpoints) != 1:
        parser.error('Sequential training uses exactly one endpoint')
    if args.mode == 'evaluate' and args.snapshot is None:
        parser.error('Frozen experience snapshot required')
    config = load_config(args.config)
    editor = load_config(args.summary_config)
    split = read(args.split)
    archive = CDMArchive(args.archive)
    validate_split(archive, split)
    embedding = read(args.embedding_identity)
    serving = read(args.serving_manifest)
    for endpoint in args.endpoints:
        validate_serving(serving, config, endpoint)
        if args.mode == 'train':
            validate_serving(serving, editor, endpoint)
    source = Path(__file__).resolve().parents[1]
    manifest = dict(mode=args.mode, split_sha256=sha256_file(args.split),
                    archive_sha256=split['archive_sha256'], settings=asdict(config.agent),
                    summary_settings=asdict(editor.agent), model_revision=config.model_revision,
                    prompt_sha256=digest(config.prompt_template), summary_prompt_sha256=digest(editor.prompt_template),
                    embedding=embedding, retrieval_k=10, retrieval='exact-normalized-dot-product',
                    endpoints=args.endpoints, serving=read(args.serving_manifest),
                    checkpoints=[100,200,400,800], training_limit=800, feedback='score-gold-trajectory',
                    skill_condition='empty', workers_per_endpoint=1,
                    source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                    source_sha256={str(p.relative_to(source)):sha256_file(p) for p in source.rglob('*')
                                   if p.is_file() and '__pycache__' not in p.parts})
    if args.snapshot:
        manifest['snapshot_sha256'] = load_snapshot(args.snapshot)['sha256']
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output / 'manifest.json').exists():
        # Documentation-only commits do not change this run's pinned source.
        manifest['source_commit'] = read(args.output / 'manifest.json')['source_commit']
    persist_manifest(args.output / 'manifest.json', manifest)
    (args.output / 'diagnosis-prompt.md').write_text(config.prompt_template)
    (args.output / 'summary-prompt.md').write_text(editor.prompt_template)
    repo = ObservationRepository(archive)
    result = training(args, repo, split, config, editor, embedding) if args.mode == 'train' else evaluation(args, repo, split, config)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
