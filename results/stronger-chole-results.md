# Stronger-updater cholecystitis skill: a diagnostic tradeoff

**All eight evaluations, their aggregate audit, both paired comparisons and the
prespecified diagnosis-wording review are complete.** Deleting the document
increases correct cholecystitis answers on both cohorts and reduces biliary-colic
answers. On the original holdouts, lost pancreatitis answers offset most of the
gain. Neither overall interval strictly excludes zero.

[Fixed protocol](stronger-chole-intervention.md) ·
[Exact source and deletion](stronger-chole-intervention.json) ·
[Per-seed outcomes and paired intervals](stronger-chole-results.json) ·
[Audited wording counts](stronger-chole-wording.json).
The protocol preserves the status at declaration; this page reports completion.

## Fresh intact controls versus one-document deletion

Qwen3.8-27B-FP8 created this trajectory-only **150-case v35** library;
Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses all holdouts. The deletion removes
`acute-cholecystitis-management`, leaving six byte-identical skills. Each cell
averages inference seeds 0 and 1 on the same 400 patients.

| Cohort / diagnosis context | Intact | Delete document | Change (pp) | Paired 95% interval (pp) | Unfinished, intact → deletion / 800 |
| --- | ---: | ---: | ---: | --- | --- |
| Original 400 / 16K | [79.000%](skills/interventions/stronger-chole/intact) | [79.750%](skills/interventions/stronger-chole/delete-chole) | +0.750 | -2.375 to +3.750 | 12 → 5 |
| Separate 400 / 32K | [77.375%](skills/interventions/stronger-chole/intact) | [80.500%](skills/interventions/stronger-chole/delete-chole) | +3.125 | +0.000 to +6.500 | 2 → 0 |

The original-cohort fresh intact mean is **79.000%**, versus the historical
**77.750%** for this same library. The intervention uses the fresh control;
the learning curve is unchanged. All 17 original-cohort failures end with
`max-tokens`; both separate-cohort failures are intact-library step-limit errors.
All count as incorrect. These are repeated attempts on 400 patients per cohort,
not 800 independent patients.

## The specific diagnostic preference responds to deletion

The removed [original document](skills/qwen38-editor-trajectory-only-learning1/v35/skills/acute-cholecystitis-management/SKILL.md)
contains this instruction:

> Negative imaging for inflammatory change is the decisive evidence against cholecystitis regardless of how compelling the clinical picture appears.

It also contains other diagnostic and management advice, including a redirect
toward pancreatitis when lipase is elevated. The intervention deletes all of
that document, not just the quoted sentence.

| Across both inference seeds | Original: intact → deletion | Separate: intact → deletion |
| --- | ---: | ---: |
| Correct appendicitis answers / 356 | 308 → 317 (+9) | 304 → 315 (+11) |
| Correct cholecystitis answers / 162 | 112 → 136 (+24) | 94 → 111 (+17) |
| Correct diverticulitis answers / 92 | 83 → 83 (+0) | 80 → 82 (+2) |
| Correct pancreatitis answers / 190 | 129 → 102 (-27) | 141 → 136 (-5) |
| Cholecystitis patients answered with biliary wording / 162 | 37 → 10 | 30 → 8 |
| All answers with biliary wording / 800 | 38 → 10 | 36 → 8 |

“Biliary wording” means the primary diagnosis contains `biliary colic` or
`symptomatic cholelithiasis`, case-insensitively. These are descriptive wording
counts, not error counts: a mixed diagnosis may also name cholecystitis and be
scored correct. Accuracy always uses the fixed scorer. The intact document is successfully loaded
in **315/800 original** and **296/800 separate-cohort** attempts; deletion
returns no contents from that document.

On the original cohort, deletion gains **24 cholecystitis** answers but loses
**27 pancreatitis** answers, leaving only six more correct answers overall.
On the separate cohort, it gains 17 cholecystitis and 11 appendicitis answers,
but loses five pancreatitis answers: 25 more correct overall. Thus the observed
benefit is not simply fewer unfinished sessions, and the deleted document is
not uniformly harmful across diseases. The class counts and wording response
support a diagnostic tradeoff; they do not isolate which sentence causes it.

## Per-seed execution and interpretation

| Cohort | Condition | Seed 0 | Seed 1 | Unfinished, seed 0 / 1 |
| --- | --- | ---: | ---: | ---: |
| Original / 16K | intact | 80.500% | 77.500% | 7 / 5 |
| Original / 16K | delete-chole | 79.000% | 80.500% | 2 / 3 |
| Separate / 32K | intact | 77.250% | 77.500% | 1 / 1 |
| Separate / 32K | delete-chole | 82.000% | 79.000% | 0 / 0 |

Mean cumulative input per diagnosis attempt falls **32,768→29,998 tokens** on
the original cohort and **34,502→31,197** on the separate cohort. These totals
sum all model calls; they are not single-context lengths. Mean session time
changes **13.56→13.42 seconds** and **12.16→11.95 seconds**, respectively,
excluding server startup and artifact work. Lower input use does not by itself
explain the opposing disease-level changes.

Intervals use 5,000 pathology-stratified bootstrap draws, preserving both
inference seeds for each patient. They condition on these frozen libraries and
are not multiplicity-adjusted. The separate-cohort lower endpoint is exactly
zero, so the positive point estimate is not presented as a clear overall benefit.

This is a post-hoc test of one selected library on previously used cohorts.
Removing the document changes instructions, catalog and context consumption
together. It neither identifies the isolated hard-gate effect nor explains the
whole historical 50→150 regression. It does not validate clinical guidance.
The two cohorts use different diagnosis contexts; their difference is not an
estimate of a context effect. All case logs and snapshots remain expanded.

## Follow-up: selective removal

The completed [three-condition follow-up](stronger-chole-gate-results.md) removes
only the negative-ultrasound instruction bundle, with fresh intact and whole-
document controls. It improves the original-cohort mean 78.250%→84.250% while
preserving pancreatitis answers; the separate-cohort gain remains uncertain.
Those are new runs. The initial results above are retained unchanged.
