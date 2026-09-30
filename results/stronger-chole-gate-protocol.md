# Selective removal of the negative-ultrasound rule

**Status at declaration: variants validated; clinical inference not started.**

The preceding [whole-document deletion](stronger-chole-results.md) increases
cholecystitis correct answers but loses pancreatitis answers, leaving uncertain
overall benefit. This follow-up asks whether removing the explicit
negative-ultrasound-to-biliary-colic instruction bundle can preserve other useful
content. It is selected after that result, not an independent preregistered test.

## Three frozen conditions

All start from stronger trajectory-only Learning run 1, **150-case v35**:

| Condition | Exact change | Skill count |
| --- | --- | ---: |
| Intact | Original library, unchanged | 7 |
| Delete negative rule | Four fixed byte spans removed from the cholecystitis document; all other bytes unchanged | 7 |
| Delete document | Entire cholecystitis document removed, as in the preceding test | 6 |

The selective edit removes the hard-gate heading and introductory sentence,
the negative-ultrasound bullet with its postpartum and treatment sub-bullets,
the `Why this matters` paragraph, the first two sentences of the diagnostic
criteria note, and the first bullet under Limits. These occupy four contiguous
spans. [Exact diff](stronger-chole-gate.diff) ·
[Removed text, source and variant hashes](stronger-chole-gate-intervention.json).

Positive ultrasound guidance, the non-inflammatory-wall-thickening exception
(including its pancreatitis redirect), CT fallback, diagnostic criteria,
management, escalation, and remaining limits are preserved byte-for-byte.
**Other imaging criteria remain:** this does not remove every imaging requirement
or isolate one sentence. No replacement medical advice is written.

## Fixed evaluation and analysis

Every condition receives fresh inference seeds **0 and 1**, on each of two
previously used cohorts: original 400 patients at **16K diagnosis context**,
and the separate 400 patients at **32K**. Thus **12 fresh runs**, without
substituting the preceding intact or document-deletion scores for controls.

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses, thinking off, 4,096 output tokens per
call, 20 steps, 900 seconds. Model revision, prompts, tools, scorer and ordered
patients are fixed. There is no training or holdout feedback. Each evaluation
starts a fresh server: one A100, TP=1, 32K server context, four concurrent cases,
KV cache `auto`, memory utilization 0.92. Task order is cohort, seed, condition;
GPU assignment rotates by seed/cohort block so conditions are not tied to one
GPU. [All tasks and frozen input hashes](stronger-chole-gate-plan.json).

Within each cohort, report all three paired differences: selective deletion
minus intact, whole-document deletion minus intact, and selective minus
whole-document deletion. The first is primary; the latter two explain what is
lost by deleting the rest of the document. Report overall accuracy, all disease
correct counts, unfinished outcomes/reasons, skill loads, tokens and latency.
Every failed attempt remains in the 400-case denominator as incorrect.

Use 5,000 pathology-stratified patient bootstrap draws, seed 20260924, retaining
both inference seeds together. Also report the previously defined primary-answer
substring counts for `biliary colic` or `symptomatic cholelithiasis`, including
true-label counts and whether the fixed scorer considers those answers correct.
These wording counts are not a separate diagnostic metric.

Both cohorts are reused; no claims of untouched confirmation. Intervals are
conditional on frozen libraries and not multiplicity-adjusted. Selective deletion
still shortens the document and can alter reading behavior; this is not a
length-matched semantic test. Do not equate a favorable result with clinically
validated guidance or attribute the whole historical regression to this edit.
All records stay expanded in scratch. The complete fixed queue plus audit/report
reserve must fit the allocation before starting; no outcome-dependent extension.
