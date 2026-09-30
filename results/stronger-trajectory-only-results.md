# Stronger skill updates without evaluator feedback

**Both empty-start 250-case learning runs and all 12 primary evaluations are complete.** Training artifacts, feedback isolation, frozen evaluation libraries and durable copies passed verification. All eight [supplementary 50/150 evaluations](stronger-trajectory-only-supplementary-results.md) and their aggregate report also passed verification. [Primary paired comparisons](stronger-trajectory-only-paired-results.md) are complete wherever historical patient-level records are available.

Qwen3.8-27B-FP8 updates skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses in every condition. Reflection sees the submitted answer and clinical trajectory, but neither evaluator correctness nor gold diagnosis, including in readable history. [Fixed protocol](stronger-trajectory-only-protocol.md) · [Audited aggregate data](stronger-trajectory-only-results.json).

## Primary results

| Learning run | Training cases | Patients / diagnosis context | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seed 0 / 1 |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 100 | Original 400 / 16K | 79.000% | 78.000% | [78.500%](skills/qwen38-editor-trajectory-only-learning1/v25) | 16 / 19 |
| 1 | 250 | Original 400 / 16K | 85.500% | 83.500% | [84.500%](skills/qwen38-editor-trajectory-only-learning1/v51) | 4 / 1 |
| 1 | 250 | Separate 400 / 32K | 82.250% | 79.250% | [80.750%](skills/qwen38-editor-trajectory-only-learning1/v51) | 0 / 0 |
| 2 | 100 | Original 400 / 16K | 84.750% | 85.500% | [85.125%](skills/qwen38-editor-trajectory-only-learning2/v18) | 0 / 0 |
| 2 | 250 | Original 400 / 16K | 85.750% | 85.000% | [85.375%](skills/qwen38-editor-trajectory-only-learning2/v19) | 0 / 0 |
| 2 | 250 | Separate 400 / 32K | 85.000% | 83.500% | [84.250%](skills/qwen38-editor-trajectory-only-learning2/v19) | 0 / 0 |

Each mean uses inference seeds 0 and 1 on the same 400 patients; failed or incomplete attempts count as incorrect. The matched empty-skill controls are **80.750%** for the original cohort at 16K and **77.500%** for the separate cohort at 32K. Both cohorts have been used previously. Differences between cohorts are not controlled context effects.

**Failure accounting:** 40 of 4,800 primary evaluation sessions are unfinished: 37 `max-tokens` endings, two step-limit failures and one other incomplete error. All occur in Learning run 1 on the original cohort: 35 at 100 cases and five at 250. Both separate-cohort evaluations and all Learning run 2 evaluations complete every session.

## What this adds

**The severe trajectory-only self-update decline does not reproduce with the stronger updater.** On the original holdouts at 250 cases, self-update scores 14.000% and 35.375%; Qwen3.8-updated skills score 84.500% and 85.375%. On the separate cohort at 32K, self-update scores 15.375% and 41.000%, versus 80.750% and 84.250% for the stronger updater. This argues against extending the self-update failure to both models. It does not establish that external feedback is unnecessary or that stronger updates always win.

All four stronger-updater final-library results are numerically above their matched empty-skill control. GT and correctness-only also numerically exceed trajectory-only in both stronger-updater repetitions at 250 cases on each cohort. On the separate cohort, the stronger trajectory-only libraries exceed empty skills by **3.250 points (paired 95% interval 0.250–6.375)** and **6.750 points (3.622–10.000)**. GT exceeds them by **7.000 points (4.250–9.750)** and **3.500 points (0.625–6.250)**. Thus learning without evaluator feedback can help here, while GT adds further value in these fixed-library comparisons. Correctness-only exceeds trajectory-only by 4.250 points in run 1 (1.500–7.000), but the run-2 difference of 2.500 points has an interval crossing zero (−0.500–5.375).

[All 38 primary contrasts](stronger-trajectory-only-paired-results.md) and [24 supplementary contrasts](stronger-trajectory-only-supplementary-paired-results.md) are retained, including two and four unavailable comparisons respectively. Intervals keep both inference seeds together per patient and condition on the learned libraries; they are not adjusted for multiple comparisons. Two learning trajectories do not measure broad training variability.

