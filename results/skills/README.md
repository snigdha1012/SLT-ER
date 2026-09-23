# Skills behind the reported results

[Back to results](../../README.md#results)

Published snapshots preserve the exact generated `SKILL.md` bytes and original
file/tree hashes. They are experimental outputs, including imperfect or incorrect
rules; publication does not endorse their clinical content. These selected files
were reviewed for patient identifiers before sharing. Raw patient records and
agent traces are not included.

## Qwen3.8 skill updates

| Evaluated after training cases | Library | Created after case | Skills | Seed 0 | Seed 1 | Mean |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 100 | [v23](qwen38-editor/v23) | 98 | 7 | 89.25% | 91.25% | 90.250% |
| 250 | [v58](qwen38-editor/v58) | 243 | 7 | 88.50% | Pending | Pending |

Each version folder contains `manifest.json` and the `skills/` directory. The
[checkpoint map](checkpoints.json) records the experiment, models, training cutoff
and library hash. Creation case and evaluation cutoff differ because a library
can remain unchanged across subsequent cases. The v58 files also match the
frozen case-250 seed-0 evaluation snapshot. The v23 transfer matches the recorded
case-100 checkpoint hash; its two evaluation scores are the previously published
results from the originating machine. See [experiment provenance](../stronger-editor.md).

## Self-updated skills awaiting upload

These results were produced on the collaborator's machine. Their skill folders
are not yet in this repository; score links currently open the result records.
Do not substitute similarly numbered versions from the older 1,000-case run.

| Feedback | Training cases | Library reported | Mean accuracy | Result record |
| --- | ---: | --- | ---: | --- |
| Gold diagnosis | 50 | Verify from the saved checkpoint | 83.750% | [50-case results](../feedback.md#additional-checkpoints-at-50-and-150-cases) |
| Correctness-only | 50 | Verify from the saved checkpoint | 85.625% | [50-case results](../feedback.md#additional-checkpoints-at-50-and-150-cases) |
| Gold diagnosis | 100 | v35 | 85.875% | [100-case results](../feedback.md#correctness-only-versus-gold-diagnosis-feedback-at-100-cases) |
| Correctness-only | 100 | v35 | 86.375% | [100-case results](../feedback.md#correctness-only-versus-gold-diagnosis-feedback-at-100-cases) |
| Gold diagnosis | 250 | v67 | 91.625% | [250-case results](../feedback.md#matched-feedback-comparison-at-250-cases) |
| Correctness-only | 250 | v85 | 79.125% | [250-case results](../feedback.md#matched-feedback-comparison-at-250-cases) |

For each missing snapshot, publish the original `manifest.json` and complete
`skills/` folder under a distinct experiment directory, for example
`self-update-gold/v35/` or `self-update-correctness-only/v35/`. Record the training
cutoff, creation case and evaluation library hash in the checkpoint map, check
for patient-specific content, and update the score link to the published folder.
Version numbers are local to an experiment: the two v35 libraries are different.
Any modified or redacted copy must be labeled as such and must not be described
as the exact evaluated snapshot.
