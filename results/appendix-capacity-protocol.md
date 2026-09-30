# Can appendix guidance be restored without increasing skill capacity?

## Question and selection

The first correctness-only self-update run deletes `interpret-negative-appendix-ct`
at case 154 to make room for `differentiate-perforation-abscess`. The original
restoration experiment adds the exact old appendix document to the final v85
library, raising its size from 12 to 13 skills. It improves accuracy on both
patient cohorts. This follow-up asks whether a specified replacement can retain
that benefit with 12 skills. It is selected after those results, not an untouched
confirmation of the historical mechanism.

## Three fixed conditions

All conditions start from correctness-only self-update Learning run 1's final
250-case v85 library. Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses every patient.

| Condition | Change from v85 | Skills |
| --- | --- | ---: |
| Intact | None; fresh control | 12 |
| Restore-13 | Add the exact v48 appendix document | 13 |
| Swap-12 | Add that document and remove v85's `differentiate-perforation-abscess` | 12 |

All other bytes remain unchanged. No clinical advice is rewritten. The swapped
out filename is selected from the recorded case-154 replacement, not evaluation
performance. Its final contents may differ from its original creation; this is
not a full reversal of case 154 or a test that a different training capacity
would have prevented regression. The swap is a two-document intervention.

## Evaluation

Three conditions × two inference seeds × two 400-patient cohorts = 12 evaluations.
Use the original `train1000-holdout400-seed42.json` holdouts and the separate
`confirmation400-matchedmix-seed20260924.json` patients. Both were evaluated
previously. Both now use the same **16K diagnosis context**, 4,096 per-call output
limit, 20 steps, 900 seconds, thinking off, original prompt/tools/scorer and fixed
model revision. Every unfinished answer counts as incorrect. No feedback or
skill updates occur during evaluation. Every condition receives fresh seed-0
and seed-1 controls; historical scores are not substituted or overwritten.

Use three A100 GPUs as independent TP=1 servers, four workers per endpoint,
32K server context with 16K effective agent context, memory utilization 0.92,
auto KV dtype, and a fresh server for each run. The task plan rotates condition
assignment across GPUs. Readiness checks perform no clinical generation probes.

## Fixed analysis

Report all three pairwise contrasts on each cohort, both seeds, disease counts,
unfinished attempts, skill reads and cumulative token usage. The primary contrast
is **Swap-12 minus intact on the original cohort**. Transfer of that contrast is
reported separately. Restore-13 minus intact repeats the previous edit with fresh
controls; Swap-12 minus Restore-13 measures the effect of removing the replacement
document conditional on appendix restoration.

Use 5,000 class-stratified patient bootstrap draws, keeping both inference seeds
together; seed 20260924. These exploratory intervals are unadjusted for multiple
comparisons. A non-significant Swap-12 versus Restore-13 difference is not proof
of equivalence. The study does not identify a general retention policy, validate
clinical statements, or show that every sentence in either document is useful.
Skill count is preserved in Swap-12, but text length and catalog content change.

Freeze protocol, snapshots, source hashes and task assignment before inference.
Validate all three libraries through real Harness discovery/loading using synthetic
responses. Audit each complete evaluation and preserve expanded cases/0000–0399
and exact skill snapshots on scratch, with local browse links and archive backups.
Publish all outcomes, including null results and regressions. Training histories
and earlier learning curves remain unchanged.
