# Do the clinical rules explain the correctness-only decline?

**Status: all 14 evaluations completed and passed artifact audits.** These
post-hoc interventions test two candidates from [the mechanism report](skill-mechanisms.md).
They are frozen-library evaluations, not new learning trajectories or replacements
for the original learning curves. All sources are from correctness-only self-update,
Learning run 1. The diagnosis model is Qwen3-30B-A3B-Instruct-2507-FP8.

## What the intervention establishes

**Restoring the appendix document improves the 250-case library by 6.000 points.**
The fresh intact control scores **79.500%**; adding back the exact removed
v48 document scores **85.500%**, with a paired 95% interval for the gain of
**3.250–8.750 points**. Appendicitis contributes **37 of 48** additional correct
answers across both seeds. Among true appendicitis cases, diverticulitis answers
fall **33→6**. Unfinished sessions rise **5→7**, so fewer failures do not explain
the improvement. The restored document is successfully loaded in **351/800**
sessions. This supports a useful contribution in the later library; it does not
assign all historical decline to the case-154 deletion or prove that removing
the training capacity limit would prevent it.

Removing the same document at 150 cases lowers accuracy **80.500%→78.625%**
and loses 21 appendicitis answers. The overall interval, **−4.750 to +1.000
points**, includes zero. The restoration evidence is stronger than this removal
comparison; neither establishes a benefit in every possible library.

**The pancreatitis changes reveal a diagnostic tradeoff, not a uniformly better rule.**
Restoring the earlier diagnostic document alone scores **83.375%**; deleting the
mandatory-lab document alone scores **81.500%**; doing both scores **84.125%**,
versus **80.500%** intact. Only the combined edit's overall interval excludes
zero (**+3.625 points; 0.625–6.750**). It gains **48 pancreatitis** answers but
loses **24 cholecystitis** answers across both seeds. Cholecystitis patients
answered as pancreatitis increase **7→60**.

The older document explicitly prioritizes biliary pancreatitis and rejects
cholecystitis without specified imaging signs; both old and new documents
require elevated lipase. Thus this is not a clean test of removing the lipase
requirement. Nor is mandatory testing independently shown harmful: deleting
that document alone loses **11 pancreatitis** answers. The diagnostic document
shifts the balance between diseases; these comparisons do not establish which
individual sentence causes the shift.

## Accuracy and disease tradeoffs

| Frozen library | Seed 0 | Seed 1 | Mean | Unfinished / 800 | Appendicitis correct / 356 | Pancreatitis correct / 190 | Cholecystitis correct / 162 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [150-case intact](skills/interventions/clinical-rules/case150-intact) | 80.00% | 81.00% | 80.500% | 3 | 336 | 131 | 100 |
| [Delete appendix document](skills/interventions/clinical-rules/case150-delete-appendix) | 76.75% | 80.50% | 78.625% | 0 | 315 | 135 | 102 |
| [250-case intact](skills/interventions/clinical-rules/case250-intact) | 78.50% | 80.50% | 79.500% | 5 | 299 | 143 | 122 |
| [Restore appendix document](skills/interventions/clinical-rules/case250-restore-appendix) | 85.50% | 85.50% | **85.500%** | 7 | 336 | 149 | 128 |
| [150-case: earlier pancreatitis document](skills/interventions/clinical-rules/case150-old-pancreatitis) | 83.75% | 83.00% | 83.375% | 3 | 343 | 174 | 75 |
| [150-case: delete mandatory-lab document](skills/interventions/clinical-rules/case150-delete-lab-gate) | 81.25% | 81.75% | 81.500% | 2 | 344 | 120 | 113 |
| [150-case: both pancreatitis edits](skills/interventions/clinical-rules/case150-old-pancreatitis-delete-lab-gate) | 85.00% | 83.25% | **84.125%** | 0 | 343 | 179 | 76 |

*Each mean uses two seeds on the same 400 patients. Counts span 800 attempts,
not 800 independent patients. All 20 unfinished sessions across the 5,600
attempts count as incorrect: 18 step-budget failures and two `max-tokens`
endings. Historical means are not substituted for these fresh controls.*

| Prespecified change versus control | Accuracy change (points) | Paired 95% interval |
| --- | ---: | ---: |
| Delete appendix at 150 versus intact at 150 | −1.875 | [−4.750, +1.000] |
| Restore appendix at 250 versus intact at 250 | +6.000 | [+3.250, +8.750] |
| Earlier pancreatitis document versus intact at 150 | +2.875 | [−0.125, +6.000] |
| Delete mandatory-lab document versus intact at 150 | +1.000 | [−1.375, +3.250] |
| Both pancreatitis edits versus intact at 150 | +3.625 | [+0.625, +6.750] |
| Both edits versus earlier pancreatitis document alone | +0.750 | [−1.125, +2.750] |
| Both edits versus mandatory-lab deletion alone | +2.625 | [−0.500, +5.625] |

Intervals use 5,000 class-stratified patient bootstrap draws, keeping both seeds
together. They are exploratory and unadjusted for multiple comparisons. The
appendix restoration uses 13 skills rather than 12; no learned version or
historical curve is overwritten. The pancreatitis comparison shares the fresh
150-case intact control with the appendix removal.

[All disease counts, confusion tables, execution costs, transitions and audit hashes](clinical-rule-results.json) ·
[Collector](../scripts/evaluation/collect_clinical_rule_interventions.py) ·
[Protocol as committed before evaluation](https://github.com/jiaweixu98/skillLearningLoop/blob/a04f7f12cef32809b4afe67e79ed76cb0510f927/results/clinical-rule-interventions.md).

The [completed transfer follow-up](appendix-transfer.md) reproduces the appendix
restoration benefit on the separate 400-patient cohort: **75.500%→80.750%**
(**+5.250 points; paired interval 2.500–8.000**), with fresh two-seed controls.
That cohort was already used for whole-library evaluation; it is not a never-used
test set. Historical curve cells remain unchanged.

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
