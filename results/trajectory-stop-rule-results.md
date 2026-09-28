# Frozen tool-stop document deletion: audited results

[Protocol](trajectory-stop-rule-protocol.md) · [Aggregate data](trajectory-stop-rule-results.json) ·
[Intact v99](skills/self-update-trajectory-only-learning2/v99) ·
[Exact deletion library](skills/interventions/trajectory-only-learning2-v99-delete-tool-stop)

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses the original 400 patients at 16K context. Each condition uses fresh inference seeds 0 and 1. The deletion removes one entire document from the final trajectory-only Learning run 2 library; all other skill files remain byte-identical.

| Condition | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seed 0 / 1 | Stop-template answers, seed 0 / 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fresh intact library | 41.750% | 39.250% | **40.500%** | 3 / 3 | 182 / 196 |
| Delete tool-stop document | 75.750% | 76.250% | **76.000%** | 5 / 15 | 0 / 0 |

Deletion minus fresh intact control: **+35.500 percentage points**, paired 95% interval **+31.250 to +39.500**. Intervals resample patients within disease and retain both seeds together. All unfinished sessions count as incorrect.

The stop-template count matches the predeclared expression in final answers, not mentions in reasoning or tool output. Other unmatched diagnoses are not automatically classified as refusals.

| Disease | Intact correct, seed 0 / 1 | Deletion correct, seed 0 / 1 | Patients per seed |
| --- | ---: | ---: | ---: |
| Appendicitis | 85 / 80 | 170 / 170 | 178 |
| Cholecystitis | 55 / 54 | 76 / 74 | 81 |
| Diverticulitis | 1 / 3 | 23 / 20 | 46 |
| Pancreatitis | 26 / 20 | 34 / 41 | 95 |

This post-hoc test uses repeatedly evaluated patients. It estimates the net effect of deleting this document, including its context cost; it does not isolate one sentence or establish a general advantage of smaller libraries. Other restrictive instructions remain.

The document has a large harmful effect in this frozen library: removing it eliminates
the prescribed stop template and improves both seeds and all four disease groups.
Appendicitis accounts for 175 of the 284 additional correct answers across the
two seeds. This does not mean that every answer improves: 22 formerly correct
sessions become wrong or unfinished.

Recovery is incomplete. The deleted library remains below the historical empty-skill
mean of 80.750%, and unfinished sessions increase from **6 to 20**. All 20 deletion
failures exhaust the step budget; the intact control has five step-limit failures
and one `max-tokens` ending. Thus the accuracy gain is not a reduction in unfinished
sessions. Other rules and execution limits still matter.

Use **40.500%**, the fresh intact control, for the intervention contrast. The
historical evaluation of this same library scored 35.375%; substituting that
number would overstate the measured deletion gain. This is evidence about one
document in one learned library, not a general claim about trajectory-only learning
or a test of the skill-capacity limit.
