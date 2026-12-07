import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from diagnosis_listeners.rule_store import POLICY, SELECTION_POLICIES, select, update_store
from diagnosis_listeners.windows import policy_payload, teacher_update_messages
from tests.test_rule_store import empty, rule, publish


class FIFOSelectionTests(unittest.TestCase):
    def test_global_fifo_and_balanced_fifo_have_different_quotas(self):
        store = empty()
        for label, count in [('pancreatitis', 1), ('appendicitis', 5)]:
            _, store, _ = publish(store, [rule(label, instruction=f'Feature {i} of {label}')
                                       for i in range(count)], label=label)
        candidates = copy.deepcopy(store['candidates'])
        global_rules, _ = select(candidates, 1, selection_policy=SELECTION_POLICIES['fifo'])
        balanced, _ = select(candidates, 1, selection_policy=SELECTION_POLICIES['fifo-balanced'])
        self.assertEqual(len(global_rules), 4)
        self.assertTrue(all(r['disease_class'] == 'appendicitis' for r in global_rules))
        self.assertEqual({r['disease_class'] for r in balanced}, {'appendicitis', 'pancreatitis'})
        self.assertEqual(store['candidates'], candidates)

    def test_merge_does_not_refresh_introduction_age_even_when_inactive(self):
        for policy in ('fifo', 'fifo-balanced'):
            p = SELECTION_POLICIES[policy]
            _, store, _ = publish(empty(), [rule(instruction=f'Check feature {i}') for i in range(6)])
            ids = [r['rule_id'] for r in store['candidates']]
            incoming = rule(instruction='Equivalent revised wording for oldest feature')
            incoming['relations'] = [dict(rule_id=ids[0], relation='equivalent', reason='Same action and conditions')]
            payload = dict(cases=[dict(case='00001', gold_label='appendicitis')],
                           evidence=[dict(id='C00000:S:E0', case='00001', gold_label='appendicitis')])
            active, after, report = update_store(store, [incoming], payload, 'next-window', 1, selection_policy=p)
            self.assertEqual([r['rule_id'] for r in after['candidates']], ids)
            self.assertEqual(report['decisions'][0]['action'], 'merged')
            self.assertNotIn(ids[0], [r['rule_id'] for r in active])
            self.assertEqual(active[-1]['rule_id'], ids[-1])
            self.assertEqual(len(after['candidates'][0]['case_ids']), 2)

    def test_shared_eligibility_and_teacher_messages(self):
        _, store, _ = publish(empty(), [rule(instruction=f'Feature {i}') for i in range(4)])
        candidates = copy.deepcopy(store['candidates'])
        candidates[-1]['quarantined'] = True
        candidates[-2]['sources'] = []
        for p in SELECTION_POLICIES.values():
            active, _ = select(candidates, 10, selection_policy=p)
            self.assertEqual({r['rule_id'] for r in active}, {r['rule_id'] for r in candidates[:2]})
        payload = dict(cases=[dict(case='00000', gold_label='appendicitis')],
                       evidence=[dict(id='C00000:S:E0', case='00000', gold_label='appendicitis')])
        messages = []
        for p in SELECTION_POLICIES.values():
            context = policy_payload(payload, dict(store, policy=p))
            messages.append(teacher_update_messages(context, 'Check findings.'))
        self.assertEqual(messages[0], messages[1]); self.assertEqual(messages[1], messages[2])
        self.assertEqual(select(store['candidates']), select(store['candidates'], selection_policy=POLICY))

    def test_both_policies_pass_training_frozen_evaluation_and_audits(self):
        from tests.test_seed_phases import SeedPhaseTests
        from diagnosis_listeners.full_dataset import main
        for policy in ('fifo', 'fifo-balanced'):
            def run_with_policy():
                with patch.object(sys, 'argv', sys.argv + ['--rule-selection', policy]):
                    main()
            with patch('tests.test_seed_phases.main', side_effect=run_with_policy):
                SeedPhaseTests().test_train_once_then_evaluate_frozen_library_twice_without_learning()


class FIFOLauncherTests(unittest.TestCase):
    def test_exact_48_phase_plan_no_ebrs_or_side_effects(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/run_fifo_ablation_miata.py'
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'batch'
            result = subprocess.run([sys.executable, str(script), '--dry-run', '--no-skill-snapshots', '--output', str(output)],
                                    check=True, capture_output=True, text=True)
            plan = json.loads(result.stdout)
            self.assertFalse(output.exists())
            self.assertEqual((plan['training_runs'], plan['holdout_evaluations']), (16, 32))
            self.assertEqual(len(plan['jobs']), 48)
            self.assertEqual({j['policy'] for j in plan['jobs']}, {'fifo', 'fifo-balanced'})
            outputs = set()
            for job in plan['jobs']:
                cmd = job['command']; value = lambda flag: cmd[cmd.index(flag) + 1]
                outputs.add(job['output'])
                self.assertEqual(value('--rule-selection'), job['policy'])
                self.assertNotIn('--listener-prefix', cmd)
                self.assertNotIn('--limit', cmd)
                self.assertIn('--no-thinking', cmd); self.assertIn('--no-skill-snapshots', cmd)
                self.assertEqual(value('--max-skills'), '40')
                self.assertEqual(value('--evaluation-listeners'), 'none')
                self.assertTrue(value('--split').endswith(f"pilot-seed{job['training_seed']}.json"))
                if job['phase'] == 'training':
                    self.assertIn('--training-only', cmd)
                    self.assertEqual(value('--seed'), str(job['training_seed']))
                else:
                    self.assertEqual(value('--seed'), str(job['inference_seed']))
                    self.assertTrue(value('--frozen-from').endswith('/training'))
            self.assertEqual(len(outputs), 48)
