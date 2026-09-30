# Does an explicit diagnostic priority contribute to the GT regression?

**Status at declaration: fixed variants; evaluation pending.**

The [second GT self-update trajectory](skill-mechanisms.md#gt-also-regresses-when-a-competing-diagnostic-rule-gains-priority)
falls from 89.625% at 150 cases to 87.000% at 250, with no unfinished
attempts at either checkpoint. At case 211, v38→v39 strengthens a
cholecystitis-over-pancreatitis instruction. A previously traced holdout is
answered incorrectly after reading that document. This is correlation, not
an isolated explanation for the decline. **The v38 description already
prioritized cholecystitis:** this experiment does not isolate the case-211 edit.

## Fixed three-condition test

All conditions start with GT self-update Learning run 2, **250-case v47**.
Qwen3-30B-A3B-Instruct-2507-FP8 both learned the original skills and diagnoses
all evaluated patients; no further learning occurs.

| Condition | Change | Skill count |
| --- | --- | ---: |
| Intact | Original snapshot | 12 |
| Delete priority | Remove the explicit priority clause from the description and the priority sentence at the end of the body | 12 |
| Delete document | Remove `diagnose-cholecystitis-with-impacted-stone` entirely | 11 |

[Exact deletion](gt-priority.diff) removes 241 of 1,646 bytes from one document;
every other byte is unchanged. [Snapshots and source hashes](gt-priority-intervention.json).
Selective removal retains the impacted-stone indication, the document's
pathognomonic claim, exclusions for non-obstructing stones, and its other
cholecystitis instructions. It therefore tests the **two explicit priority
passages**, not all diagnostic bias or every competing rule. No new clinical
advice is inserted. The generated clinical claims are not validated guidelines.

## Evaluation and analysis fixed before inference

Three conditions × two inference seeds (0 and 1) × two patient cohorts =
**12 fresh evaluations / 4,800 attempts**. Original 400 patients use the
historical 16K diagnosis context; the separate 400 use 32K. Both cohorts were
used previously. All conditions receive fresh controls on this node; historical
curve scores are not substituted. Cohort and context effects are not separated.

Agent settings: 4,096 output tokens per call, 20 steps, 900 seconds, thinking
off. Prompts, clinical tools, scorer, model revision and patient order remain
fixed. Each evaluation starts a new single-A100 model server, TP=1, 32K server
capacity, four concurrent cases, memory utilization 0.92 and KV dtype `auto`.
Conditions rotate across the three GPUs. [Task order and frozen inputs](gt-priority-plan.json).

The primary contrast is **selective deletion minus intact on the original
cohort**. Report all six within-cohort contrasts, including whole-document
minus intact and selective minus whole-document, irrespective of direction.
Report accuracy, disease-specific correct counts and confusion, unfinished
outcomes and reasons, skill loads, cumulative input/output tokens and latency.
In particular, examine pancreatitis gains alongside possible cholecystitis
losses; do not describe a disease tradeoff as uniform improvement.

Use the existing 5,000-draw pathology-stratified paired patient bootstrap,
seed 20260924, keeping both inference seeds together. Every failed attempt
remains incorrect in the denominator. Intervals condition on this library,
not new training trajectories, and are not multiplicity-adjusted.

This is a post-hoc intervention on a selected library and reused cohorts.
Deletion shortens context; there is no length-matched control. A positive result
would support these passages in this library, not explain the entire curve or
show that GT generally induces harmful skills. A null result would leave the
trace hypothesis unconfirmed. Preserve all outcomes and expanded logs in
scratch. Run the complete fixed queue; do not add conditions based on results.
