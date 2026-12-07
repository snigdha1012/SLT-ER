"""Run against saved training cases, without modifying the original repository."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
import time

from .client import Client
from .core import LABELS, digest, from_attempt, from_events
from .runner import run_case, run_listener, write
from .reporting import fraction_report


def report(records, output):
    rows = ['| Case | Gold class | Source answer | 25% listener | 50% listener | 75% listener | Consensus | Correct | Skill update |',
            '|---|---|---|---|---|---|---|---|---|']
    for r in records:
        labels = [x.get('answer', {}).get('disease_class', 'ERROR') for x in r['listeners']]
        c = r['consensus']
        rows.append('| ' + ' | '.join([r['case'], r['gold'], r['source_label'] or 'unclassified',
            *labels, (c['disease_class'] or 'abstain') + f" ({c['agreeing_listeners']}/3)",
            'yes' if r['evaluation']['consensus_correct'] else 'no', r['skill_update']['status']]) + ' |')
    metrics = dict(cases=len(records), consensus_correct=sum(r['evaluation']['consensus_correct'] for r in records),
        consensus_abstentions=sum(r['consensus']['disease_class'] is None for r in records),
        valid_listeners=sum(x['status'] == 'completed' for r in records for x in r['listeners']),
        scheduled_listeners=3 * len(records), published_updates=sum(r['skill_update']['status'] == 'published' for r in records),
        listener_correct_by_fraction={str(f): sum(r['evaluation']['listener_correct'][i] for r in records)
                                      for i, f in enumerate((25, 50, 75))},
        listener_source_agreement_by_fraction={str(f): sum(
            r['listeners'][i].get('answer', {}).get('disease_class') == r['source_label'] for r in records)
            for i, f in enumerate((25, 50, 75))})
    write(output / 'summary.json', metrics)
    (output / 'results.md').write_text('\n'.join(rows) + '\n\n' +
        'These are pilot training-case results, not a holdout estimate of skill improvement. '
        'Evidence citations are provenance checks, not proof of causal importance.\n')
    def cell(value):
        return str(value).replace('|', '\\|').replace('\n', ' ')
    evidence_rows = ['| Case | Prefix | Final class | Cited evidence and interpretation |',
                     '|---|---|---|---|']
    for r in records:
        for fraction, listener in zip((25, 50, 75), r['listeners']):
            answer = listener.get('answer', {})
            citations = '; '.join(f"{e['evidence_id']}: {e['quote']} — {e['interpretation']}"
                for e in answer.get('supporting_evidence', []))
            evidence_rows.append('| ' + ' | '.join(map(cell, [r['case'], f'{fraction}%',
                answer.get('disease_class', 'ERROR'), citations])) + ' |')
    (output / 'evidence.md').write_text('\n'.join(evidence_rows) + '\n')
    correct_evidence = []
    for r in records:
        for fraction, listener in zip((25, 50, 75), r['listeners']):
            if listener.get('answer', {}).get('disease_class') == r['gold']:
                cited = listener['answer']['supporting_evidence']
                ids = {e['evidence_id'] for e in cited}
                correct_evidence.append(dict(case=r['case'], fraction=fraction,
                    disease_class=r['gold'], citations=cited,
                    observations=[e for e in listener['evidence'] if e['id'] in ids]))
    write(output / 'correct-evidence.json', dict(purpose='Posthoc evaluation only; never supplied to consensus-only reflection',
                                               correct_listener_evidence=correct_evidence))
    adapted = []
    for r in records:
        listeners = [{**listener, 'artifact': str(output / 'cases' / r['case'] /
                      f'listener-{fraction}' / 'result.json')}
                     for fraction, listener in zip((25, 50, 75), r['listeners'])]
        adapted.append({**r, 'partition': 'train', 'listeners': listeners,
                        'source_status': 'completed' if r['source_label'] else 'error'})
    fraction_report(adapted, output, complete=(output / 'complete.json').exists())
    return metrics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--clinical-repo', type=Path, required=True)
    p.add_argument('--source-run', type=Path, required=True)
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--case-id', action='append', required=True, help='Saved case folder, repeatable')
    p.add_argument('--endpoint', default='http://127.0.0.1:20977/v1')
    p.add_argument('--model', default='Qwen/Qwen3-4B')
    p.add_argument('--max-steps', type=int, default=8)
    p.add_argument('--max-tokens', type=int, default=4096)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--feedback-mode', choices=['gold-supervised', 'consensus', 'gold-verified'], default='gold-supervised')
    p.add_argument('--no-learning', action='store_true')
    p.add_argument('--include-intermediate-reasoning', action='store_true')
    p.add_argument('--generate-sources', action='store_true',
                   help='Collect new leader traces with at least four separate tool rounds for distinct checkpoints')
    p.add_argument('--serving-record', type=Path, help='GPU service process.json for runtime provenance')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--resume', action='store_true', help='Explicitly resume after confirming the prior runner exited')
    a = p.parse_args()
    if not 1 <= a.max_steps <= 40 or not 1 <= a.max_tokens <= 16384:
        p.error('Invalid generation budgets')
    if a.generate_sources and a.max_steps < 4:
        p.error('Source collection needs at least four tool rounds')
    sys.path.insert(0, str(a.clinical_repo.resolve() / 'src'))
    from clinical_skill_loop.agent.tools import ClinicalTools, ObservationRepository
    from clinical_skill_loop.outcome_guided.student import TOOL_SCHEMAS
    from clinical_skill_loop.data.archive import CDMArchive, sha256_file

    source_manifest = json.loads((a.source_run / 'manifest.json').read_text())
    if source_manifest.get('partition') != 'train' and not a.no_learning:
        p.error('Learning requires an explicitly identified training run; use --no-learning for holdout')
    if len(set(a.case_id)) != len(a.case_id):
        p.error('Duplicate cases')
    for case_id in a.case_id:
        if Path(case_id).name != case_id or case_id in {'.', '..'}:
            p.error('Case IDs must be folder names')
    if a.resume:
        old_manifest = json.loads((a.output / 'manifest.json').read_text())
        comparable = {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items() if k != 'resume'}
        saved = {k: v for k, v in old_manifest['arguments'].items() if k != 'resume'}
        if comparable != saved:
            p.error('Resume arguments differ from the original run')
        if (a.output / 'complete.json').exists():
            p.error('Run is already complete')
    else:
        a.output.mkdir(parents=True, exist_ok=False)
    archive = CDMArchive(a.archive)
    archive_hash = sha256_file(a.archive)
    # Record the actual archive; cross-check labels and history independently of saved predictions.
    index = {c.admission_id: c.pathology for c in archive.index()}
    observations = ObservationRepository(archive)
    source_files = {str(x.relative_to(Path(__file__).parent)): hashlib.sha256(x.read_bytes()).hexdigest()
                    for x in Path(__file__).parent.glob('*.py')}
    if a.resume and source_files != old_manifest['code_sha256']:
        raise ValueError('Resume would change code; use a fresh output directory for the revised protocol')
    client = Client(a.endpoint, a.model, a.output, a.max_tokens, resume=a.resume)
    manifest = dict(protocol='partial-diagnosis-listeners-v1',
        arguments={k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()},
        model=a.model, endpoint=a.endpoint, hostname=__import__('socket').gethostname(),
        archive_sha256=archive_hash, source_manifest_sha256=sha256_file(a.source_run / 'manifest.json'),
        clinical_commit=subprocess.check_output(['git', '-C', str(a.clinical_repo), 'rev-parse', 'HEAD'], text=True).strip(),
        code_sha256=source_files, started_unix=time.time(),
        serving_record=json.loads(a.serving_record.read_text()) if a.serving_record else None,
        listener_fractions=[0.25, 0.5, 0.75], sequential=True,
        split_policy='ceil(completed clinical tool rounds * fraction)',
        source_collection_min_rounds=4 if a.generate_sources else None,
        feedback_mode=a.feedback_mode, gold_visible_to_listeners=False,
        gold_visible_to_updater=a.feedback_mode in {'gold-supervised', 'gold-verified'})
    write(a.output / ('resume-manifest.json' if a.resume else 'manifest.json'), manifest)
    skills, records = [], []
    if a.resume and (a.output / 'records.json').exists():
        records = json.loads((a.output / 'records.json').read_text())
        if [r['case'] for r in records] != a.case_id[:len(records)]:
            raise ValueError('Completed records are not a prefix of the requested cases')
        if records:
            skills = json.loads((a.output / 'cases' / records[-1]['case'] / 'skills-after.json').read_text())
    for case_number, case_id in enumerate(a.case_id):
        if case_number < len(records):
            continue
        if a.resume:
            for section in ('sources', 'cases'):
                partial = a.output / section / case_id
                if partial.exists():
                    retained = a.output / 'interrupted' / str(time.time_ns()) / section / case_id
                    retained.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(partial), str(retained))
        folder = a.source_run / 'cases' / case_id
        record_path = folder / ('record.json' if (folder / 'record.json').exists() else 'prediction.json')
        record = json.loads(record_path.read_text())
        admission = str(record['admission_id'])
        expected = record.get('reference_diagnosis', record.get('expected_label'))
        if expected not in LABELS or index.get(admission) != expected:
            raise ValueError('Case label does not match the archive')
        case_observations = observations.get(admission)
        factory = lambda: ClinicalTools(case_observations)
        if (folder / 'attempt.json').exists():
            attempt = json.loads((folder / 'attempt.json').read_text())
            trajectory = from_attempt(attempt)
            source_label = record['score'].get('predicted_label')
        else:
            trajectory = from_events(map(json.loads, (folder / 'events.jsonl').read_text().splitlines()),
                                     'Patient history:\n' + case_observations.history)
            source_label = record['score'].get('predicted_label')
        if trajectory['history'].removeprefix('Patient history:\n') != case_observations.history:
            raise ValueError('Source history differs from archive')
        if a.generate_sources:
            initial = dict(requested_fraction=0, source_rounds=0, prefix_rounds=0, actual_fraction=0,
                evidence=[dict(id='E0000', kind='history', observation=trajectory['history'])],
                replay_calls=[], intermediate=[])
            leader = run_listener(client, initial, factory, TOOL_SCHEMAS, skills,
                a.output / 'sources' / case_id, a.seed + case_number * 1000,
                a.max_steps, leader_min_rounds=4)
            if leader['status'] != 'completed':
                raise RuntimeError(f'Source failed for {case_id}: {leader.get("error")}')
            trajectory = dict(history=trajectory['history'], rounds=leader['rounds'])
            source_label = leader['answer']['disease_class']
        write(a.output / 'trajectories' / f'{case_id}.json', trajectory)
        result, skills = run_case(client, trajectory, factory, TOOL_SCHEMAS, skills,
            a.output / 'cases' / case_id,
            expected=expected if a.feedback_mode == 'gold-verified' else None,
            gold_label=expected if a.feedback_mode == 'gold-supervised' else None,
            include_reasoning=a.include_intermediate_reasoning, max_steps=a.max_steps,
            seed=a.seed + case_number * 1000, learn=not a.no_learning)
        result.update(case=case_id, gold=expected, source_label=source_label,
            evaluation=dict(consensus_correct=result['consensus']['disease_class'] == expected,
                listener_correct=[r.get('answer', {}).get('disease_class') == expected for r in result['listeners']],
                source_correct=source_label == expected))
        write(a.output / 'cases' / case_id / 'evaluation.json', result['evaluation'])
        records.append(result)
        write(a.output / 'records.json', records)
        library = a.output / 'library' / f'after-{case_number + 1:04d}'
        write(library / 'rules.json', skills)
        (library / 'SKILL.md').write_text('---\nname: consensus-diagnosis\ndescription: Diagnostic evidence rules learned from listener consensus.\n---\n\n' +
            '\n\n'.join(f"- [{r['supervision']}] {r['instruction']}" for r in skills) + '\n')
        report(records, a.output)
        print(json.dumps(dict(case=case_id, consensus=result['consensus']['disease_class'],
            correct=result['evaluation']['consensus_correct'], update=result['skill_update']['status'])), flush=True)
    metrics = report(records, a.output)
    write(a.output / 'complete.json', dict(completed_unix=time.time(), summary=metrics, final_skill_hash=digest(skills)))
    print((a.output / 'results.md').read_text(), flush=True)


if __name__ == '__main__':
    main()
