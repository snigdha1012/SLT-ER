# Architecture and experiment contract

## Keep the controller small

Use one Python package, plain files, and a separate model server. Avoid a workflow
framework, database, distributed scheduler, or generic plugin system in our own
code. DeepSeek Harness supplies the agent runtime; we supply experiment control.
Only create new modules when their first implementation is needed.

| Boundary | Responsibility | Current state |
| --- | --- | --- |
| Dataset | Inspect archive, map patients, construct observation/answer views | Implemented; observations isolated from controller labels |
| Split | Fix train/holdout membership and training order | Implemented and saved |
| Inference | Serve fixed model; validate API semantics | Six local vLLM replicas validated on A6000 GPUs |
| Harness adapter | Start clean sessions; expose permitted skills/tools | Implemented; actual Harness/MCP isolation integration tested |
| Skill store | Version persistent instruction files independently of traces | Snapshot helper implemented |
| Feedback/evaluation | Score final answer; reveal permitted feedback only | Frozen primary-diagnosis scorer implemented; learning feedback pending |
| Experiment runner | Sequence cases, snapshots, and frozen evaluations | Baseline implemented; sequential skill learning pending |

The deployed baseline configuration is documented in [baseline_protocol.md](baseline_protocol.md).
The skill-update transaction below remains a design for the next milestone.

The first runtime adapter should have two explicit operations: solve a case using
a fixed library; revise that library using the same training case's conversation
and allowed feedback. A separate inference client is useful for server diagnosis,
but must not become a second competing agent implementation.

## Information boundaries

The controller owns raw data, labels, scoring logic, split IDs, skill snapshots,
and all historical traces. The agent sees only current-case observations, its
current conversation, the current library, and permitted feedback during training.
Patient IDs, admission IDs, pathology membership, and hidden discharge/ICD fields
must not enter model prompts or tool payloads. Use opaque case tokens if needed.

Initial observation: history of present illness. Subsequent tools should expose
physical examination, requested laboratory tests, and selected imaging reports
according to an explicitly documented case protocol. Do not dump all tables into
the initial prompt and describe that as interactive MIMIC-CDM evaluation.

Keep answers in evaluator-only types and functions. Avoid one giant case object
that can accidentally be serialized into a prompt. Treat raw clinical text as data;
audit its original preparation and residual answer cues on training cases before
freezing the protocol. Any compatibility smoke cases drawn from real data should
come from the training side, never from the final holdout.

## Skill update transaction

1. Copy snapshot S_t into a fresh case workspace and initialize a fresh Harness
   home/session. Configure only that skill root.
2. Solve the training case with the library read-only. Finalize and persist the
   prediction before computing feedback.
3. The hidden evaluator returns only `correct` or `incorrect` for the first
   condition. Never include the true label, explanations, or evaluator internals.
4. Continue the same case session with a fixed reflection prompt and a bounded
   opportunity to edit skill files. Enable writes only to the working skill tree.
5. Stop the agent. Validate files, frontmatter, permitted paths, and size budgets.
   Snapshot the candidate as S_(t+1), with hashes and a diff saved outside the agent.
6. Discard the case workspace/home. The next case receives only S_(t+1).

The only cross-case learned state is the library. No previous conversation,
session summaries, generated helper files outside the library, or hidden tool
caches may carry forward. Initial S_0 should be empty for the simplest pilot;
record any later hand-authored seed library as an explicit experimental change.
An invalid revision retains S_t and records the failure. Infrastructure failures
must be distinguished from incorrect clinical predictions and must not generate
misleading clinical feedback.

The current snapshot helper copies bytes with checksums, rejects symlinks, and
refuses existing destinations. It assumes no concurrent writers and holds files
in memory; future bounded skill size makes this acceptable. Its manifest is a
completion marker, not a cryptographic signature or access-control mechanism.
Frontmatter validation, size budgets, diffs, and promotion policy are future work.

## Evaluation contract

Start with binary diagnosis feedback and a clearly labeled four-class primary
diagnosis endpoint. Define final-answer parsing before experiments: multiple,
missing, or invalid diagnoses need a fixed policy. Add original task metrics only
after implementing and checking the corresponding tools and evaluator.

Proposed checkpoints are 0, 10, 25, 50, and 100 training cases. Freeze this schedule
before the first learning run. Each checkpoint uses exactly the saved 400 cases,
fresh sessions, read-only skills, no feedback, and no updates. For the pilot, run
all holdout evaluations after training finishes; saved snapshots still produce
the learning curve while avoiding holdout-guided decisions during training.

Report accuracy, per-class accuracy, macro average, invalid outputs, timeouts,
tool use, token counts, and runtime. Keep infrastructure failure rates visible.
Because there is one held-out admission per patient, ordinary case bootstrap
confidence intervals are appropriate; use paired resampling to compare snapshots
on the same cases. Do not claim statistical improvement from a single point estimate.

S_0 is the fixed-library baseline. Later feedback conditions must use the same
student revision, split, order, generation configuration, and tool budget, while
keeping separate skill stores. Replicate with training-order/random-generation
seeds after the pilot works. Binary correctness, solved examples, guidelines, and
teacher advice are distinct supervision conditions, not interchangeable rewards.

## Run artifacts

Use one ignored directory per experiment. Save a resolved configuration and
manifest before running: source Git commit, archive/split checksums, engine and
Harness versions, model/tokenizer revision, GPU IDs, seed, generation settings,
case order, tool budget, feedback policy, and checkpoint schedule.

Keep `snapshots/`, `traces/`, `predictions/`, and `metrics/` separate. Never expose
the run directory itself to the agent. Resume only from a completed case and
snapshot, verifying the predecessor hash and configuration. A new condition gets
a new directory. A failed or truncated turn remains a recorded event.
