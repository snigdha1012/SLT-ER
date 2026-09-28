# Does external feedback improve skill learning?

Protocol fixed before the new learning runs and evaluations. Both 250-case
learning runs and the primary 100/250-case original-cohort evaluations are complete;
see [results and skill examples](trajectory-only.md). Uniform 32K separate-cohort
evaluations and supplementary 50/150 checkpoints remain in progress. The
[training audit summary](trajectory-only-training.json) records final versions,
checkpoint hashes, update outcomes and feedback-isolation checks. Across the two
runs, those checks cover 500 initial reflection messages, 2,416 case-read results
and 82 history-read results.
[Machine-readable plan](feedback-value-plan.json) · [Existing results](../README.md#feedback-comparison)

The current experiment compares correctness feedback with correctness plus the
gold diagnosis. Neither is an unsupervised control. An empty library also removes
experience accumulation, so it cannot isolate the contribution of feedback.

## Trajectory-only self-update

Start two empty skill libraries, using training engine seeds 1 and 2 and the same
ordered first 250 patients as the existing self-update experiments. Both diagnosis
and reflection use Qwen3-30B-A3B-Instruct-2507-FP8 at the recorded revision.
Reflection sees its own submitted answer, execution status, clinical observations,
and complete action trajectory. It receives **neither evaluator correctness nor
the gold diagnosis**, including when reviewing earlier training cases. Its own
answer is not independently confirmed. The private evaluator still records scores
for analysis; it cannot be accessed through the reflection tools.

Keep diagnosis context at 16K, reflection at 64K from case one, 4,096 tokens per
call, 20 steps and 900 seconds per session, thinking off, and the 12-skill /
32,000-byte capacity. Keep diagnosis prompts, clinical tools, skill validation,
patient order and sequential publication unchanged. The new reflection prompt
changes only passages that assume evaluator feedback is available.

Preserve every step and library version. Save checkpoints at 50, 100, 150 and
250 cases; prioritize original-400 holdout evaluation at **100 and 250**, with
inference seeds 0 and 1 and the original 16K diagnosis settings. This is eight
runs of 400 cases. Evaluate 50/150 only after the primary queue and report such
additional evaluations separately. Compare each trajectory with existing GT and
correctness-only trajectories using the corresponding training seed. Existing
comparators are historical runs, not simultaneously rerun controls.

**Information contrast:** trajectory-only versus correctness-only removes the
correctness bit from the same submitted-answer/status allowlist and history
interface. The historical GT condition exposes the full evaluator record,
including the gold diagnosis, formatting checks and runtime metadata. It is a
richer feedback package, not an otherwise byte-identical payload with only the
GT name added. This distinction follows the
[recorded feedback implementation](../src/clinical_skill_loop/learning/feedback.py)
and was checked against the original model-visible training messages.

Audit the actual initial reflection messages and every history/case tool response
against an explicit allowlist. Test isolation through real Harness/MCP sessions
before learning. Audit published libraries, patient separation, immutable source,
and private scoring as in previous experiments. A visible clinical observation
or the agent's own diagnosis can contain disease names; withholding evaluator
labels does not mean removing clinical evidence from the trajectory.

## Uniform 32K evaluation of final libraries

Evaluate **all eight existing final 250-case libraries plus empty skills** with
32K diagnosis context, seeds 0 and 1, on the fixed separate 400-patient cohort.
The plan records exact library tree hashes before any predictions. Use the same
model, output/step/time limits, tools and scoring. Each run starts a fresh server
at its recorded seed, single-GPU TP=1, up to four independent cases in flight.
No skill is changed, selected or removed for this comparison.

If the two trajectory-only runs reach 250, evaluate both final libraries on this
same cohort at 32K with both seeds, adding four evaluations. This eligibility rule
depends on completion, never on measured accuracy. The total 32K queue is therefore
18 required existing-library evaluations plus four completion-dependent runs.

This cohort is patient-disjoint from training and the original holdouts, but has
already been used for 16K evaluation and an appendix intervention. It is **not a
never-used test set**. The question is whether method rankings persist under a
uniform larger diagnosis budget. Historical 16K scores are descriptive references;
without fresh paired 16K controls, their differences are not clean causal context
effects. This test also does not remove the 16K diagnosis budget during learning.

## Analysis and execution

Report each seed, the two-seed mean, unfinished cases and reasons, disease-level
correct counts, tool/skill usage, tokens and wall time. Failed sessions remain in
the 400-case denominator. The report also partitions completed incorrect answers
by the existing scorer: invalid format, valid format with no single matched target
diagnosis, or a matched but incorrect target disease. Unmatched answers can include
other diseases, differentials, negation or abstention; this category alone does not
identify refusal to diagnose. This reporting detail does not change any score.
Primary comparisons are GT versus correctness-only
within updater and training seed; stronger versus self updater within feedback
and training seed; each library versus empty; and trajectory-only versus the
matched self-update conditions. Report 95% paired patient-bootstrap intervals,
stratified by disease with both inference seeds kept together (5,000 resamples,
bootstrap seed 20260924). These intervals condition on the learned libraries;
400 patients times two seeds are not 800 independent patients. Two learning
trajectories do not establish a universally best feedback method.

Use two GPUs for the two independent sequential learning runs and the third for
the existing-library 32K queue. After learning, use the freed GPUs for checkpoint
holdouts and the additional final-library evaluations. Do not shrink budgets to
fit a deadline. Stop learning at a committed case boundary if allocation headroom
runs low; preserve incomplete queues and resume without restarting training.

Keep expanded per-case solve/reflection/evaluation traces and all skill versions
browsable. Write growing experiment records and backups to scratch, with node-local
runtime working files. Archive copies supplement expanded records; they never
replace them. Capacity pilots are separate from formal experiments, and servers
restart after pilot traffic before recorded inference seeds are used.

## Reproduce the aggregate comparisons

After the declared evaluations pass their audits, collect both inference seeds
with the [reporting script](../scripts/evaluation/collect_feedback_value.py):

```bash
python -m scripts.evaluation.collect_feedback_value \
  --control-root /path/to/experiment-control \
  --durable-root /path/to/archive-backups \
  --historical-runs /path/to/runs \
  --output-dir /path/to/new-report-directory
```

The collector rechecks archived prediction/event hashes, the frozen patient
order, selected libraries, actual inference settings and committed plan. It also
rechecks trajectory-only feedback isolation in the expanded training records.
Historical original-holdout comparisons must match the exact manifest, audit
and score already published in `feedback-replications-data.json`.
`--section original` or `--section uniform` can collect a complete section
without waiting for the other; neither permits an incomplete seed pair.

Render a complete collected section as a reviewable Markdown report:

```bash
python -m scripts.evaluation.render_feedback_value \
  /path/to/new-report-directory/uniform-32k-results.json \
  --section uniform \
  --output /path/to/new-report-directory/uniform-32k-results.md
```

Use `--section original` for the primary original-400 report and
`--section supplementary` for the separately collected 50/150 checkpoints.
The renderer checks seed pairs, denominators, means and contrast directions;
the collector remains responsible for artifact and protocol audits. Review
the report's interpretation before publication.

With matplotlib installed, plot the complete original-400 comparison separately
from the existing GT/correctness-only figure:

```bash
python -m scripts.evaluation.plot_feedback_value \
  /path/to/new-report-directory/trajectory-only-original400-results.json \
  --output-prefix /path/to/new-report-directory/trajectory-only-comparison
```

Add `--supplementary /path/to/trajectory-only-supplementary-results.json` only
after both supplementary seed pairs at both checkpoints are complete. The plot
uses the original-400 empty baseline from its recorded counts, preserves the GT
and correctness-only colors, and records input hashes beside the PNG/SVG files.


## Supplementary checkpoints: scheduling amendment, September 28

The original protocol reserved 50/150-case evaluations until after the primary
queue. Before any of these supplementary predictions, the
[supplementary plan](feedback-value-supplementary-plan.json) now permits each
training GPU to begin them once **its own** 100/250-case original-holdout and
final-library separate-cohort evaluations have all passed audits. The other GPU
may continue the existing-library 32K queue. This uses otherwise idle GPUs;
no primary evaluation is displaced.

Evaluate both 50 and 150 cases from each trajectory-only learning run, using
original-400 holdouts, 16K diagnosis context and both inference seeds. The
checkpoints were already saved by the original plan. Eligibility depends on
completion and at least two hours of allocation headroom, never on accuracy.
Reuse an already audited identical library under matching evaluation settings;
otherwise run a fresh evaluation. These eight possible runs are supplementary
and will be reported separately from the predeclared 100/250 primary comparison.
