# Do procedural skills make context limits more costly?

**For this frozen library, both more context and fewer procedural instructions
improve accuracy at 16K. Once context is 32K, removing those instructions no
longer gives a consistent accuracy benefit.** This supports an execution-budget
mechanism for part of the late regression; it does not establish that the three
skills are universally harmful.

We use the self-update correctness-only **Learning run 2, 250-case library
[v91](skills/self-update-correctness-only-r02/v91)**. The
[deletion copy](skills/mechanism-probes/without-procedural-trio) removes exactly
`skill-usage-protocol`, `lab-value-validation-for-etiologic-diagnosis` and
`imaging-availability-validation`. No remaining instruction is rewritten.

## Results

Each cell uses the same 400 original holdout patients. Seeds 0, 1 and 2 are
inference repetitions, not independent training runs or 1,200 distinct patients.

| Frozen library | Diagnosis context | Seed 0 | Seed 1 | Seed 2 | Mean accuracy | Unfinished, seeds 0 / 1 / 2 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Intact, 12 skills | 16K | 84.000% | 84.500% | 86.250% | **84.917%** | 17 / 14 / 8 |
| Intact, 12 skills | 32K | 87.250% | 89.250% | 87.750% | **88.083%** | 2 / 1 / 8 |
| Three procedural skills removed | 16K | 87.250% | 86.500% | 87.750% | **87.167%** | 0 / 0 / 1 |
| Three procedural skills removed | 32K | 86.250% | 87.250% | 88.500% | **87.333%** | 0 / 0 / 0 |

*Every unfinished session remains incorrect in the 400-case denominator. The
intact 16K library has 38 `max-tokens` endings and one other incomplete ending;
intact 32K has seven step-budget errors and four Harness initialization timeouts.
The latter four occur before patient input in seed 2 and are retained as failures,
not replayed or excluded. The deletion library has one incomplete ending at 16K
and none at 32K. All 12 evaluations passed artifact audits, including strict
verification of the four initialization failures; archived predictions and event
streams were checked against their audited hashes.*

## What changes, and what does not

- **More context helps the intact library in all three seeds:** +3.25, +4.75 and
  +1.50 percentage points, averaging **+3.167 points**. Unfinished sessions fall
  39→11 across the three evaluations. The output cap stays **4,096 tokens**;
  `max-tokens` endings disappear without increasing that cap. This is consistent
  with the adapter's context-dependent output allowance being part of the problem.
- **Removing the procedural instructions helps at 16K:** +3.25, +2.00 and +1.50
  points, averaging **+2.250 points**. Mean cumulative input per case drops
  **44,485→26,649 tokens (40.1%)**, while unfinished sessions fall 39→1.
- **At 32K, deletion is not consistently better:** −1.00, −2.00 and +0.75
  points, averaging **−0.750 points**, despite removing all remaining failures.
  Increasing context after deletion changes mean accuracy by only **+0.167 points**.

These interventions change completed diagnoses too. For intact 16K→32K, 35
failed answers become correct and 39 completed wrong answers become correct,
but 28 correct answers become completed wrong and eight become unfinished:
**38 net additional correct answers across 1,200 paired evaluations**. For
deletion at 32K, nine failed and 24 wrong answers become correct, but 42 correct
answers become wrong: **nine net fewer correct answers**. Better execution and
better diagnostic choices are related but different outcomes.

## Scope and provenance

Diagnosis always uses **Qwen3-30B-A3B-Instruct-2507-FP8**, thinking off. Context
is the only agent-budget change: the output cap, 20-step limit and 900-second
session limit remain fixed. All cells use a 32K-capacity server, four workers
and a freshly started inference service. The library stays frozen and receives
no feedback. Conditions rotate in the predeclared order across seeds.

Seeds 0–1 ran on the original node; seed 2 ran on the replacement single-A100
node. Within-seed contrasts share a node and serving settings. These are
post-hoc tests on reused holdouts, so they neither establish new-patient
generalization nor assign the entire historical learning-curve decline to
these documents. Deletion changes instructions, their descriptions and references
to absent skills together. The initial single-seed deletion probe remains
reported separately; its fresh control is not substituted for this grid.

[Protocol](three-a100-followup-protocol.md#2-independent-mechanism-experiment-context--procedural-documents) ·
[Deployment amendment](context-factorial-deployment.json) ·
[Audited aggregates, class breakdowns, transitions and provenance](context-factorial.json) ·
[Collector](../scripts/evaluation/collect_context_factorial.py) ·
[Skill-mechanism discussion](skill-mechanisms.md#late-correctness-only-updates-add-procedural-demandseven-after-correct-answers).
