# Frozen skills on 400 new patients

**Most final libraries improve on the new empty baseline, but feedback rankings
do not transfer uniformly.** All 18 evaluations are complete and audited.
Seven of eight learned libraries score above the new 76.500% empty baseline;
the exception is correctness-only self-update, Learning run 1 (75.375%).

- **Self-update:** GT exceeds correctness-only by **13.000 points** in Learning
  run 1 and **1.375 points** in Learning run 2. The paired interval excludes zero
  for the first difference, but includes zero for the second.
- **Qwen3.8 updates:** GT leads by **2.125 and 0.250 points**, with both intervals
  including zero. The small correctness-only advantages on the original holdout
  (**0.375 and 2.750 points**) do not reproduce on these patients.
- **Learning variability remains substantial.** Correctness-only self-update
  scores 75.375% and 83.875% across its two learned libraries. These results
  support several useful frozen libraries, not a universally superior updater
  or feedback method.

## Fixed comparison

All learned libraries are the versions retained after **250 training cases**;
none was selected for having the best holdout score. The new cohort has no
patient overlap with the complete 1,000-patient training pool or the original
400 holdouts. Its class mixture is unchanged: 178 appendicitis, 81 cholecystitis,
46 diverticulitis and 95 pancreatitis. Selection and comparisons were
[declared before confirmation predictions](confirmation-protocol.md).

Every diagnosis uses **Qwen3-30B-A3B-Instruct-2507-FP8**. Self-update uses this
same model to write skills; stronger-model update uses **Qwen3.8-27B-FP8**.
Diagnosis keeps the original 16K context, 4,096-token per-call output cap,
20-step and 900-second session limits, and thinking off. Each evaluation uses
one A100 replica with four workers and 32K server capacity; server capacity does
not change the 16K agent budget. Servers restart between library/seed runs.

![Final frozen skills on new patients, separated by updater and learning run.](../figures/new-patient-confirmation.png)

*Teal: gold diagnosis feedback; orange: correctness-only. Each point averages
inference seeds 0 and 1 on the same 400 new patients. The dashed line is the
new empty-skill baseline, not the original-holdout baseline. Points are measured
means, not confidence intervals. [SVG](../figures/new-patient-confirmation.svg) ·
[Plot script](../scripts/evaluation/plot_confirmation.py).*

## Accuracy and failures

Click a mean for the exact frozen skill library. Each seed has 400 cases;
unfinished sessions count as incorrect. Failures are shown as seed 0 / seed 1.

| Skill update and feedback | Learning run | Seed 0 | Seed 1 | Mean | Unfinished |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty skills | — | 77.00% | 76.00% | 76.500% | 0 / 0 |
| Self-update + GT | 1 | 88.25% | 88.50% | [88.375%](skills/self-update-gold/v67) | 6 / 3 |
| Self-update + GT | 2 | 85.00% | 85.50% | [85.250%](skills/self-update-gold-r02/v47) | 0 / 1 |
| Self-update + correctness-only | 1 | 75.25% | 75.50% | [75.375%](skills/self-update-correctness-only/v85) | 3 / 2 |
| Self-update + correctness-only | 2 | 84.00% | 83.75% | [83.875%](skills/self-update-correctness-only-r02/v91) | 8 / 10 |
| Qwen3.8 update + GT | 1 | 87.00% | 86.50% | [86.750%](skills/qwen38-editor/v58) | 3 / 1 |
| Qwen3.8 update + GT | 2 | 86.00% | 85.75% | [85.875%](skills/qwen38-editor-gold-run2/v57) | 8 / 7 |
| Qwen3.8 update + correctness-only | 1 | 84.50% | 84.75% | [84.625%](skills/qwen38-editor-correctness-only/v26) | 1 / 2 |
| Qwen3.8 update + correctness-only | 2 | 86.25% | 85.00% | [85.625%](skills/qwen38-editor-correctness-only-run2/v55) | 0 / 2 |

Across all 7,200 sessions, **57 are unfinished**: 43 `max-tokens` endings
and 14 step-budget failures. These are session outcomes, not a claim that
the 4,096-token output cap alone caused them. Every run passed its artifact
audit; an audit does not imply every diagnosis session succeeded.

## Paired differences

These 95% percentile intervals use 5,000 patient bootstrap resamples within
pathology, keeping both inference seeds together. Thus the comparison has
**400 patients, not 800 independent patients**. Intervals are conditional on
these frozen libraries and this class mixture; they do not measure uncertainty
over learning trajectories and are not adjusted for multiple comparisons.
All 12 predeclared contrasts are reported below. A positive GT difference
favors GT; a positive baseline difference favors learned skills.

