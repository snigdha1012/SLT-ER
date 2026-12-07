"""Pure trajectory splitting, citation validation, and consensus rules."""
from collections import Counter
from difflib import SequenceMatcher
import copy
import hashlib
import json
import math

LABELS = ('appendicitis', 'cholecystitis', 'diverticulitis', 'pancreatitis')
FRACTIONS = (0.25, 0.5, 0.75)
CLINICAL_TOOLS = {'physical_examination', 'laboratory_tests', 'imaging'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def tool_name(name):
    return name.rsplit('__', 1)[-1]


def from_attempt(attempt):
    """Only tool-calling rounds are eligible; the final answer is never copied."""
    rounds = []
    for step in attempt['steps']:
        calls = [dict(name=tool_name(c['name']), arguments=c['arguments'], result=c['result'])
                 for c in step.get('tool_calls', []) if tool_name(c['name']) in CLINICAL_TOOLS]
        if calls:
            rounds.append(dict(calls=calls, intermediate_text=step.get('content', ''),
                               intermediate_reasoning=step.get('reasoning', '')))
    return dict(history=attempt['information_received'], rounds=rounds)


def from_events(events, history):
    """Group complete clinical call/results by model step, excluding skill tools."""
    rounds, pending, current, step = [], {}, None, 0
    for event in events:
        kind, data = event['type'], event['data']
        if kind == 'step/start':
            if pending:
                raise ValueError('Unresolved tool calls at step boundary')
            current = None
            step += 1
        elif kind == 'tool/call' and tool_name(data['name']) in CLINICAL_TOOLS:
            if current is None:
                current = dict(calls=[], source_step=step)
                rounds.append(current)
            args = data['arguments']
            call_id = data.get('callId', data.get('id'))
            if not call_id or call_id in pending:
                raise ValueError('Missing or duplicate tool call ID')
            call = dict(name=tool_name(data['name']),
                        arguments=json.loads(args) if isinstance(args, str) else args)
            current['calls'].append(call)
            pending[call_id] = call
        elif kind == 'tool/result':
            message = data.get('message', {})
            call_id = message.get('source', {}).get('callId')
            if call_id in pending:
                pending.pop(call_id)['result'] = message.get('content', [])
    if pending:
        raise ValueError('Incomplete source trajectory')
    return dict(history=history, rounds=rounds)


def make_prefix(trajectory, fraction, include_reasoning=False):
    if fraction not in FRACTIONS:
        raise ValueError('Unsupported fraction')
    n = len(trajectory['rounds'])
    if not n:
        raise ValueError('Source needs at least one completed clinical tool round')
    count = math.ceil(n * fraction)
    evidence = [dict(id='E0000', kind='history', observation=trajectory['history'])]
    calls = []
    intermediate = []
    for round_ in trajectory['rounds'][:count]:
        for call in round_['calls']:
            calls.append(call)
            evidence.append(dict(id=f'E{len(evidence):04d}', kind='tool_result',
                tool=call['name'], arguments=call['arguments'], observation=call['result']))
        if include_reasoning:
            intermediate.append({k: round_[k] for k in ('intermediate_text', 'intermediate_reasoning')
                                 if round_.get(k)})
    return dict(requested_fraction=fraction, source_rounds=n, prefix_rounds=count,
        actual_fraction=count / n, evidence=evidence, replay_calls=calls,
        intermediate=intermediate)


def parse_json(text):
    text = text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError('Expected a JSON object')
    return value


def validate_answer(answer, evidence):
    if answer.get('disease_class') not in LABELS:
        raise ValueError('Invalid disease class')
    if not isinstance(answer.get('diagnosis'), str) or not answer['diagnosis'].strip():
        raise ValueError('Missing diagnosis')
    supporting = answer.get('supporting_evidence')
    if not isinstance(supporting, list) or not supporting:
        raise ValueError('Supporting evidence required')
    available = {e['id']: e for e in evidence}
    quote_errors = []
    for citation in supporting:
        if not isinstance(citation, dict) or citation.get('evidence_id') not in available:
            raise ValueError('Citation references unavailable evidence')
        quote = citation.get('quote')
        source = available[citation['evidence_id']]['observation']
        source = source if isinstance(source, str) else json.dumps(source, ensure_ascii=False)
        if not isinstance(quote, str) or len(quote.strip()) < 3 or quote not in source:
            match = SequenceMatcher(None, quote or '', source, autojunk=False).find_longest_match()
            hint = source[match.b:match.b + match.size].strip()
            quote_errors.append(f"{citation['evidence_id']}: quote is not verbatim. "
                f"A matching exact substring is {hint!r}. Copy an exact short substring from the observation.")
        if not isinstance(citation.get('interpretation'), str) or not citation['interpretation'].strip():
            raise ValueError('Evidence interpretation required')
    if quote_errors:
        raise ValueError(' '.join(quote_errors))
    return answer


def quote_repair_candidate(answer, evidence):
    """Replace invalid string quotes with their complete cited observation.

    Preserve the diagnosis, interpretation, and evidence ID. A full observation
    avoids presenting a coincidental three-letter match as supporting evidence.
    This repairs provenance only; it does not verify clinical support.
    """
    candidate = copy.deepcopy(answer)
    available = {e['id']: e['observation'] for e in evidence}
    for citation in candidate.get('supporting_evidence', []):
        if not isinstance(citation, dict) or citation.get('evidence_id') not in available:
            continue
        source = available[citation['evidence_id']]
        source = source if isinstance(source, str) else json.dumps(source, ensure_ascii=False)
        quote = citation.get('quote')
        if isinstance(quote, str) and quote in source and len(quote.strip()) >= 3:
            continue
        if isinstance(quote, str) and quote.strip():
            citation['quote'] = source
    return candidate


def consensus(listeners, expected=None):
    """Two of the three scheduled listeners must agree; invalid runs do not vote."""
    if len(listeners) != 3:
        raise ValueError('Exactly three listeners required')
    if all(r['status'] == 'not_run' for r in listeners):
        return dict(status='not_run', disease_class=None, votes={}, agreeing_listeners=0,
                    scheduled_listeners=0, valid_listeners=0, agreement_fraction=None,
                    supervision='not-applicable', correct=None, expected_label=None)
    votes = Counter(r['answer']['disease_class'] for r in listeners if r['status'] == 'completed')
    label, count = votes.most_common(1)[0] if votes else (None, 0)
    label = label if count >= 2 else None
    return dict(disease_class=label, votes=dict(votes), agreeing_listeners=count if label else 0,
        scheduled_listeners=3, valid_listeners=sum(votes.values()),
        agreement_fraction=count / 3 if label else 0,
        supervision='gold-verified' if expected is not None else 'consensus-pseudo-label',
        correct=(label == expected) if expected is not None and label else None,
        expected_label=expected)
