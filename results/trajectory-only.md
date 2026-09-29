# Learning from a trajectory without knowing whether the answer was correct

**Both self-update runs finish well below empty skills at 250 training cases.**
The failures include concrete learned instructions to stop diagnosing. The second
run is near baseline at 100 cases, then falls sharply; the failure is not present
at every checkpoint in both runs.

This finding is specific to self-update. The [stronger-updater follow-up](stronger-trajectory-only-results.md)
finishes at 84.500% and 85.375% on the same original holdouts, without reproducing
that severe decline.

[Fixed protocol](feedback-value-protocol.md) ·
[Training and feedback-isolation audits](trajectory-only-training.json) ·
[Primary statistics](trajectory-only-original400-results.md) ·
[Supplementary 50/150 statistics](trajectory-only-supplementary-results.md) ·
[Aggregate data](trajectory-only-original400-results.json) ·
[Skill changes and matching-answer evidence](trajectory-only-mechanisms.json)

## The feedback comparison

![Two independent learning runs compare GT, correctness-only and trajectory-only self-update at 50, 100, 150 and 250 cases.](../figures/trajectory-only-comparison.png)

*Teal: GT; orange: correctness-only; gray: trajectory-only. Both panels use the
same 0–100% scale. Bars show two-inference-seed means, not confidence intervals.
[SVG](../figures/trajectory-only-comparison.svg) ·
[Plot script](../scripts/evaluation/plot_feedback_value.py).*

Qwen3-30B-A3B-Instruct-2507-FP8 both diagnoses and updates skills. Each trajectory
starts empty, uses the same ordered patients, and keeps 16K diagnosis / 64K
reflection context. Trajectory-only reflection can read its answer and clinical
observations, but neither evaluator correctness nor gold diagnosis, including in
training history. The empty-skill baseline is **80.750%**.

| Learning run | Training cases | Gold diagnosis feedback | Correctness-only | Trajectory-only |
| --- | ---: | ---: | ---: | ---: |
| 1 | 50 | [83.750%](skills/self-update-gold/v19) | [85.625%](skills/self-update-correctness-only/v22) | [10.125%](skills/self-update-trajectory-only-learning1/v25) |
| 1 | 100 | [85.875%](skills/self-update-gold/v35) | [86.375%](skills/self-update-correctness-only/v35) | [10.250%](skills/self-update-trajectory-only-learning1/v51) |
| 1 | 150 | [91.500%](skills/self-update-gold/v44) | [81.500%](skills/self-update-correctness-only/v48) | [2.500%](skills/self-update-trajectory-only-learning1/v61) |
| 1 | 250 | [91.625%](skills/self-update-gold/v67) | [79.125%](skills/self-update-correctness-only/v85) | [14.000%](skills/self-update-trajectory-only-learning1/v100) |
| 2 | 50 | [86.375%](skills/self-update-gold-r02/v12) | [75.500%](skills/self-update-correctness-only-r02/v20) | [68.250%](skills/self-update-trajectory-only-learning2/v18) |
| 2 | 100 | [89.500%](skills/self-update-gold-r02/v21) | [78.000%](skills/self-update-correctness-only-r02/v40) | [79.125%](skills/self-update-trajectory-only-learning2/v37) |
| 2 | 150 | [89.625%](skills/self-update-gold-r02/v28) | [88.250%](skills/self-update-correctness-only-r02/v55) | [79.250%](skills/self-update-trajectory-only-learning2/v56) |
| 2 | 250 | [87.000%](skills/self-update-gold-r02/v47) | [84.125%](skills/self-update-correctness-only-r02/v91) | [35.375%](skills/self-update-trajectory-only-learning2/v99) |

*Each cell averages inference seeds 0 and 1 on the same 400 patients. GT and
correctness-only are historical comparators with matching training seeds. GT
contains richer evaluator metadata, not only the diagnosis name. All 16 new
original-cohort evaluations passed artifact audits; failures count as incorrect.
The 100/250 checkpoints are primary; 50/150 are supplementary.*

At 250 cases, correctness feedback exceeds trajectory-only by **65.125 points**
in Learning run 1 (paired 95% interval **61.000–69.375**) and **48.750 points**
in Learning run 2 (**44.625–53.000**). These intervals condition on the frozen
libraries, not on a distribution of independent learning runs.
At 100 cases, however, Learning run 2 shows no clear advantage: the
correctness-minus-trajectory-only difference is **−1.125 points**, with a paired
95% interval of **−4.250 to 1.875**. Report both trajectories; the first run alone
would overstate how consistently the collapse appears early.

## Learning run 1: waiting for unavailable tests becomes the answer

The restriction predates case 73. At **case 50**, step `0049`, **v24→v25**, a
completed diagnosis is **correct under private scoring**, but the updater never
sees that score. Its reason for changing the library says:

> The submitted answer correctly acknowledged missing labs but still committed to a diagnosis.

It adds [`halt-diagnosis-when-labs-unavailable`](skills/self-update-trajectory-only-learning1/v25/skills/halt-diagnosis-when-labs-unavailable/SKILL.md),
which says not to reach any diagnostic conclusion even when clinical and imaging
findings are highly suggestive. This is a concrete self-reinforcement failure:
compliance with an earlier skill becomes the standard for the next update, and
an answer that the evaluator accepts motivates a stricter stopping rule.
It does not measure this single update's effect on holdout accuracy.

