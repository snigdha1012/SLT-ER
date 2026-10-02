# Publishing skills only after correct diagnoses

**Restricting publication avoids a large regression in this paired experiment.**
At 250 cases, accuracy is **87.625% with publication only after correct diagnoses,
versus 57.750% with publication after any case**. Much of the difference involves
execution: unfinished sessions fall from **198/800 to 1/800**. This supports the
policy on these trajectories, not a guarantee that successful cases produce sound skills.

[Fixed protocol and reproduction commands](publication-policy-protocol.md) ·
[Audited aggregate data](publication-policy-results.json)

## Holdout results

| Publication allowed after | Training cases | Library (creation case) | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Any case | 100 | [v37 (96)](skills/publication-all-cases/v37) | 85.750% | 82.750% | **84.250%** | 9 / 11 |
| Correct diagnosis | 100 | [v23 (100)](skills/publication-correct-cases/v23) | 85.250% | 86.000% | **85.625%** | 3 / 3 |
| Any case | 250 | [v78 (250)](skills/publication-all-cases/v78) | 55.750% | 59.750% | **57.750%** | 100 / 98 |
| Correct diagnosis | 250 | [v56 (238)](skills/publication-correct-cases/v56) | 87.750% | 87.500% | **87.625%** | 1 / 0 |

Each seed evaluates the same 400 patients; unfinished answers count as incorrect.
All eight evaluations and both 250-case training trajectories passed artifact
audits; feedback-isolation checks covered both training runs. Audits establish
record integrity, not correctness of the learned instructions. Diagnosis uses
16K context, reflection 64K from case 1, with 4,096 output tokens and 20 steps.
No budget was changed after observing these results.

The paired difference is **+1.375 percentage points at 100 cases** (patient
bootstrap 95% interval **−2.000 to +4.750**) and **+29.875 at 250** (**+25.750 to
+34.000**). The 5,000 bootstrap samples resample patients within disease, keeping
both inference seeds together. These intervals concern these fixed libraries;
they do not measure variability across new learning trajectories.

At 250 cases, the restricted arm gains 239 correct answers across 800 attempts:
179 control failures become correct, while one correct answer becomes unfinished;
97 completed wrong answers become correct, while 36 correct answers become
completed wrong. Thus **178 of the net 239 additional correct answers involve
completion-status changes**, and 61 involve completed-answer changes. This is
an outcome decomposition, not proof that one skill or failure mode caused the gain.

| True diagnosis | Patients per seed | Additional correct answers with restricted publication, across both seeds |
| --- | ---: | ---: |
| Appendicitis | 178 | +110 |
| Cholecystitis | 81 | +6 |
| Diverticulitis | 46 | +16 |
| Pancreatitis | 95 | +107 |


Both arms reflect after all 250 cases with correctness-only feedback. The intervention controls publication, not access to earlier errors. Both start empty and use Qwen3-30B-A3B-Instruct-2507-FP8 for diagnosis and reflection, training engine seed 3, and the fixed original patient order.

## What changed during training?

| Outcome after reflection | Publish after any case | Publish only after a completed correct diagnosis |
| --- | ---: | ---: |
| Published content changes | 78 | 56 |
| Valid unchanged library | 155 | 145 |
| Valid changed proposal blocked by policy | 0 | 34 |
| Rejected reflection | 17 | 15 |
| Solve + reflection tokens | 45,774,294 | 38,662,329 |

All 500 solve/reflection sessions per arm are retained. In the restricted arm, 45 diagnoses were incorrect or unfinished: 34 proposed changes were blocked, nine proposals retained identical content, and two reflections were rejected. The control published 30 changes following its 55 incorrect or unfinished diagnoses. These are different evolving experiences, not matched proposals that differ only in acceptance.

## Why the control's execution failures matter

At 250 cases, both control evaluation seeds exhaust the step budget in 98 of 400 sessions. Seed 0 also has two incomplete sessions. Every unfinished session remains incorrect in the denominator; do not report completed-only accuracy as the main result.

The final library contains conflicting instructions about skills and executable tools. [skill-usage-clarification](skills/publication-all-cases/v78/skills/skill-usage-clarification/SKILL.md) requires loading relevant skills before every clinical tool invocation, regardless of prior loading, and incorrectly suggests that loading makes tool names executable. It was introduced at training case 33 (v17) after a correct diagnosis and revised repeatedly, most recently at case 242 (v76), also after a correct diagnosis.

At case 250, an unfinished diagnosis leads to v77→v78: [tool-invoke-protocol](skills/publication-all-cases/v78/skills/tool-invoke-protocol/SKILL.md) tells the agent to reload a skill when a tool remains unknown and never proceed with diagnosis while a tool is unregistered. This is a concrete proposal that the restricted policy would block given that same outcome. The restricted trajectory has a different parent library and experience, so its measured outcome is not a one-document ablation of v78.

A seed-0 failure at holdout position 1 illustrates the behavior: load `skill-usage-clarification` → call `imaging-unavailability-documentation` as a tool → unknown-tool error → load that skill → call its name as a tool again → unknown-tool error. The session records seven skill calls and six calls to non-executable skill names, then exhausts its step budget. This supports tool/skill confusion as an observed failure mode; it does not isolate either document's causal effect.

## Interpretation boundaries

One new learning trajectory per policy, with two inference seeds on the same 400 patients. Patient-level uncertainty does not measure learning-run variability. The intervention also changes publication frequency and later experiences. A correct diagnosis does not validate a procedural explanation: one suspect instruction originated after a correct answer. The policy can reduce one source of bad updates without guaranteeing good skills.

## What is worth testing next?

The clearest next controlled probe is whether **an update preserves the tool
interface**: skills may guide use of registered tools, but may not turn their
names into executable tools or require repeated loading to register them.
The [frozen-library intervention is now complete](tool-interface-factorial-results.md):
deleting both suspect documents improves 57.750%→77.750% with fresh two-seed
controls, reducing unfinished sessions from 172/800 to 11/800. Single deletions
help much less, and the remaining library still performs poorly on pancreatitis.
This supports their joint contribution without explaining the entire difference
between the two learning trajectories. A prospective publication check on
training evidence remains untested; its rules must be fixed before evaluation.
The evidence does not justify claiming that procedural-only learning would be safe.

The [shared-experience updater comparison](next-settings.md#second-compare-updaters-given-exactly-the-same-experience)
remains the best complementary setting for separating update-model behavior from
different experiences. Larger replay buffers are lower priority given the
[measured cost and sampling sensitivity](replay-gate-results.md).

## Reproduction and records

Runtime source: `66c85b0ab4f2669b2564d9803f79ab97ffa4312e`; the fixed protocol lists
model revision, prompts, split, publication configurations and audit commands.
The aggregate JSON contains per-seed summaries, paired transitions, costs and
audit/manifest hashes. [Snapshot provenance](skills/publication-checkpoints.json)
records creation cases and original tree hashes. Published skill bytes are unchanged;
they are experimental outputs, not endorsed clinical guidance.

Expanded local records remain under `runs/correct_only_all_cases_seed3` and
`runs/correct_only_publish_after_correct_seed3`, including `steps/0000`–`0249`,
all versioned libraries, solve/reflection traces and blocked proposals.
Evaluation directories append `_after100_seed0` (or the corresponding cutoff/seed).
The trace example above is in the all-case `_after250_seed0/cases/0001/trace.md`.
These directories reside on scratch; no expanded logs were replaced by archives.
