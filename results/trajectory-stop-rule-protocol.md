# Does deleting the learned tool-stop document recover diagnosis?

**Complete.** All four evaluations passed artifact audits and expanded-copy
checks. Deletion improves **40.500%→76.000%** against fresh two-seed controls
([results and paired interval](trajectory-stop-rule-results.md)). This post-hoc intervention follows the
[trajectory-only results](trajectory-only.md#learning-run-2-a-mistaken-tool-call-becomes-a-reason-to-stop).
At 250 cases, Learning run 2 scores 35.375%; 413 of 800 responses repeat a
tool-unavailable stop template. Every matching response follows a successful read
of the document containing that template and an unknown-tool error. That association
does not measure the effect of removing the document.
[Frozen machine-readable plan](trajectory-stop-rule-plan.json).

## Intervention and fresh control

Compare the [intact v99 library](skills/self-update-trajectory-only-learning2/v99)
with a [copy deleting only `imaging-confirmation-with-tool-validation`](skills/interventions/trajectory-only-learning2-v99-delete-tool-stop).
Keep all other files byte-identical, including restrictive lab instructions and
any references to the removed skill. Do not add corrected tool names, rewrite the
diagnosis prompt, replace the document, or resume learning. The library changes
from 12 skills to 11. Hashes and the exact removed-file digest are in the plan.

Run **fresh intact and deletion controls**, each with inference seeds **0 and 1**
on all original 400 holdouts. Historical 35.375% is context, not the fresh control.
Use Qwen3-30B-A3B-Instruct-2507-FP8, thinking off, 16K agent context, 4,096 output
tokens per call, 20 steps and 900 seconds. Keep tools, diagnosis prompt and scorer
unchanged. Serve one TP=1 replica per GPU, 32K server capacity, four cases in flight,
with a fresh server for every condition/seed. GPU 0 runs intact seeds 0 then 1;
GPU 1 runs deletion seeds 0 then 1. This adds **four evaluations**, not a new
training trajectory.

## Outcomes and limits

The primary endpoint is paired accuracy change, deletion minus fresh intact.
Report both seeds and their mean, all 400 cases per seed, with unfinished sessions
counted incorrect. Use the same disease-stratified patient bootstrap as the other
mechanism tests: 5,000 resamples, seed 20260924, keeping both inference seeds from
each patient together.

Also report the exact stop-template frequency, completed invalid-format answers,
valid-format unmatched answers, wrong target diagnoses, unfinished sessions and
their causes, disease counts, unknown-tool errors, clinical-tool calls, skill reads,
tokens and latency. The plan fixes the template expression before intervention
predictions. Do not equate all unmatched answers with refusals.

Deleting a document changes both its instructions and available context. This test
estimates the net effect of that document in this frozen library, not the effect
of one sentence, a general advantage of smaller libraries, or the benefit of a
different training capacity. Other instructions may still cause stopping or wrong
diagnoses. The hypothesis and document were selected after examining these same
holdouts; neither outcome is confirmation on independent patients. Report the
result even if deletion does not help.

## Scheduling and records

**Scheduling amendment, before any probe predictions:** each worker starts after
its own self-update supplementary queue at 50/150 cases completes, its assigned
GPU is free, and at least two hours remain in the allocation. GPU 0 waits for
Learning run 1; GPU 1 waits for Learning run 2. This replaces the original rule
requiring both queues to finish first, avoiding idle time on the earlier GPU.
The four evaluations, GPU assignments, seed order and scientific settings stay
unchanged; the machine-readable plan records the amendment time.
GPU 2 may continue its existing uniform-32K queue. This fills a potential gap
between queues without displacing their declared evaluations. The later
stronger-updater experiment waits for this probe to finish or be explicitly deferred.

Preserve expanded case traces and frozen snapshots in scratch, with per-run
serving manifests, source and file hashes, timing and artifact audits. No held-out
case or result enters a training reflection or changes any saved learned library.