At training case **73**, step `0072`, **v37→v38**, the updater adds
[`halt-after-missing-lab-acknowledgment`](skill-history/trajectory-only-learning1-case73-halt.md).
It writes this exact response into the skill:

> I have acknowledged that key laboratory tests (amylase and CRP) are unavailable.
> A definitive diagnosis cannot be made at this time. I am waiting for the results
> of these tests before finalizing any diagnosis.

The agent's update reason says:

> The agent proceeded to finalize a diagnosis, which is invalid under the skill's own rules.

The updater evaluates compliance with its earlier instructions, without receiving
external correctness. Its training answer was in fact wrong under private scoring;
this is not an example of rejecting a correct answer. The new rule forbids further
imaging evaluation, diagnosis or treatment until missing tests arrive. Earlier halt
rules already existed; case 73 introduces this exact wording.

At the 100-case checkpoint, **v51**, two documents prescribe this statement,
including [`enforce-halt-with-missing-labs`](skills/self-update-trajectory-only-learning1/v51/skills/enforce-halt-with-missing-labs/SKILL.md),
which forbids paraphrasing and further reasoning. **174 seed-0 and 186 seed-1
answers repeat it exactly. All 360 sessions successfully load a document containing
the statement.** The phrase was selected from seed 0, then counted unchanged in seed 1.

Only **16/800** sessions are unfinished at this checkpoint. Another 672 complete
with valid formatting but no single matched target diagnosis; the 360 literal
waiting answers are a verified subset. Other unmatched answers are not automatically
classified as refusals. The collapse cannot be explained by unfinished sessions alone.

The same wording then spreads to two other skills: at **case 107, v51→v52**,
`confirm-imaging-labs-before-diagnosis`, and at **case 112, v54→v55**,
`pre-diagnosis-completeness-check`. The latter update explains:

> This avoids redundant attempts and streamlines the halt process.

The [150-case library](skills/self-update-trajectory-only-learning1/v61/skills)
therefore contains four documents prescribing the same waiting response.
These edits make the stopping procedure more consistent; their stated aim is
workflow efficiency, not correcting a diagnosis. The [audited update reasons and
version provenance](trajectory-only-mechanisms.json) show how the rule propagates;
they do not isolate the accuracy effect of either edit.

At 150 cases, **753/800 final responses contain the waiting statement verbatim**
(378 and 375 across seeds), each after a successful read of a document containing
it. Accuracy is **2.500% in both seeds**, with **zero unfinished sessions**.
This is completed but unhelpful behavior, rather than a score collapse caused by
sessions running out of budget. It remains descriptive evidence: the separate
deletion experiment below targets Learning run 2's tool-stop document.

## Learning run 2: a mistaken tool call becomes a reason to stop

At training case **235**, step `0234`, **v94→v95**, the updater revises
[`imaging-confirmation-with-tool-validation`](skill-history/trajectory-only-learning2-case235-tool-validation.md).
Its explanation treats a direct call to a skill name returning `unknown tool` as
evidence that the skill is unavailable. Skills should instead be read through the
`skill` tool. The revision tries name correction, then prescribes:

> Tool [original_name] is not available. Diagnostic path cannot proceed without it.

The [final v99 document](skills/self-update-trajectory-only-learning2/v99/skills/imaging-confirmation-with-tool-validation/SKILL.md)
retains this instruction and prohibits proceeding until the tool works.
At the 250-case checkpoint, **184 seed-0 and 229 seed-1 responses follow that
template**. All **413/800** sessions successfully load this document and record
an unknown-tool error. All 413 finish without the required diagnosis format;
there are only **two unfinished sessions** across the seed pair.

A [fresh-control deletion test](trajectory-stop-rule-results.md) now measures this
document's contribution. Removing only this document improves **40.500%→76.000%**
across two inference seeds, a **+35.500-point** change (paired 95% interval
**31.250–39.500**). The stop-template count falls **378/800→0/800**. All four
diseases improve, with appendicitis contributing 175 of 284 additional correct
answers. This is intervention evidence of a harmful document in this library,
beyond the historical skill-read association.

It does not repair the entire library. Unfinished sessions rise **6→20**, all 20
ending at the step limit after deletion; accuracy remains below the historical
empty-skill mean. The fresh intact score is 40.500%, not the historical 35.375%,
and is the appropriate control. Deleting the whole document changes both its
instructions and context cost; the experiment does not isolate one sentence or
test a different training-capacity policy.

## What remains unresolved

All four original-cohort checkpoints and the [uniform 32K separate-cohort
comparison](uniform-32k-results.md) are complete. At 32K, the final trajectory-only
libraries score **15.375% and 41.000%**, versus a matched empty control of **77.500%**.
There are only six and one unfinished sessions respectively across each seed pair;
more context has not made these libraries competitive in this evaluation. Different
patients and historical controls prevent treating this as an isolated 16K→32K effect.
A [stronger-updater trajectory-only follow-up](stronger-trajectory-only-protocol.md)
is in progress, with holdout results pending. These two self-update trajectories cannot establish that
all models need feedback, or that correctness feedback always prevents harmful skills.

No learned rule was repaired using holdout errors. The examples above are post-hoc
analysis of frozen libraries. Scores, response categories and patient-bootstrap
intervals describe these libraries on repeatedly evaluated patients, not a broad
distribution of independent learning trajectories.
