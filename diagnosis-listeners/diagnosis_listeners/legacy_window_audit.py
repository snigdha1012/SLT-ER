"""Read-only validation of historical teacher/student window artifacts."""
import json
from pathlib import Path
from .core import LABELS, digest, parse_json

def validate_proposal(proposal, payload):
    if not isinstance(proposal.get('advice_assessment'), str) or not proposal['advice_assessment'].strip():
        raise ValueError('Student must assess teacher advice')
    rules = proposal.get('rules')
    if not isinstance(rules, list) or not 1 <= len(rules) <= 4:
        raise ValueError('Student must submit one to four rules')
    available = {e['id']: e for e in payload['evidence']}
    classes = {c['gold_label'] for c in payload['cases']}
    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError('Invalid student rule')
        label = rule.get('disease_class')
        if label not in LABELS or label not in classes:
            raise ValueError(f'Invalid rule class {label!r}; choose one class from {sorted(classes)}')
        for field in ('instruction', 'rationale'):
            if not isinstance(rule.get(field), str) or not rule[field].strip():
                raise ValueError(f'Missing rule {field}')
        ids = rule.get('evidence_ids')
        if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i in available for i in ids):
            raise ValueError(f'Student rule cites unavailable evidence: {ids!r}')
        if not any(available[i]['gold_label'] == label for i in ids):
            cited = sorted({available[i]['gold_label'] for i in ids})
            raise ValueError(f'Rule for {label} cites only cases labeled {cited}; '
                             f'include at least one evidence ID from a {label} case')
    return rules


def published_rules(proposal, payload, folder):
    submitted = validate_proposal(proposal, payload)
    return [dict(disease_class=r['disease_class'], instruction=r['instruction'], evidence_ids=r['evidence_ids'],
        rationale=r['rationale'], supervision='gold-supervised', provenance=str(folder / 'input.json'),
        teacher_advice=str(folder / 'teacher-advice.json'), advice_assessment=proposal['advice_assessment'])
        for r in submitted]


def validate_window_commit(result, payload, before, folder, max_skills):
    if result['status'] == 'published':
        rules = published_rules(result['student_proposal'], payload, folder)
        expected = (before + rules)[-max_skills:]
    elif result['status'] == 'skipped':
        rules, expected = [], before
        if not result.get('error') or not result.get('reason') or result.get('student_format_repairs') != 2:
            raise ValueError('Skipped window is missing its validation failure record')
        # Prove that every rejected attempt was invalid; never silently discard valid output.
        for attempt in range(3):
            artifact = json.loads((folder / f'student-attempt-{attempt:02d}.json').read_text())
            if not artifact.get('validation_error'):
                raise ValueError('Skipped window lacks rejected student submissions')
            try:
                proposal = parse_json(artifact['response'].get('content') or '')
                validate_proposal(proposal, payload)
            except (ValueError, TypeError, KeyError):
                continue
            raise ValueError('Skipped window contains a valid student submission')
    else:
        raise ValueError('Unknown window commit status')
    if result['rules'] != rules or result['skills_after'] != expected:
        raise ValueError('Only validated student rules may change skills')
    return rules


def audit_window(folder, items, root, before, after, update, max_skills):
    folder = Path(folder)
    result = json.loads((folder / 'result.json').read_text())
    from .windows import window_payload, boundary_update
    payload = window_payload(items, root, before)
    expected_hash = digest(dict(payload=payload, skills=before))
    if result['context_hash'] != expected_hash or result['cases'] != [i['case'] for i in items]:
        raise ValueError('Window cases or frozen context mismatch')
    advice = json.loads((folder / 'teacher-advice.json').read_text())
    if advice['context_hash'] != expected_hash or not isinstance(advice.get('advice'), str) or not advice['advice'].strip():
        raise ValueError('Teacher advice context mismatch')
    validate_window_commit(result, payload, before, folder, max_skills)
    if result['skills_after'] != after:
        raise ValueError('Only the validated student submission may change skills')
    if (result['skill_hash_before'] != digest(before) or result['skill_hash_after'] != digest(after) or
            json.loads((folder / 'skills-before.json').read_text()) != before or
            json.loads((folder / 'skills-after.json').read_text()) != after):
        raise ValueError('Window skill snapshot mismatch')
    if update != boundary_update(result, folder):
        raise ValueError('Window publication checkpoint mismatch')
    for name, expected in [('teacher', payload), ('student', dict(**payload, teacher_advice=advice['advice']))]:
        messages = json.loads((folder / f'{name}-messages.json').read_text())
        if json.loads(messages[1]['content']) != expected:
            raise ValueError(f'{name} did not receive every case or the expected advice')
    for item in items:
        case = Path(root) / 'cases' / item['case']
        leader = json.loads((case / 'main-agent/result.json').read_text())
        if leader['skill_hash'] != digest(before):
            raise ValueError('Speaker used changed skills inside window')
        ends = [leader['ended_unix']]
        for f in (25, 50, 75):
            r = json.loads((case / f'listener-{f}/result.json').read_text())
            ends.append(r.get('ended_unix', 0))
        if max(ends) > result['started_unix']:
            raise ValueError('Reflection began before all window diagnoses finished')
