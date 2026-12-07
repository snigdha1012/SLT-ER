"""Evidence-linked rule consolidation and deterministic class-balanced MMR selection.

Semantic relations are teacher judgments, not inferred from a similarity threshold.
Similarity is used only for diversity ranking in EBRS. Optional FIFO policies
change selection only; candidate append order is immutable introduction age.
"""
import copy
import re

from .core import LABELS, digest

POLICY = 'balanced-evidence-mmr-v1'
SELECTION_POLICIES = {'ebrs': POLICY, 'fifo': 'eligible-fifo-v1',
                      'fifo-balanced': 'eligible-fifo-balanced-v1'}
STRENGTH = {'direct': 1.0, 'indirect': 0.5, 'uncertainty': 0.25}
STOP = set('a an the and or of to in on for with when if is are be by as this that check consider use finding findings evidence'.split())


def normalized(text):
    # Preserve comparison operators and numeric thresholds: >3 and <3 are NOT equivalent.
    return ' '.join(re.findall(r"[a-z0-9]+(?:\.[0-9]+)?|>=|<=|!=|==|>|<|[+−-]", text.lower()))


def rule_id(rule):
    return 'R' + digest([rule['disease_class'], normalized(rule['instruction']),
                         normalized(rule.get('applicability', ''))])[:20]


def tokens(rule):
    return set(normalized(rule['instruction'] + ' ' + rule.get('applicability', '')).split()) - STOP


def similarity(left, right):
    a, b = tokens(left), tokens(right)
    return len(a & b) / len(a | b) if a | b else 0.0


def quality(rule):
    """Bounded support, evidence-strength, applicability score; no recency term.

    A case contributes at most once, using its strongest recorded support grade.
    Grades are teacher assessments, not clinical verification or measured utility.
    """
    by_case = {}
    for source in rule.get('sources', []):
        by_case[source['case_id']] = max(by_case.get(source['case_id'], 0), STRENGTH[source['evidence_strength']])
    if not by_case or not rule.get('applicability', '').strip():
        return 0.0
    n = len(by_case)
    applicability = min(len(set(normalized(rule['applicability']).split()) - STOP) / 6, 1.0)
    return 0.55 * n / (n + 2) + 0.30 * sum(by_case.values()) / n + 0.15 * applicability


def select(candidates, per_class=30, relevance_weight=0.7, selection_policy=POLICY):
    if not 1 <= per_class <= 30:
        raise ValueError('Rule cap must be between 1 and 30 per class')
    if selection_policy not in SELECTION_POLICIES.values():
        raise ValueError('Unknown rule-selection policy')
    if selection_policy != POLICY:
        # Candidates are append-only. Merges never move them or refresh their
        # age, including when the rule is inactive. All policies share eligibility.
        eligible = [(age, r) for age, r in enumerate(candidates)
                    if r['disease_class'] in LABELS and not r.get('quarantined', False) and quality(r) > 0]
        if selection_policy == SELECTION_POLICIES['fifo']:
            retained = eligible[-4 * per_class:]
        else:
            retained = [item for label in LABELS
                        for item in [x for x in eligible if x[1]['disease_class'] == label][-per_class:]]
        return copy.deepcopy([r for _, r in retained]), [
            dict(rule_id=r['rule_id'], disease_class=r['disease_class'], introduction_order=age)
            for age, r in retained]
    chosen, ranking = [], []
    for label in LABELS:
        remaining = [r for r in candidates if r['disease_class'] == label and
                     not r.get('quarantined', False) and quality(r) > 0]
        selected = []
        while remaining and len(selected) < per_class:
            def score(r):
                redundancy = max((similarity(r, s) for s in selected), default=0.0)
                return relevance_weight * quality(r) - (1 - relevance_weight) * redundancy
            # Stable identifier breaks ties; arrival order and age never enter selection.
            best = min(remaining, key=lambda r: (-score(r), r['rule_id']))
            value = score(best)
            if value <= 0:
                break
            ranking.append(dict(rule_id=best['rule_id'], disease_class=label, quality=quality(best), mmr_score=value))
            selected.append(best)
            remaining.remove(best)
        chosen.extend(selected)
    return copy.deepcopy(chosen), ranking


def proposal_context(store):
    return [dict(rule_id=r['rule_id'], disease_class=r['disease_class'], instruction=r['instruction'],
                 applicability=r['applicability']) for r in store.get('candidates', [])
            if not r.get('quarantined', False)]


