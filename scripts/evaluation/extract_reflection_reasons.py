"""Extract selected published-update justifications from verified local archives."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path

SELECTIONS = [
    ('moe-feedback-correctness-only-r02-trainseed2-ctx64k', 27, 'This suggests a possible misalignment between the system\'s diagnostic criteria and the radiology report.'),
    ('moe-feedback-correctness-only-r02-trainseed2-ctx64k', 29, 'The current skill lacks specificity about location and definitive signs, leading to a false positive diagnosis.'),
    ('moe-self-64k-seed1', 101, 'The case demonstrates that the skill exists but was not invoked.'),
    ('moe-self-64k-seed1', 124, 'The key evidence is the documented lipase level of 147 IU/L, which is >8× ULN (ULN = 60 IU/L), satisfying the biochemical criteria for acute pancreatitis.'),
    ('moe-score-only-seed1', 130, 'The skill should be revised to emphasize that lipase elevation must be confirmed, and the absence of such elevation precludes the diagnosis regardless of symptoms.'),
    ('moe-score-only-seed1', 154, 'Its retention does not provide unique value beyond what is already available.'),
    ('moe-feedback-correctness-only-r02-trainseed2-ctx64k', 72, 'The correct diagnosis is cholestatic liver disease, likely drug-induced (Ciprofloxacin).'),
    ('moe-feedback-correctness-only-r02-trainseed2-ctx64k', 135, 'To maintain the library size, the least directly applicable skill must be replaced.'),
    ('moe-feedback-correctness-only-r02-trainseed2-ctx64k', 242, 'This highlights a need to clarify the distinction between skill-based guidance and tool calls.'),
    ('moe-feedback-correctness-only-r02-trainseed2-ctx64k', 249, 'A reusable skill should mandate explicit validation of abnormal CBC values when diagnosing inflammatory conditions, even if the values are clearly abnormal.'),
    ('moe-feedback-gold-r02-trainseed2-ctx64k', 211, 'Instead, the existing `diagnose-cholecystitis-with-impacted-stone` should be improved to explicitly state that neck obstruction overrides pancreatitis diagnoses, even with elevated LFTs.'),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Archive verification requires assertions; do not use -O')
    rows = []
    for name, case, excerpt in SELECTIONS:
        root = args.runs_root / name
        index = json.loads((root / 'archive-index.json').read_text())
        record = index[f'steps/{case - 1:04d}']
        archive = root / record['archive']
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == record['sha256']
        with tarfile.open(archive) as tar:
            raw = tar.extractfile('./proposal.json').read()
            proposal = json.loads(raw)
            step = json.loads(tar.extractfile('./step.json').read())
            selected = json.loads(tar.extractfile('./reflection/selected.json').read())
            candidate = json.loads(tar.extractfile(f"./reflection/attempts/{selected['validation_id']}/proposal.json").read())
            assert proposal == candidate
        assert step['training_cases'] == case and step['update_status'] == 'accepted'
        assert excerpt in proposal['rationale']
        if case in (27, 29):
            history = args.output.parent / 'skill-history'
            history.mkdir(exist_ok=True)
            change = next(c for c in proposal['changes'] if c['name'] == 'classic-imaging-interpretation')
            version = step['version_after']
            content = (
                f"# Learning run 2 · correctness-only · v{version}\n\n"
                f"Skill: `classic-imaging-interpretation` · Training case {case} · "
                f"v{step['version_before']}→v{version}.\n\n"
                "Verbatim description and body from the accepted, selected proposal. "
                "This is a historical model-generated instruction, not clinical guidance.\n\n"
                f"## Description\n\n{change['description']}\n\n"
                f"## Instructions\n\n{change['body']}\n\n"
                f"## Agent's stated reason (excerpt)\n\n> {excerpt}\n\n"
                f"Archive SHA-256: `{record['sha256']}`\n\n"
                f"Proposal SHA-256: `{hashlib.sha256(raw).hexdigest()}`\n"
            )
            (history / f'learning-run-2-correctness-only-v{version}-classic-imaging.md').write_text(content)
        rows.append({
            'source_run': name, 'training_case': case,
            'version_before': step['version_before'], 'version_after': step['version_after'],
            'solve_status': step['solve_status'], 'correct': step['correct'],
            'archive_sha256': record['sha256'], 'proposal_sha256': hashlib.sha256(raw).hexdigest(),
            'rationale_excerpt': excerpt,
            'changes': [{'action': c['action'], 'name': c['name']} for c in proposal['changes']],
            **({'selected_skill_content': [c for c in proposal['changes'] if c['name'] == 'classic-imaging-interpretation']} if case in (27, 29) else {}),
        })
    args.output.write_text(json.dumps({'scope': 'Post-hoc selected verbatim excerpts from accepted proposals. These are agent claims, not independently verified clinical explanations.', 'records': rows}, indent=2) + '\n')


if __name__ == '__main__':
    main()
