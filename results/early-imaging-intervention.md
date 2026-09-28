# Does the early imaging skill hurt diagnosis?

**Status: fixed protocol; results pending.** This follow-up tests the specific
[early-bias candidate](skill-mechanisms.md#at-50-cases-an-early-diagnostic-preference-survives-attempted-repair)
in correctness-only self-update Learning run 2, at 50 training cases (v20).

At training case 27, an incorrect epiploic-appendagitis answer leads the agent
to create `classic-imaging-interpretation`. Later edits add safeguards, but the
50-case library still reads it and answers epiploic appendagitis for a selected
pancreatitis patient in both seeds. This is a trace-based candidate, not proof
that the document caused the whole 5.250-point historical deficit.

## Exact test

| Condition | Frozen library |
| --- | --- |
| Intact | Exact v20, 12 skills |
| Delete imaging | Exact v20 minus `classic-imaging-interpretation`, 11 skills |

Every retained file stays byte-identical. Other imaging guidance, including
`imaging-interpretation-integration`, remains. No replacement or clinical repair
is introduced. [Exact libraries](skills/interventions/early-imaging) and
[source and variant hashes](early-imaging-intervention.json) are frozen before
these evaluations. Both libraries must pass real Harness loading using synthetic
model responses; this does not validate their medical content.

Both conditions receive fresh evaluations with inference seeds 0 and 1 on the
same original 400 holdouts. Order: seed 0 intact, seed 0 deletion, seed 1 intact,
seed 1 deletion; round-robin GPUs 0, 1, 2, 0, with a fresh server per evaluation.
This four-run batch follows the [clinical-rule interventions](clinical-rule-interventions.md)
and is specified before their results, regardless of their eventual direction.

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses with thinking off, 16K agent context,
4,096 output tokens per call, 20 steps and 900 seconds. Each endpoint uses one
A100, TP=1, four workers and a 32K server context. Prompts, tools, scorer, patient
order and pinned execution code (`5b627d8e5106eb1c5452cc8327431af8a1a30c1e`)
remain unchanged. Holdouts supply no feedback and cannot modify skills.

## Analysis and limits

Report deletion minus intact overall accuracy, class-specific correct counts,
completed wrong versus unfinished transitions, failure reasons, and resource
usage. All 400 attempts per seed remain in the denominator. Use 5,000
class-stratified patient bootstrap draws (seed 20260924), keeping both inference
seeds together, for an exploratory paired 95% interval.

Report both seeds and all results, including a null or harmful deletion. Inspect
actual skill calls and the previously identified patient only as supporting
behavioral evidence; do not select a favorable patient subset. Removing the
document also changes catalog size and context consumption. A benefit would
support this document's harmful contribution under this budget, not establish
that its medical text alone explains the historical curve or that every skill
created after an error is harmful. A null result would not rule out other
competing instructions or conditional effects.

Record plan time and hashes before predictions, check allocation headroom before
launch, audit each run, and preserve expanded logs on scratch. These post-hoc
original-holdout results stay separate from the learning curves and new-patient
confirmation.