![Feedback comparison across two updaters and two learning runs.](../figures/feedback-updaters-original400.png)

*Teal: GT; orange: correctness-only; gray: trajectory-only. Every panel uses the original 400 holdouts and the same axes. Stronger-updater trajectory-only includes all four checkpoints. Learning run 2 retains the same v18 at 100 and 150; the difference comes from fresh evaluation, not a skill change. GT includes additional evaluator metadata. Historical controls were not run simultaneously. [SVG](../figures/feedback-updaters-original400.svg) · [Plot source](../scripts/evaluation/plot_feedback_updaters.py).*

The supplementary points show that stronger updates are not uniformly stable: Learning run 1 scores **84.375% → 78.500% → 77.750% → 84.500%** at 50/100/150/250 cases. Learning run 2 scores **83.625% → 85.125% → 84.250% → 85.375%**, with unchanged skills at its middle two points. The eight supplementary evaluations contain **20/3,200 unfinished sessions**: 18 output/context endings labelled `max-tokens`, one step-limit failure and one other error. [Per-seed counts and exact libraries](stronger-trajectory-only-supplementary-results.md).

In Learning run 1, the 50→150 decline is concentrated in **cholecystitis (149→104 correct answers across two seeds)** and **appendicitis (336→311)**; pancreatitis and diverticulitis gain 17 correct answers together. Across the same 800 attempts, correct answers decrease by 53, unfinished attempts increase by 11, and completed incorrect answers increase by 42. Thus additional unfinished sessions do not describe the whole decline. These aggregate changes do not isolate a causal skill edit.

### A benchmark-correct answer triggers a restrictive rule

At training case **54 (`steps/0053`, v16→v17)**, the diagnosis is correct under the fixed scorer. The updater cannot see that score. It instead describes the answer as an anchoring error and adds an [imaging gate](skills/qwen38-editor-trajectory-only-learning1/v17/skills/acute-cholecystitis-management/SKILL.md): negative ultrasound inflammatory findings should redirect the answer to biliary colic. Later edits make this restriction more explicit in the [150-case document](skills/qwen38-editor-trajectory-only-learning1/v35/skills/acute-cholecystitis-management/SKILL.md).

Among the 81 cholecystitis patients per seed, answers containing “biliary colic” or “symptomatic cholelithiasis” increase **7→41 out of 162 attempts** between 50 and 150 cases. There are **37 correct-to-biliary-answer transitions**. In one traced patient (holdout position 19, seed 0), both libraries return the cholecystitis skill; the answer changes from correct cholecystitis to incorrect biliary colic. This connects an update decision to a matching later error pattern, but other skills also changed. A subsequent [whole-document deletion](stronger-chole-results.md) reduces these cholecystitis errors on both cohorts, while losing pancreatitis answers. It does not isolate the hard-gate sentence or attribute the entire historical decline to it. A further [selective-removal test](stronger-chole-gate-results.md) improves the original-cohort mean 78.250%→84.250% with fresh controls, preserving pancreatitis answers. This implicates a specified negative-ultrasound instruction bundle, while the separate-cohort overall gain remains uncertain. Benchmark correctness is not independent clinical adjudication. [Creation records, exact hashes and count definitions](stronger-trajectory-only-chole-gate.json).

## A concrete difference in the instructions

Learning run 2's final [general abdominal-pain guide](skills/qwen38-editor-trajectory-only-learning2/v19/skills/acute-abdominal-pain-workup/SKILL.md) says:

> If two attempts with suggested names fail, proceed without that test. Do not spend more than 2 retry attempts on a single optional test

This tells the agent to stop retrying an optional test and continue the diagnosis.
The harmful self-update document instead says the diagnostic path cannot proceed
without the unavailable tool; [deleting that document](trajectory-stop-rule-results.md)
substantially improves the self-updated library.

