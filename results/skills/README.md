# Skills behind the reported results

[Back to results](../../README.md#results)

Published snapshots preserve the exact generated `SKILL.md` bytes and original
file/tree hashes. They are experimental outputs, including imperfect or incorrect
rules; publication does not endorse their clinical content. These selected files
were reviewed for patient identifiers before sharing. Raw patient records and
agent traces are not included.

## Correctness-only publication policies

[Results and interpretation](../publication-policy-results.md) ·
[Creation cases and hashes](publication-checkpoints.json).

| Policy | Training cases | Library | Created after case | Mean accuracy |
| --- | ---: | --- | ---: | ---: |
| Any case | 100 | [v37](publication-all-cases/v37) | 96 | 84.250% |
| Any case | 250 | [v78](publication-all-cases/v78) | 250 | 57.750% |
| Correct diagnosis | 100 | [v23](publication-correct-cases/v23) | 100 | 85.625% |
| Correct diagnosis | 250 | [v56](publication-correct-cases/v56) | 238 | 87.625% |

## Correctness-only self-update with a training replay gate

[Protocol](../replay-gate-protocol.md) · [Results and costs](../replay-gate-results.md).
Both models are Qwen3-30B-A3B-Instruct-2507-FP8; training engine seed 3.

| Training cases | Library | Created after case (1-based) | Mean accuracy |
| ---: | --- | ---: | ---: |
| 100 | [v33](self-update-correctness-only-replay/v33) | 93 | 83.000% |
| 250 | [v84](self-update-correctness-only-replay/v84) | 250 | 81.500% |

## Trajectory-only self-update

Neither correctness nor gold diagnosis is provided during reflection. Both models
in the loop are Qwen3-30B-A3B-Instruct-2507-FP8. All results below use the
original 400 patients and 16K diagnosis context. All four checkpoints are complete.
[Supplementary 50/150 results and audits](../trajectory-only-supplementary-results.md).
[Results and concrete skill examples](../trajectory-only.md).

| Learning run | Training cases | Library | Created after case | Mean accuracy |
| --- | ---: | --- | ---: | ---: |
| 1 | 50 | [v25](self-update-trajectory-only-learning1/v25) | 50 | 10.125% |
| 1 | 100 | [v51](self-update-trajectory-only-learning1/v51) | 99 | 10.250% |
| 1 | 150 | [v61](self-update-trajectory-only-learning1/v61) | 138 | 2.500% |
| 1 | 250 | [v100](self-update-trajectory-only-learning1/v100) | 247 | 14.000% |
| 2 | 50 | [v18](self-update-trajectory-only-learning2/v18) | 49 | 68.250% |
| 2 | 100 | [v37](self-update-trajectory-only-learning2/v37) | 95 | 79.125% |
| 2 | 150 | [v56](self-update-trajectory-only-learning2/v56) | 149 | 79.250% |
| 2 | 250 | [v99](self-update-trajectory-only-learning2/v99) | 245 | 35.375% |

Each library contains 12 skills. The [checkpoint map](checkpoints.json) records
creation steps separately from evaluation cutoffs and retains file/tree hashes.

## Qwen3.8 skill updates

| Evaluated after training cases | Library | Created after case | Skills | Seed 0 | Seed 1 | Mean |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 100 | [v23](qwen38-editor/v23) | 98 | 7 | 89.25% | 91.25% | 90.250% |
| 250 | [v58](qwen38-editor/v58) | 243 | 7 | 88.50% | 85.00% | 86.750% |

Each version folder contains `manifest.json` and the `skills/` directory. The
[checkpoint map](checkpoints.json) records the experiment, models, training cutoff
and library hash. Creation case and evaluation cutoff differ because a library
can remain unchanged across subsequent cases. The v58 files also match the
frozen case-250 seed-0 evaluation snapshot. The v23 transfer matches the recorded
case-100 checkpoint hash; its two evaluation scores are the previously published
results from the originating machine. See [experiment provenance](../stronger-editor.md).

## Qwen3.8 gold diagnosis updates: Learning run 2

| Evaluated after training cases | Library | Created after case | Skills | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 50 | [v13](qwen38-editor-gold-run2/v13) | 50 | 5 | 80.375% |
| 100 | [v29](qwen38-editor-gold-run2/v29) | 97 | 6 | 77.750% |
| 150 | [v35](qwen38-editor-gold-run2/v35) | 146 | 6 | 82.125% |
| 250 | [v57](qwen38-editor-gold-run2/v57) | 250 | 7 | 87.750% |

All four snapshots match both audited evaluations. [Results and failure counts](../qwen38-feedback.md#gt-second-learning-run).

## Qwen3.8 correctness-only updates: Learning run 1

| Evaluated after training cases | Library | Created after case | Skills | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 50 | [v18](qwen38-editor-correctness-only/v18) | 43 | 1 | 87.000% |
| 100 | [v19](qwen38-editor-correctness-only/v19) | 55 | 1 | 87.500% |
| 150 | [v20](qwen38-editor-correctness-only/v20) | 142 | 2 | 87.750% |
| 250 | [v26](qwen38-editor-correctness-only/v26) | 226 | 2 | 87.125% |

All four snapshots match both audited frozen evaluation libraries. See
[per-seed results and verification](../qwen38-feedback.md).

## Qwen3.8 correctness-only updates: Learning run 2

| Evaluated after training cases | Library | Created after case | Skills | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 50 | [v17](qwen38-editor-correctness-only-run2/v17) | 46 | 2 | 88.250% |
| 100 | [v31](qwen38-editor-correctness-only-run2/v31) | 96 | 2 | 82.125% |
| 150 | [v39](qwen38-editor-correctness-only-run2/v39) | 145 | 2 | 87.875% |
| 250 | [v55](qwen38-editor-correctness-only-run2/v55) | 242 | 4 | 90.500% |

All four snapshots match both audited evaluation libraries. This resumed trajectory retains its original ordered training prefix; deployment changes and failures are recorded in the [results](../qwen38-feedback.md#correctness-only-second-learning-run).

<a id="self-updated-skills"></a>

## Self-updated skills: Learning run 1

These snapshots come from the matched MoE feedback experiments, with 64K
reflection context from the first training case. Each snapshot matches both
seed-specific evaluation manifests, the saved training checkpoint and its original
file/tree hashes. Both seeds evaluate the same 400 holdout patients.

| Feedback | Training cases | Library | Created after case | Skills | Mean accuracy |
| --- | ---: | --- | ---: | ---: | ---: |
| Correctness-only | 50 | [v22](self-update-correctness-only/v22) | 50 | 12 | 85.625% |
| Gold diagnosis | 50 | [v19](self-update-gold/v19) | 49 | 10 | 83.750% |
| Correctness-only | 100 | [v35](self-update-correctness-only/v35) | 99 | 12 | 86.375% |
| Gold diagnosis | 100 | [v35](self-update-gold/v35) | 97 | 12 | 85.875% |
| Correctness-only | 150 | [v48](self-update-correctness-only/v48) | 145 | 12 | 81.500% |
| Gold diagnosis | 150 | [v44](self-update-gold/v44) | 146 | 12 | 91.500% |
| Correctness-only | 250 | [v85](self-update-correctness-only/v85) | 247 | 12 | 79.125% |
| Gold diagnosis | 250 | [v67](self-update-gold/v67) | 246 | 12 | 91.625% |

The two v35 libraries are different: version numbers are local to each experiment.
These are not snapshots from the historical run whose first 100 reflections used
16K. Each folder includes a skill-file index, the original manifest and complete
`skills/` contents. The [checkpoint map](checkpoints.json) also records the two
evaluation manifest hashes, audit hashes and scores for each self-update library.
All eight self-update checkpoint libraries and their two-seed evaluations are
complete. See [feedback results](../feedback.md) for the full learning curves.

## Self-updated skills: Learning run 2

All eight libraries and their two-seed evaluations are complete. These runs
started empty with training engine seed 2; they are not continuations of Learning run 1.
Every snapshot matches both audited evaluation manifests. Version numbers are
local to each run. See [results, protocol and deployment](../feedback-replications.md).

| Feedback | Training cases | Library | Created after case | Skills | Mean accuracy |
| --- | ---: | --- | ---: | ---: | ---: |
| Gold diagnosis | 50 | [v12](self-update-gold-r02/v12) | 48 | 7 | [86.375%](self-update-gold-r02/v12) |
| Correctness-only | 50 | [v20](self-update-correctness-only-r02/v20) | 49 | 12 | [75.500%](self-update-correctness-only-r02/v20) |
| Gold diagnosis | 100 | [v21](self-update-gold-r02/v21) | 99 | 11 | [89.500%](self-update-gold-r02/v21) |
| Correctness-only | 100 | [v40](self-update-correctness-only-r02/v40) | 96 | 12 | [78.000%](self-update-correctness-only-r02/v40) |
| Gold diagnosis | 150 | [v28](self-update-gold-r02/v28) | 141 | 12 | [89.625%](self-update-gold-r02/v28) |
| Correctness-only | 150 | [v55](self-update-correctness-only-r02/v55) | 150 | 12 | [88.250%](self-update-correctness-only-r02/v55) |
| Gold diagnosis | 250 | [v47](self-update-gold-r02/v47) | 250 | 12 | [87.000%](self-update-gold-r02/v47) |
| Correctness-only | 250 | [v91](self-update-correctness-only-r02/v91) | 249 | 12 | [84.125%](self-update-correctness-only-r02/v91) |

## Controlled intervention snapshots

The [appendix replacement test](../appendix-capacity-results.md) compares
[original 12 skills](interventions/appendix-capacity/intact),
[restore the appendix guide as a 13th skill](interventions/appendix-capacity/restore-13),
and [replace another guide while keeping 12 skills](interventions/appendix-capacity/swap-12).
All 12 fresh evaluations are complete; the exact source documents are preserved.

The [GT priority-rule test](../gt-priority-results.md) compares
[intact](interventions/gt-priority/intact),
[remove two priority passages](interventions/gt-priority/delete-priority),
and [remove the whole document](interventions/gt-priority/delete-document).
All 12 fresh evaluations are complete; the selective edit retains every other byte.

The completed [selective negative-ultrasound test](../stronger-chole-gate-results.md)
compares [intact](interventions/stronger-chole-gate/intact),
[remove the rule bundle](interventions/stronger-chole-gate/delete-negative-rule),
and [remove the whole document](interventions/stronger-chole-gate/delete-document)
with 12 fresh evaluations. All exact files and the four deleted spans are retained.


[Stronger trajectory-only 150-case library: intact](interventions/stronger-chole/intact)
and [delete the cholecystitis document](interventions/stronger-chole/delete-chole)
retain seven and six skills respectively. All eight fresh-control evaluations
are complete; [results and disease tradeoffs](../stronger-chole-results.md).


[Delete the tool-stop sentence from Qwen3.8 correctness-only Learning run 2, v31](interventions/qwen38-correctness-only-run2-v31-delete-stop)
contains the exact two-skill variant used in the 16K/32K mechanism comparison.
It is a manually defined deletion, not a new learned checkpoint.

## Qwen3.8 trajectory-only updates

Both learning runs start empty and receive neither evaluator correctness nor gold diagnosis during reflection. Qwen3.8-27B-FP8 updates the skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses.

| Learning run | Retained after training cases | Library | Created after case | Skills |
| ---: | ---: | --- | ---: | ---: |
| 1 | 50 | [v16](qwen38-editor-trajectory-only-learning1/v16) | 50 | 5 |
| 1 | 100 | [v25](qwen38-editor-trajectory-only-learning1/v25) | 74 | 6 |
| 1 | 150 | [v35](qwen38-editor-trajectory-only-learning1/v35) | 150 | 7 |
| 1 | 250 | [v51](qwen38-editor-trajectory-only-learning1/v51) | 250 | 8 |
| 2 | 50 | [v15](qwen38-editor-trajectory-only-learning2/v15) | 35 | 1 |
| 2 | 100 | [v18](qwen38-editor-trajectory-only-learning2/v18) | 67 | 2 |
| 2 | 150 | [v18](qwen38-editor-trajectory-only-learning2/v18) | 67 | 2 |
| 2 | 250 | [v19](qwen38-editor-trajectory-only-learning2/v19) | 227 | 2 |

Learning run 2 retains the **same v18 library at 100 and 150 cases**. Its creation at case 67 is distinct from the checkpoints at which it is evaluated. A fresh evaluation of unchanged skills can vary without any learning change.

Every original skill file and manifest matches the saved training snapshot byte for byte. The [provenance map](stronger-trajectory-only-provenance.json) records creation-step and library hashes; each folder links the complete Markdown instructions. These generated rules are not validated clinical guidance.

The 12 primary evaluations and aggregate source verification are complete; [primary accuracy and failure counts](../stronger-trajectory-only-results.md) are available. Primary paired comparisons and all eight supplementary 50/150 evaluations are complete; [supplementary results and paired comparisons](../stronger-trajectory-only-supplementary-results.md). See the [fixed protocol and training outcomes](../stronger-trajectory-only-protocol.md).

## Qwen3.8 trajectory-only updates with 16K reflection output

These are new empty-start trajectories, separate from the historical 4K-output
runs above. **All 50- and 100-case evaluations are complete.**

| Learning run | Retained after training cases | Library | Created after case | Skills |
| ---: | ---: | --- | ---: | ---: |
| 1 | 50 | [v26](qwen38-trajectory-only-output16k-learning1/v26) | 48 | 4 |
| 1 | 100 | [v47](qwen38-trajectory-only-output16k-learning1/v47) | 95 | 4 |
| 2 | 50 | [v23](qwen38-trajectory-only-output16k-learning2/v23) | 50 | 5 |
| 2 | 100 | [v49](qwen38-trajectory-only-output16k-learning2/v49) | 96 | 6 |

[Audited creation records and exact hashes](reflection-output-budget-provenance.json) ·
[Output-budget study](../reflection-output-budget.md).
