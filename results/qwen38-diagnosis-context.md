# Diagnosis context can mask the value of a learned library

**The same frozen library scores 75.500% at 16K and 85.625% at 32K.**
Increasing diagnosis context eliminates all 114 `max-tokens` endings in this
fresh two-seed comparison, while keeping the per-call output cap at 4,096.
This is evidence that execution budget contributes substantially to the low
score of this particular library; it does not establish that every learned
clinical rule is useful.

We evaluate the [100-case v29 library](skills/qwen38-editor-gold-run2/v29)
from **Qwen3.8-27B-FP8 + gold diagnosis, Learning run 2**.
Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses every holdout. No skills are changed,
no new learning takes place, and holdout sessions receive no feedback.

## Results

| Diagnosis context | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seed 0 / seed 1 | `max-tokens`, seed 0 / seed 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 16K, fresh control | 73.250% | 77.750% | **75.500%** | 67 / 52 | 65 / 49 |
| 32K, same library | 86.500% | 84.750% | **85.625%** | 8 / 13 | 0 / 0 |
| Change | +13.250 pp | +7.000 pp | **+10.125 pp** | −59 / −39 | −65 / −49 |

Each run includes all 400 fixed holdout patients. Unfinished sessions count as
incorrect. The two seeds repeat the same patients; 800 sessions are not 800
independent patients. All four artifact audits and backup verifications passed.

**Keep the historical result separate.** The original 16K evaluation reported
77.750% with 109 unfinished sessions. This follow-up uses fresh 16K controls
and compares against their 75.500%, not against the historical score. The
original learning curve remains unchanged. These are post-hoc probes on a
reused holdout set, not an independent test of generalization.

## What changed for the same patients?

Across the two seeds, the 32K runs have **81 more correct answers**:

| Transition from 16K to 32K | Sessions |
| --- | ---: |
| Unfinished → correct | 85 |
| Completed wrong → correct | 33 |
| Correct → completed wrong | 28 |
| Correct → unfinished | 9 |
| Net additional correct answers | **81** |

These four transitions account for every change in correctness. Other
transitions, including unfinished → completed wrong, are in the
[full aggregate data](qwen38-diagnosis-context.json).
Recovery of previously unfinished cases is the largest positive component.
There are still regressions, so additional context does not help every patient.

| True diagnosis | Correct at 16K, both seeds | Correct at 32K, both seeds | Net change |
| --- | ---: | ---: | ---: |
| Appendicitis | 326 / 356 | 342 / 356 | +16 |
| Cholecystitis | 116 / 162 | 142 / 162 | +26 |
| Diverticulitis | 58 / 92 | 70 / 92 | +12 |
| Pancreatitis | 104 / 190 | 131 / 190 | +27 |

## Why this is a context test, not a larger-output test

At 16K, 114 sessions end with `max-tokens`; **112 of those final calls output
only one token**. At 32K, none end with `max-tokens`. The remaining 21 unfinished
sessions consist of 19 step-limit failures and two sessions with finish reason
`error` and no recorded error type. They all remain incorrect.

The adapter reduces each call's output allowance as estimated context fills.
These short endings and the controlled context intervention support that
explanation. Actual HTTP request-level output limits were not retained, so
we cannot state their exact values. The experiment does not test a higher
per-call output cap or a higher step limit, and it is not a measurement of
Qwen3.8's reflection-output truncation.

## Fixed conditions and provenance

Only the diagnosis agent's context changes: 16,384 versus 32,768 tokens.
Both conditions use the same 32K-capacity server, one A100 40GB, TP=1, four
concurrent holdouts, thinking off, a 4,096-token output cap, 20 steps and
900 seconds per session. Model revision, prompt, tools, patient order and
frozen library are checked by the [collector](../scripts/evaluation/collect_budget_probe.py).

The predeclared order is 16K seed 0 → 32K seed 1 → 32K seed 0 → 16K seed 1,
with a fresh server for each run. Each 400-case evaluation takes about
21–22 minutes, excluding model startup, audits and backup verification.

[Protocol](three-a100-followup-protocol.md#added-execution-probe-gt-learning-run-2-at-100-cases-2026-09-25)
· [Aggregate results, timing and audit hashes](qwen38-diagnosis-context.json)
· [Historical GT results](qwen38-feedback.md#gt-second-learning-run)
· [Context × procedural-skill experiment on a different library](context-factorial.md)

Expanded per-case evidence remains on shared scratch under
`single-a100-20260925-browsable/evaluations/qwen38-gold-run2-case100-budget-context{16384,32768}-seed{0,1}`;
compressed copies are additional backups, not replacements for those logs.
