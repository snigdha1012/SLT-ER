# Which new settings are worth testing?

Status: the first setting is now [complete and audited](publication-policy-results.md);
the other settings remain proposals. These choices follow the
[mechanism evidence](skill-mechanisms.md) and the completed
[training replay experiment](replay-gate-results.md).

The next question should be **what evidence authorizes a reusable update**, not
simply whether more reflection or more checking helps. The replay gate added
4,144 diagnosis sessions without preventing the 100-to-250-case decline. It also
made different accept/reject decisions under its two individual samples for
51 of 131 tested candidates. Increasing that buffer is not the first priority.

## First: publish updates only after a correct diagnosis

**Question:** does allowing updates after failed diagnoses make correctness-only
learning less reliable, because the updater lacks the true answer?

There is a concrete motivation: an unfinished answer marked incorrect led to an
invented diagnostic explanation, and a wrong answer led to a rule preserving the
model's preferred diagnosis. See the [traced training cases](skill-mechanisms.md#at-100-cases-inferred-labels-and-competing-diagnostic-templates).
This is not proof that every update after an error is harmful.

Compare two new trajectories from empty libraries:

| Arm | Reflection | Publication rule |
| --- | --- | --- |
| All-case updates | After every case | Publish any normally validated proposal |
| Correct-case updates | After every case | Publish a normally validated proposal only when the current diagnosis completed and scored correct |

Both use Qwen3-30B-A3B-Instruct-2507-FP8 for diagnosis and reflection, the original
patient order, correctness-only feedback, and training engine seed 3. Keep 16K
diagnosis, 64K reflection, 4,096 output tokens, 20 steps, the same prompts/tools,
and the 12-skill/32,000-byte limit. Disable the replay gate in both arms.

Run reflection even when its proposal cannot be published. This preserves the
opportunity to inspect proposed changes and avoids combining a publication rule
with a reflection-skipping optimization. Record policy-blocked proposals
separately from validation failures and intentional no-change decisions.

**Important boundary:** earlier incorrect cases remain accessible in history in
both arms. This tests *when updates may be published*, not learning exclusively
from successful evidence. A correct diagnosis also does not establish that its
reasoning, treatment, or proposed skill is correct.

Use 250 training patients. The primary endpoint is the two-seed mean at 250;
100 is a prespecified secondary checkpoint. Preserve 50 and 150 libraries without
automatically adding evaluations. Evaluate each arm at 100 and 250 on the same
400 patients with fresh inference seeds 0 and 1: 3,200 total holdout sessions.
Do not choose checkpoints or revise the policy from holdout errors.

Report accuracy, per-disease correct counts, unfinished sessions, publication and
rejection counts, tokens and measured time. For accuracy differences, resample
patients while keeping each patient's paired arm/seed observations together.
Two inference seeds are not independent learning repetitions. Once libraries
diverge, subsequent diagnoses and reflection inputs also diverge; matching the
engine seed does not make later requests identical.

An advantage would support this publication policy on this trajectory. It would
not establish that incorrect cases contain no useful information: fewer updates
and greater retention of old instructions are alternative explanations. A later
score-independent thinning control would address update frequency **if** the
initial result warrants it; it is not a prerequisite for observing the policy.

Suggested readable run names: `correct_only_all_cases_seed3` and
`correct_only_publish_after_correct_seed3`. Keep policy configuration separate
from feedback mode and model configuration, include it in manifests and resume
checks, and audit each publication against the scored training result. Never
implement this only as a prompt request that the model can ignore.

## Second: compare updaters given exactly the same experience

**Question:** when the parent library and observed case are identical, does the
update model produce a more useful change?

The current [same-patient examples](skill-mechanisms.md#second-example-the-same-training-patient-the-same-gt-feedback-condition)
are informative, but the models did not necessarily see the same diagnostic
trajectory or parent library. Comparing final learning curves mixes writing
ability with the different experiences each evolving agent creates.

Freeze a common training-only evidence packet: parent library, case trajectory,
permitted history and GT feedback. Give byte-identical copies to
Qwen3-30B-A3B-Instruct-2507-FP8 and Qwen3.8-27B-FP8. Each proposes one update using
the normal validation tools. Retain no-change and failed submissions rather than
selecting only attractive examples. Compare the parent and both resulting
libraries using the **same diagnosis model** and patients.

Begin with one engineering packet to verify isolation and artifact capture;
it is not a model comparison result. Before the measured experiment, fix a small
packet set by training positions, without selecting from holdout performance.
Include both updater sources when choosing parent libraries so one model does
not exclusively inherit its own writing style. This is a set of independent
one-update comparisons, not another sequential learning curve.

Use a common declared context/output ceiling with sufficient room for both
models, record thinking settings and actual usage, and count truncations. Equal
token ceilings do not imply equal compute or equal reasoning conditions. The
claim concerns the tested model configurations, not an abstract model ability.
Predefine the packet count and evaluation budget before measuring results;
many candidate libraries can otherwise make this more expensive than training.

This would make the updater comparison more interpretable. It would not prove
which model learns better over 250 sequential cases, nor that clearer Markdown
causes better diagnosis.

## Third: separate procedural learning from diagnostic-rule learning

**Question:** is correctness-only feedback sufficient to learn useful tool-use
habits, but too ambiguous to support new disease rules?

Compare ordinary correctness-only reflection with a version limited to reusable
tool-use procedures: registered names, retry limits, missing-data handling and
submission format. The restricted arm may not add disease-specific thresholds
or diagnosis-priority instructions. Keep the diagnosis agent and tool catalog
unchanged. This follows both the [tool-use examples](skill-mechanisms.md#stronger-updater-example-a-clearer-tool-use-guide)
and the documented diagnostic-template errors.

This is less ready than the publication experiment: clinical interpretation and
procedure overlap, so an English prompt alone cannot guarantee the restriction.
First define examples and a blinded content-audit rubric, report violations,
and label the setting as a requested content restriction unless enforcement is
actually implemented. Do not quietly use another strong model to clean the
skills; that would introduce a second intervention.

## Execution order

The first experiment is complete: its intervention is deterministic, inexpensive
relative to replay, and directly motivated by recorded failures. Two GPUs can
run the two sequential trajectories independently; the third can evaluate
frozen checkpoints. Each trajectory itself remains sequential. Measure initial
throughput before promising a finish time, and preserve expanded case logs and
all versions on scratch.

Prepare the shared-experience updater experiment next. Defer larger replay
buffers, blanket context increases and extra skill capacity: the existing data
already show that more successful execution or more checking does not by itself
establish better learned guidance.

The focused [tool-interface deletion study is also complete](tool-interface-factorial-results.md).
Removing both suspect documents improves 57.750%→77.750%, with much smaller
single-deletion gains. This supports a joint contribution to execution failure;
it does not test a prospective publication check. Correct diagnoses do not
guarantee accurate explanations of how tools work. Any new gate must check the
actual tool interface, rather than assuming procedural content is safe.
