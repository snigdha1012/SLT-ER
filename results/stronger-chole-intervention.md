# Does the stronger updater's cholecystitis document hurt diagnosis?

**Status: protocol fixed before inference; evaluations pending.**

In trajectory-only Learning run 1, Qwen3.8-27B-FP8 adds a restrictive ultrasound
rule after a benchmark-correct training answer that it cannot see was correct.
From 50 to 150 training cases, cholecystitis correct answers fall 149→104 across
two inference seeds; biliary-colic or symptomatic-cholelithiasis answers rise
7→41. The [creation record and traced error](stronger-trajectory-only-results.md#a-benchmark-correct-answer-triggers-a-restrictive-rule)
make this a candidate mechanism. Other skills also changed, so the historical
association does not establish that this document caused the decline.

## Fixed intervention

Freeze the **150-case v35** library. Compare:

- [Intact](skills/interventions/stronger-chole/intact): all seven original skills.
- [Delete document](skills/interventions/stronger-chole/delete-chole): remove
  only `acute-cholecystitis-management`, retaining six byte-identical skills.

No replacement rule, retraining or holdout-guided repair is permitted. Both
variants pass real Harness discovery/loading with synthetic responses before
clinical evaluation. This validates compatibility, not medical correctness.
[Source and variant hashes](stronger-chole-intervention.json) ·
[Fixed task order, budgets and file hashes](stronger-chole-plan.json).

Each condition receives **fresh** inference seeds 0 and 1 on each cohort:

| Role | Patients | Diagnosis context | Runs |
| --- | --- | ---: | ---: |
| Primary | Original 400 holdouts | 16K | 4 |
| Secondary | Previously used separate 400 patients | 32K | 4 |

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses with thinking off, 4,096 output tokens
per call, 20 steps and 900 seconds. Prompts, tools, scorer and patient order stay
fixed. Each run starts a fresh model server: one A100, TP=1, 32K server context,
four workers, KV cache `auto`. Task order is cohort, seed, intact then deletion;
round-robin assignment across GPUs 0, 1 and 2 is fixed before inference. Runs
assigned to the same GPU execute sequentially. Holdouts cannot revise skills.

## Outcomes and limits

Report deletion minus fresh intact accuracy, with all 400 attempts in every
denominator. Give per-seed failure reasons, class-specific correct counts,
completed-wrong versus unfinished transitions, verified target-skill loads,
tokens and time. Also count primary answers containing `biliary colic` or
`symptomatic cholelithiasis`, using the same case-insensitive definition as the
preceding trace review; report counts on cholecystitis and other true labels.

Use 5,000 pathology-stratified patient bootstrap draws, seed 20260924, keeping
both inference seeds together. Report each cohort separately; no pooled accuracy
or inference of a context effect from differences between cohorts. Intervals
condition on these libraries and are not multiplicity-adjusted.

This is a post-hoc intervention on a selected weak checkpoint, using two
previously examined cohorts. Deletion changes the skill catalog, available
instructions and context consumption together. It tests the **whole document**,
not the imaging gate alone, and cannot attribute the entire historical decline
to that gate. Benchmark performance does not establish clinical validity.
All traces and evaluated versions remain expanded and browsable in scratch.