The stronger-updated guide is actually read in **795/800** original-cohort
sessions at 250 cases, and all 800 sessions complete. Its text is byte-identical
at the 100- and 250-case checkpoints; the intervening accepted update changes
the separate transplant document. This makes a bounded retry instruction a
concrete candidate for investigation, **not an isolated explanation of the
model difference**: the guide contains many other instructions and has not been
ablated. [Exact excerpt, file hash and exposure counts](stronger-trajectory-only-skill-example.json).

## Reflection failures and unchanged checkpoints

The reflection context remains 64K, output cap 4,096 tokens per call, and session limits 20 steps / 900 seconds. No budget changed during these runs. Learning run 1 publishes 51 updates, retains skills intentionally 117 times and rejects 82 reflections. All 82 rejections end at exactly 4,096 output tokens. Learning run 2 publishes 19 updates, retains skills intentionally 118 times and rejects 113 reflections: 68 output-cap endings, 40 step-limit failures and five completed sessions without a validated proposal.

The two runs therefore have substantial failed update attempts, not just deliberate no-change decisions. The subsequent [4K-versus-16K output study](reflection-output-budget.md) substantially reduces rejected updates in two new 100-case trajectories, but finds no consistent accuracy improvement at that cutoff. It does not yet test 250-case training with the larger allowance. [Learning run 1 usage](stronger-trajectory-only-reflection-budget.json) · [Learning run 2 usage](stronger-trajectory-only-learning2-reflection-budget.json).


| Skill updater | Learning run | Published updates | Validated no-change | Rejected reflections |
| --- | ---: | ---: | ---: | ---: |
| Self-update | 1 | 100 | 131 | 19 |
| Self-update | 2 | 99 | 139 | 12 |
| Qwen3.8-27B-FP8 update | 1 | 51 | 117 | 82 |
| Qwen3.8-27B-FP8 update | 2 | 19 | 118 | 113 |

**Updater choice also changes how often learning succeeds within the fixed budget.** The stronger updater publishes fewer changes. Its better final accuracy could reflect instruction content, fewer opportunities to accumulate harmful changes, or both; these observations do not separate those explanations. The [reflection-output comparison](reflection-output-budget.md) measures both update completion and holdout accuracy, since more successful updates need not improve diagnosis. Both new 100-case trajectories and all 12 primary evaluations are complete: the original-cohort accuracy changes are +1.125 points in run 1 and −2.750 in run 2, with both paired intervals crossing zero. The separate-cohort comparisons have the same directions. Both supplementary 50-case larger-output libraries score lower, with more unfinished diagnoses. [Self-update training records](trajectory-only-training.json) · [Stronger-updater training records](stronger-trajectory-only-results.json).

Learning run 2 keeps **v18 at both 100 and 150 cases**, created after training case 67. Any fresh evaluation difference at those checkpoints cannot be attributed to changed skills. The final v19 was created after case 227. [All checkpoint creation cases and exact files](skills/README.md#qwen38-trajectory-only-updates).

## Reproduction and limitations

The aggregate collector verifies the declared plan, all audited training artifacts, reflection-visible feedback, ordered patients, model settings, frozen skill hashes and both full evaluation seeds. Its JSON retains per-seed disease counts, failure categories, response outcomes, token usage, timing and audit/manifest hashes. Full per-case records and intermediate skill versions remain expanded locally.

Historical Qwen3.8 GT Learning run 1 at 250 cases has a published aggregate but its seed-0 raw evaluation record is unavailable locally. That comparison can appear descriptively in the figure; it cannot supply a new patient-paired interval. Historical 50/150 GT evaluations for that learning run were never performed. Reused holdouts, historical controls and two learning trajectories limit causal and generalization claims.

```bash
python -m scripts.evaluation.collect_stronger_trajectory \
  --control-root /path/to/control --durable-root /path/to/backups \
  --section primary --output /path/to/new-results.json
python -m scripts.evaluation.plot_feedback_updaters \
  results/stronger-trajectory-only-results.json \
  --supplementary results/stronger-trajectory-only-supplementary-results.json \
  --output-prefix /path/to/new-figure
```