def validate_relations(rules, candidates):
    by_id = {r['rule_id']: r for r in candidates}
    for rule in rules:
        if not isinstance(rule.get('applicability'), str) or not rule['applicability'].strip():
            raise ValueError('Each rule needs explicit applicability conditions')
        if rule.get('evidence_strength') not in STRENGTH:
            raise ValueError('Evidence strength must be direct, indirect, or uncertainty')
        relations = rule.get('relations')
        if not isinstance(relations, list):
            raise ValueError('Each rule needs a relations list (empty for a new complementary rule)')
        seen = set()
        for relation in relations:
            target = relation.get('rule_id') if isinstance(relation, dict) else None
            if target not in by_id or by_id[target]['disease_class'] != rule['disease_class']:
                raise ValueError('Rule relations must reference existing candidates of the same disease class')
            if target in seen or relation.get('relation') not in {'equivalent', 'complementary', 'contradictory'}:
                raise ValueError('Invalid or repeated rule relation')
            if not isinstance(relation.get('reason'), str) or not relation['reason'].strip():
                raise ValueError('Rule relations require a reason')
            seen.add(target)
        if sum(r['relation'] == 'equivalent' for r in relations) > 1:
            raise ValueError('Choose at most one equivalent rule; do not bridge separate applicability conditions')


def enrich(rule, payload, window):
    result = copy.deepcopy(rule)
    evidence = {e['id']: e for e in payload['evidence']}
    cited = list(dict.fromkeys(rule['evidence_ids']))
    # Only matching-gold cited cases count as support for this rule's class.
    cases = sorted({evidence[i]['case'] for i in cited if evidence[i]['gold_label'] == rule['disease_class']})
    result.update(rule_id=rule_id(rule), case_ids=cases,
                  evidence_ids=sorted(set(cited) | {'C' + case for case in cases}),
                  sources=[dict(case_id=case, window=window,
                                evidence_ids=sorted(i for i in cited if evidence[i]['case'] == case),
                                evidence_strength=rule['evidence_strength'], rationale=rule['rationale']) for case in cases])
    result.pop('relations', None)
    return result


def merge_support(existing, incoming):
    existing['case_ids'] = sorted(set(existing['case_ids']) | set(incoming['case_ids']))
    existing['evidence_ids'] = sorted(set(existing['evidence_ids']) | set(incoming['evidence_ids']))
    sources = {digest(s): s for s in existing['sources'] + incoming['sources']}
    existing['sources'] = [sources[k] for k in sorted(sources)]


def update_store(before, rules, payload, window, per_class=30, selection_policy=POLICY):
    """Pure replayable policy transition; store includes inactive candidates and review flags."""
    store = copy.deepcopy(before)
    store.setdefault('candidates', [])
    store.setdefault('review', [])
    validate_relations(rules, proposal_context(before))
    decisions = []
    for rule in rules:
        incoming = enrich(rule, payload, window)
        same_class = [r for r in store['candidates'] if r['disease_class'] == rule['disease_class'] and
                      not r.get('quarantined', False)]
        relations = rule['relations']
        contradictions = [r for r in relations if r['relation'] == 'contradictory']
        if contradictions:
            incoming['quarantined'] = True
            # Never publish or merge the conflicting proposal before review.
            entry = dict(candidate=incoming, conflicts=copy.deepcopy(contradictions), window=window, status='pending')
            entry['review_id'] = digest(entry)
            if not any(r['review_id'] == entry['review_id'] for r in store['review']):
                store['review'].append(entry)
            decisions.append(dict(action='review', rule_id=incoming['rule_id'], review_id=entry['review_id']))
            continue
        equivalent = next((r['rule_id'] for r in relations if r['relation'] == 'equivalent'), None)
        exact = next((r for r in same_class if r['rule_id'] == incoming['rule_id']), None)
        target = exact or next((r for r in same_class if r['rule_id'] == equivalent), None)
        if target:
            merge_support(target, incoming)
            decisions.append(dict(action='merged', rule_id=target['rule_id'], source_rule_id=incoming['rule_id']))
        else:
            store['candidates'].append(incoming)
            decisions.append(dict(action='candidate', rule_id=incoming['rule_id']))
    store['policy'] = selection_policy
    active, ranking = select(store['candidates'], per_class, selection_policy=selection_policy)
    store['active_rule_ids'] = [r['rule_id'] for r in active]
    if selection_policy != POLICY:
        return active, store, dict(policy=selection_policy, overall_cap=4 * per_class,
            per_class_cap=per_class if selection_policy == SELECTION_POLICIES['fifo-balanced'] else None,
            introduction_age='immutable-candidate-append-order', decisions=decisions, ranking=ranking,
            active_by_class={label: sum(r['disease_class'] == label for r in active) for label in LABELS})
    return active, store, dict(policy=POLICY, per_class_cap=per_class, relevance_weight=0.7,
                               decisions=decisions, ranking=ranking,
                               active_by_class={label: sum(r['disease_class'] == label for r in active) for label in LABELS})
