# Useful guidance and a harmful rule can coexist in one skill

**All 12 fresh evaluations, six paired comparisons and the prespecified wording
review are complete and audited.** On the original 400 patients, selective
removal improves accuracy **78.250%→84.250%** and exceeds whole-document
deletion (**80.500%**). It gains cholecystitis answers without losing pancreatitis
answers. The separate cohort has the same numerical ordering, but its intervals
cross zero: transfer of the overall gain is not established.

[Fixed protocol](stronger-chole-gate-protocol.md) · [Exact deleted spans](stronger-chole-gate.diff) ·
[Source and variant hashes](stronger-chole-gate-intervention.json) ·
[Audited results](stronger-chole-gate-results.json) · [Wording counts](stronger-chole-gate-wording.json).
The protocol records status at declaration; this page records completion.

## What changed

Qwen3.8-27B-FP8 learned this trajectory-only **150-case v35** library;
Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses every holdout. Selective deletion
removes **four fixed spans, 2,292 of the document’s 8,646 bytes**, prescribing
biliary colic when ultrasound lacks inflammatory findings and reinforcing that
exclusion. No replacement clinical advice is added. The library still has seven
skills. Positive ultrasound guidance, other imaging criteria, the wall-thickening
exception with its pancreatitis redirect, CT fallback and management remain
byte-identical. Whole-document deletion retains six skills.

This tests an instruction bundle, not one sentence or all imaging requirements.
All three conditions receive new controls here; none of the preceding
[whole-document experiment’s scores](stronger-chole-results.md) are substituted.

## Same skill library, three interventions

![Accuracy and disease-specific correct counts for the three fresh conditions.](../figures/stronger-chole-gate.png)

*Two inference seeds on the same 400 patients per cohort. Correct counts sum
both seeds; accuracy averages them. All unfinished attempts count as incorrect.
The separate cohort was used before. [SVG](../figures/stronger-chole-gate.svg) ·
[Plot code](../scripts/evaluation/plot_stronger_chole_gate.py). Bars are observed
means/counts; paired intervals are below.*

| Cohort / diagnosis context | Intact | Remove negative-ultrasound rule | Remove whole document |
| --- | ---: | ---: | ---: |
| Original 400 / 16K | [78.250%](skills/interventions/stronger-chole-gate/intact) | [84.250%](skills/interventions/stronger-chole-gate/delete-negative-rule) | [80.500%](skills/interventions/stronger-chole-gate/delete-document) |
| Separate 400 / 32K | [79.250%](skills/interventions/stronger-chole-gate/intact) | [81.875%](skills/interventions/stronger-chole-gate/delete-negative-rule) | [80.250%](skills/interventions/stronger-chole-gate/delete-document) |

| Cohort | Difference: first minus second | Change (pp) | Paired 95% interval (pp) |
| --- | --- | ---: | --- |
| Original | Rule removal − intact | +6.000 | +3.250 to +8.750 |
| Original | Document removal − intact | +2.250 | -1.003 to +5.375 |
| Original | Rule removal − document removal | +3.750 | +0.875 to +6.750 |
| Separate | Rule removal − intact | +2.625 | -0.125 to +5.375 |
| Separate | Document removal − intact | +1.000 | -2.375 to +4.375 |
| Separate | Rule removal − document removal | +1.625 | -1.500 to +4.750 |

Intervals use 5,000 pathology-stratified patient bootstrap draws, keeping both
inference seeds together. They condition on these libraries, not new learning
trajectories, and are not multiplicity-adjusted. The original-cohort rule-removal
gain excludes zero; the separate-cohort interval **−0.125 to +5.375 points** does
not. An interval crossing zero is not evidence of equivalence.

## What the whole-document deletion was hiding