| Updater | Learning run | GT minus correctness-only (points) | 95% paired interval |
| --- | ---: | ---: | ---: |
| Self-update | 1 | +13.000 | [+9.750, +16.375] |
| Self-update | 2 | +1.375 | [-1.375, +4.125] |
| Qwen3.8 update | 1 | +2.125 | [-0.625, +4.750] |
| Qwen3.8 update | 2 | +0.250 | [-2.500, +3.125] |

| Skill update and feedback | Learning run | Minus empty baseline (points) | 95% paired interval |
| --- | ---: | ---: | ---: |
| Self-update + GT | 1 | +11.875 | [+8.375, +15.375] |
| Self-update + GT | 2 | +8.750 | [+5.250, +12.250] |
| Self-update + correctness-only | 1 | -1.125 | [-4.750, +2.375] |
| Self-update + correctness-only | 2 | +7.375 | [+3.875, +10.875] |
| Qwen3.8 update + GT | 1 | +10.250 | [+7.125, +13.250] |
| Qwen3.8 update + GT | 2 | +9.375 | [+6.125, +12.625] |
| Qwen3.8 update + correctness-only | 1 | +8.125 | [+4.625, +11.500] |
| Qwen3.8 update + correctness-only | 2 | +9.125 | [+5.750, +12.500] |

## Which diagnoses change?

Counts below sum correct answers across both seeds. The denominators are
**356 / 162 / 92 / 190 sessions** for the four diseases, corresponding to
178 / 81 / 46 / 95 patients evaluated twice. Failures stay in these denominators.

| Skill update and feedback | Learning run | Appendicitis / 356 | Cholecystitis / 162 | Diverticulitis / 92 | Pancreatitis / 190 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty skills | — | 331 | 111 | 55 | 115 |
| Self-update + GT | 1 | 332 | 132 | 81 | 162 |
| Self-update + GT | 2 | 334 | 125 | 65 | 158 |
| Self-update + correctness-only | 1 | 292 | 95 | 72 | 144 |
| Self-update + correctness-only | 2 | 332 | 138 | 64 | 137 |
| Qwen3.8 update + GT | 1 | 337 | 141 | 78 | 138 |
| Qwen3.8 update + GT | 2 | 341 | 121 | 76 | 149 |
| Qwen3.8 update + correctness-only | 1 | 324 | 138 | 79 | 136 |
| Qwen3.8 update + correctness-only | 2 | 333 | 130 | 69 | 153 |

The weak correctness-only self-update library (Learning run 1) still improves
pancreatitis and diverticulitis relative to empty skills: **+29 and +17** correct
answers. But **−39 appendicitis and −16 cholecystitis** answers more than offset
those gains, for −9 overall. Its low aggregate score is therefore not uniformly
poor performance across diseases, and five unfinished sessions cannot explain
the entire disease-specific decline. This confirms the distribution of gains
and losses on new patients, not which individual instruction caused them.

## Relation to the earlier results

The original holdout's empty mean is 80.750%; this cohort's is 76.500% despite
matching class counts. Compare each library to its own cohort's empty baseline.
A lower absolute score across cohorts is not evidence that the frozen library
forgot anything: no skills changed during these evaluations. The original
[learning curves](../README.md#feedback-comparison) remain unchanged.

This is an internal patient-disjoint confirmation within MIMIC-CDM, not external
hospital validation. It tests the fixed final libraries, not the best historical
checkpoint or the entire learning procedure. Two learning repetitions per
condition remain too few to establish stability across training runs.

## Records and reproduction

The [complete aggregate](new-patient-confirmation.json) contains per-seed
accuracy, failures and reasons, class counts, token usage, timings, library and
artifact hashes, and paired outcome transitions. The
[collector](../scripts/evaluation/collect_confirmation.py) verifies all 18 runs,
the exact split, frozen skills, diagnosis settings and audited case archives.
Scientific execution used source commit `5b627d8e5106eb1c5452cc8327431af8a1a30c1e`;
collection used `45308598f1a240bcb02261c834e614debc273f90`.

Expanded per-case logs remain browsable under
`runs/three-a100-resume-20260927-browsable/confirmation/` in the local workspace
(the runs root points to scratch). Separate archives are backups; they do not
replace those expanded records. No confirmation outcome was used to change a
learning trajectory or select a different checkpoint.
