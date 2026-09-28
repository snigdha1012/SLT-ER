# Does restored appendix guidance transfer to different patients?

**Status: protocol fixed before these four evaluations; results pending.**
The [original-holdout intervention](clinical-rule-interventions.md) found that
adding the removed appendix document to the 250-case correctness-only library
improves accuracy from 79.500% to 85.500%. This follow-up tests the **same edit**
on the separate [400-patient cohort](new-patient-confirmation.md).

## Selection and fixed comparison

This follow-up was selected **after** the original-holdout result. The separate
cohort is patient-disjoint from all 1,000 training patients and the original
400 holdouts, but it has already been used to evaluate the eight unedited final
libraries. It is not a never-used test set. The edit was motivated by the training
history and original holdout, not by reviewing errors in this separate cohort.
No new-patient error will be used to revise the document or choose another edit.

| Condition | Frozen library |
| --- | --- |
| Intact | Correctness-only self-update Learning run 1, v85 at 250 cases; 12 skills |
| Restore appendix | Exact v85 plus the exact `interpret-negative-appendix-ct` document from v48; 13 skills |

Reuse the [already published byte-verified snapshots](skills/interventions/clinical-rules)
and their [source/edit manifests](clinical-rule-interventions.json). No new skill
text is generated. The 13-skill exception applies only to frozen evaluation;
training remains capped at 12. This tests this restoration, not a larger-capacity
learning policy or medical validity of every instruction.

Both conditions receive fresh inference seeds 0 and 1. The historical new-patient
75.375% for v85 is background, not the control substituted into this comparison.
Use `splits/confirmation400-matchedmix-seed20260924.json`, SHA-256
`48ad15c9971ef607bd2d80a8716fa280141b3911d11043dc370bf1e05b87a24c`,
with its saved case order and pathology mixture.

Task order: intact seed 0 (GPU 1), restoration seed 0 (GPU 2), intact seed 1
(GPU 1), restoration seed 1 (GPU 2). Each GPU processes its tasks sequentially,
with a fresh server per evaluation. Start only after the preceding early-imaging
tasks on GPUs 1 and 2 have completed and retained their expanded logs; the last
early-imaging task can continue independently on GPU 0.

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses, thinking off. Preserve 16K agent
context, 4,096 output tokens per call, 20 steps, 900 seconds, TP=1, four workers
per endpoint and 32K server context. The execution checkout remains
`5b627d8e5106eb1c5452cc8327431af8a1a30c1e`. Prompts, tools, scorer and model
revision stay fixed. Holdouts cannot receive feedback or change skills.

## Analysis and retention

Report both seeds and the paired restoration-minus-intact accuracy difference,
with a 95% interval from 5,000 class-stratified patient bootstrap draws, retaining
both seeds together (bootstrap seed 20260924). Also report disease-specific
correct counts, errors and unfinished sessions, successful loads of the restored
document, and resource use. Every failed attempt counts as incorrect. Publish
null or negative results as well as positive ones. Do not pool these patients
with the original holdout or replace any historical learning-curve cell.

The hypothesis is transfer of the **restoration effect**, not selection of a
best checkpoint. A benefit would support this edit on another patient cohort;
it would not establish that every deleted skill should be retained. Adding the
document also changes catalog size and prompt consumption.

Record protocol and snapshot hashes before predictions. Require measured timing
headroom for both waves and audit reserve. Audit all four runs and preserve
expanded `cases/0000` through `cases/0399` on scratch, plus backup archives.