| Across both seeds | Original: intact / rule removal / document removal | Separate: intact / rule removal / document removal |
| --- | ---: | ---: |
| Correct appendicitis / 356 | 306 / 308 / 322 | 311 / 305 / 315 |
| Correct cholecystitis / 162 | 108 / 146 / 139 | 96 / 124 / 114 |
| Correct diverticulitis / 92 | 80 / 80 / 81 | 81 / 77 / 76 |
| Correct pancreatitis / 190 | 132 / 140 / 102 | 146 / 149 / 137 |
| Cholecystitis answers containing biliary wording / 162 | 42 / 4 / 5 | 28 / 2 / 7 |
| Unfinished attempts / 800 | 16 / 12 / 6 | 0 / 1 / 1 |
| Attempts successfully loading the cholecystitis skill / 800 | 323 / 324 / 0 | 299 / 297 / 0 |

On the original cohort, selective removal gains **38 cholecystitis** and
**eight pancreatitis** answers against intact. Whole-document removal gains
31 cholecystitis answers but loses 30 pancreatitis answers. Relative to deleting
everything, preserving the rest of the document yields **38 more correct
pancreatitis answers** and seven more cholecystitis answers, offset partly by
15 losses in the other two diseases.

On the separate cohort, selective removal gains 28 cholecystitis and three
pancreatitis answers against intact, while losing six appendicitis and four
diverticulitis answers. Its positive overall estimate is therefore smaller
and uncertain. These are diagnostic tradeoffs, not uniform improvement.

“Biliary wording” counts case-insensitive `biliary colic` or `symptomatic
cholelithiasis` mentions in the primary diagnosis. A mixed answer can still be
scored correct: one separate-cohort document-deletion mention is such an answer.
All other mentions in this experiment are scored incorrect. The wording metric
is descriptive and never replaces the fixed diagnostic scorer.

## Completion and cost do not explain the whole gain

The original-cohort gain is **48 additional correct answers**, while unfinished
attempts fall by only four (16→12). The cholecystitis document is read in almost
the same number of attempts (323→324). This is not simply more successful
completion or more frequent document retrieval.

| Cohort | Condition | Seed 0 | Seed 1 | Unfinished, seed 0 / 1 | Mean cumulative input tokens per attempt |
| --- | --- | ---: | ---: | ---: | ---: |
| Original / 16K | Intact | 78.000% | 78.500% | 7 / 9 | 34,264 |
| Original / 16K | Remove negative-ultrasound rule | 85.500% | 83.000% | 5 / 7 | 33,514 |
| Original / 16K | Remove whole document | 80.750% | 80.250% | 3 / 3 | 30,568 |
| Separate / 32K | Intact | 79.500% | 79.000% | 0 / 0 | 34,279 |
| Separate / 32K | Remove negative-ultrasound rule | 83.000% | 80.750% | 1 / 0 | 34,575 |
| Separate / 32K | Remove whole document | 80.750% | 79.750% | 0 / 1 | 33,789 |

All 34 original-cohort unfinished attempts end with `max-tokens`; both separate-
cohort failures exhaust the step budget. Input totals sum every call, not one
context window. Selective removal slightly reduces cumulative input on the
original cohort and slightly increases it on the separate cohort. Mean session
times across conditions range **8.58–8.82 seconds**, excluding server startup
and artifact work; per-run timings remain in the audited JSON.

## What this establishes—and what remains open

This provides intervention evidence against the selected negative-ultrasound
instruction bundle in this library on the original cohort, and explains why
removing the whole document was an imprecise test: other retained content has
measurable value relative to whole-document deletion. It does not identify which
retained sentence supplies that value. Other imaging requirements remain.

The edit was selected after observing the preceding test on these same cohorts.
It also shortens the document and can change subsequent tool use; there is no
length-matched control. This is neither untouched-patient confirmation nor an
automated repair policy. No generated clinical rule is medically validated by
this benchmark result. Historical learning curves and previous fresh controls
remain unchanged. All 4,800 new attempts and their logs are retained, including
failures; expanded copies, snapshot hashes and byte preservation outside the declared edits
were verified.
