# Do the clinical rules explain the correctness-only decline?

**Status: protocol fixed before these evaluations; results pending.** These
post-hoc interventions test two candidates from [the mechanism report](skill-mechanisms.md).
They are frozen-library evaluations, not new learning trajectories or replacements
for the original learning curves. All sources are from correctness-only self-update,
Learning run 1. The diagnosis model is Qwen3-30B-A3B-Instruct-2507-FP8.

## Questions and exact interventions

| Condition | Starting library | Only change | Skill count |
| --- | --- | --- | ---: |
| case150-intact | v48 at 150 cases | None; shared fresh control | 12 |
| case150-delete-appendix | v48 | Delete `interpret-negative-appendix-ct` | 11 |
| case250-intact | v85 at 250 cases | None; fresh control | 12 |
| case250-restore-appendix | v85 | Add the exact v48 appendix document | 13 |
| case150-old-pancreatitis | v48 | Replace `diagnose-pancreatitis` with its exact v35 document | 12 |
| case150-delete-lab-gate | v48 | Delete `request-lab-for-pancreatitis` | 11 |
| case150-old-pancreatitis-delete-lab-gate | v48 | Both pancreatitis edits above | 11 |

The appendix document was removed at training case 154 (v48→v49). Testing removal
at 150 and restoration at 250 separates its contribution in two different
libraries. The restoration deliberately uses **13 skills during frozen evaluation**;
we do not discard a second document to make room. The learning capacity stays
12. This tests the document's contribution, not whether raising the training
capacity would have prevented the decline. Catalog size and prompt length also
change when a document is added or deleted.

The pancreatitis comparison is a four-condition factorial: current/older diagnostic
rule × retain/delete the separate mandatory-lab rule. The older v35 document also
requires elevated lipase; replacing it does **not** remove every lipase requirement.
We preserve the complete original documents, including descriptions, without
repairing their clinical advice. A null result for a single edit would not establish
that all laboratory gating is harmless.

[Exact frozen libraries](skills/interventions/clinical-rules) ·
[Source versions, edits and file hashes](clinical-rule-interventions.json).
Every unlisted file must remain byte-identical to its source. All seven libraries
must pass real Harness discovery/loading with synthetic responses before launch;
this is a runtime check, not clinical validation.

## Fixed evaluation and analysis

Seven unique conditions × inference seeds 0 and 1 = **14 evaluations** of the
original 400 holdout patients. The 150-case intact control is shared, not run twice.
Task order is seed 0 then seed 1, each in the table order; tasks are assigned round
robin to GPUs 0, 1 and 2. Each GPU runs one task at a time with a fresh server.

Diagnosis settings remain 16,384 context tokens, 4,096 output tokens per call,
20 steps, 900 seconds, thinking off, four workers per endpoint, TP=1. The server
supports 32K; the agent's effective context remains 16K. The pinned execution
checkout is `5b627d8e5106eb1c5452cc8327431af8a1a30c1e`. Prompts, tools, scorer,
patient order and model revision are unchanged. No holdout feedback is provided
and no skills are updated. Every unfinished case counts as incorrect.

Report all conditions, both seeds, accuracy, class-specific correct counts,
unfinished sessions and reasons, and resource usage. Prespecified paired contrasts:

- Delete appendix versus intact at 150.
- Restore appendix versus intact at 250.
- Each of the three pancreatitis variants versus intact at 150.
- Combined pancreatitis edit versus each single edit, to measure the additional
  contribution conditional on the other change.

Use 5,000 class-stratified patient bootstrap draws with both inference seeds kept
together (bootstrap seed 20260924). Report paired 95% intervals and correct/wrong/
unfinished transitions. These are exploratory, unadjusted intervals across multiple
contrasts, not independent confirmatory tests. Inspection of skill calls may explain
results but must not alter the frozen variants or select a favorable subset.

Before starting, record the protocol hash, exact variant hashes, tasks and allocation
headroom. Require enough time for all five waves plus audit reserve using recent
run timing. Preserve expanded per-case logs on scratch; archives are additional
backups only. Publish audited results even if the proposed mechanisms are unsupported.
