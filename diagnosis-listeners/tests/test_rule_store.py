import copy
import unittest

from diagnosis_listeners.core import LABELS
from diagnosis_listeners.rule_store import POLICY, quality, select, update_store


def empty():
    return dict(policy=POLICY, candidates=[], review=[], active_rule_ids=[])


def rule(label='appendicitis', instruction='Confirm imaging findings.', **extra):
    return dict(disease_class=label, instruction=instruction, applicability='When specific observed findings require differential diagnosis.',
                evidence_ids=['C00000:S:E0'], rationale='Observed support.', evidence_strength='direct', relations=[], **extra)


def publish(store, rules, case='00000', label='appendicitis', cap=30):
    rules=copy.deepcopy(rules)
    for r in rules:r['evidence_ids']=[f'C{case}:S:E0']
    payload=dict(cases=[dict(case=case, gold_label=label)], evidence=[dict(id=f'C{case}:S:E0',case=case,gold_label=label)])
    return update_store(store,rules,payload,'window-'+case,cap)


class RuleStoreTests(unittest.TestCase):
    def test_ten_equivalent_rules_become_one_with_ten_distinct_sources(self):
        store=empty()
        for i in range(10):
            r=rule(instruction=f'Imaging confirmation wording {i}.')
            if i:r['relations']=[dict(rule_id=store['candidates'][0]['rule_id'],relation='equivalent',reason='Same action and applicability.')]
            active,store,report=publish(store,[r],f'{i:05d}')
        self.assertEqual(len(active),1)
        self.assertEqual(len(active[0]['sources']),10)
        self.assertEqual(len(active[0]['case_ids']),10)
        self.assertTrue(all(f'C{i:05d}' in active[0]['evidence_ids'] for i in range(10)))
        self.assertEqual(report['decisions'][0]['action'],'merged')

    def test_exact_duplicates_merge_without_model_equivalence(self):
        active,store,_=publish(empty(),[rule(),rule()])
        self.assertEqual(len(active),1)
        self.assertEqual(len(active[0]['case_ids']),1)
        baseline=quality(active[0])
        active,store,_=publish(store,[rule()],case='00000')
        self.assertEqual(quality(active[0]),baseline)

    def test_thresholds_negation_and_applicability_are_not_automatically_merged(self):
        a=rule(instruction='Check when result >3.0 times the limit.')
        b=rule(instruction='Check when result <3.0 times the limit.')
        c=rule(instruction='Do not check when result >3.0 times the limit.')
        d=rule(instruction=a['instruction']);d['applicability']='When the test is missing.'
        active,store,_=publish(empty(),[a,b,c,d])
        self.assertEqual(len(store['candidates']),4)

    def test_contradictions_are_quarantined_and_existing_support_unchanged(self):
        active,store,_=publish(empty(),[rule()]);before=copy.deepcopy(active)
        opposite=rule(instruction='Avoid imaging confirmation in this same situation.')
        opposite['relations']=[dict(rule_id=active[0]['rule_id'],relation='contradictory',reason='Opposite action under the same conditions.')]
        active,store,report=publish(store,[opposite],case='00001')
        self.assertEqual(active,before)
        self.assertEqual(len(store['review']),1)
        self.assertTrue(store['review'][0]['candidate']['quarantined'])
        self.assertEqual(report['decisions'][0]['action'],'review')
        self.assertEqual(store['review'][0]['status'],'pending')

    def test_caps_are_per_class_and_not_backfilled_from_other_classes(self):
        store=empty()
        for label,n in zip(LABELS,[40,35,18,31]):
            batch=[rule(label,instruction=f'Assess distinct diagnostic feature {i} for {label}.') for i in range(n)]
            active,store,report=publish(store,batch,label=label)
        self.assertEqual(report['active_by_class'],dict(zip(LABELS,[30,30,18,30])))
        self.assertEqual(len(active),108)
        self.assertEqual(len(store['candidates']),124)

    def test_case_support_and_strength_affect_rank_without_duplicate_votes(self):
        _,store,_=publish(empty(),[rule()]);r=store['candidates'][0];one=quality(r)
        _,store,_=publish(store,[rule()],case='00001');self.assertGreater(quality(store['candidates'][0]),one)
        weak=copy.deepcopy(r)
        for source in weak['sources']:source['evidence_strength']='indirect'
        self.assertGreater(quality(r),quality(weak))
        no_conditions=copy.deepcopy(r);no_conditions['applicability']=''
        self.assertEqual(quality(no_conditions),0)

    def test_mmr_prefers_different_coverage_over_similar_wording(self):
        rules=[rule(instruction='Evaluate CT appendiceal dilation with periappendiceal fat stranding.'),
               rule(instruction='Evaluate CT appendiceal dilation with periappendiceal fat stranding carefully.'),
               rule(instruction='Handle absent laboratory results without assuming negative tests.')]
        active,store,_=publish(empty(),rules,cap=2)
        self.assertEqual(len(active),2)
        self.assertTrue(any('absent laboratory' in r['instruction'] for r in active))
        self.assertEqual(len(store['candidates']),3)

    def test_older_rule_is_retained_and_inactive_candidate_can_return(self):
        old=rule(instruction='Older useful imaging check.')
        active,store,_=publish(empty(),[old],cap=1);old_id=active[0]['rule_id']
        for i in range(1,8):
            active,store,_=publish(store,[old],case=f'{i:05d}',cap=1)
        active,store,_=publish(store,[rule(instruction='New candidate handling laboratory availability.')],case='00008',cap=1)
        self.assertEqual(active[0]['rule_id'],old_id)
        # A new candidate can legitimately earn the slot through broader support.
        new=rule(instruction='New candidate handling laboratory availability.')
        for i in range(9,24):active,store,_=publish(store,[new],case=f'{i:05d}',cap=1)
        self.assertNotEqual(active[0]['rule_id'],old_id)
        for i in range(24,50):active,store,_=publish(store,[old],case=f'{i:05d}',cap=1)
        self.assertEqual(active[0]['rule_id'],old_id)
        self.assertEqual(len(store['candidates']),2)

    def test_relation_scope_and_nonmutation_determinism(self):
        _,store,_=publish(empty(),[rule()]);before=copy.deepcopy(store)
        bad=rule('pancreatitis');bad['relations']=[dict(rule_id=store['candidates'][0]['rule_id'],relation='equivalent',reason='Wrong class')]
        with self.assertRaisesRegex(ValueError,'same disease class'):publish(store,[bad],label='pancreatitis')
        self.assertEqual(store,before)
        first=publish(store,[rule()],case='00001');second=publish(store,[rule()],case='00001')
        self.assertEqual(first,second);self.assertEqual(store,before)
        self.assertEqual(select(list(reversed(first[1]['candidates']))),select(first[1]['candidates']))


if __name__=='__main__':unittest.main()
