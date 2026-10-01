# Restoring useful guidance within 12 skills

**A specified replacement restores part of the lost performance without adding
a skill slot.** Restoring the discarded appendix guide while removing the final
perforation/abscess guide improves **81.125%→85.625%** on the original patients
and **75.375%→80.375%** on the separate patients. Both paired gain intervals
exclude zero. The benefit is concentrated in appendicitis, with losses on other
diseases; this is not uniform improvement or a general retention policy.

All **12 evaluations passed audits**: 4,800 attempts, including **44 unfinished
answers counted as incorrect**. Both cohorts were evaluated previously.

[Fixed protocol](appendix-capacity-protocol.md) · [Task plan](appendix-capacity-plan.json) ·
[Exact snapshot hashes](appendix-capacity-intervention.json) ·
[Audited results and all paired transitions](appendix-capacity-results.json).

## What changed

Correctness-only self-update Learning run 1 retains v85 after 250 training cases.
The restored document comes from v48, retained after 150 training cases.
Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses every patient. Three frozen libraries
receive fresh evaluations with inference seeds 0 and 1 on each cohort:

| Library | Change from v85 | Skill-file bytes |
| --- | --- | ---: |
| [Original, 12 skills](skills/interventions/appendix-capacity/intact) | None; fresh control | 16,292 |
| [Add appendix, 13 skills](skills/interventions/appendix-capacity/restore-13) | Add the exact v48 `interpret-negative-appendix-ct` | 18,008 |
| [Replace one guide, 12 skills](skills/interventions/appendix-capacity/swap-12) | Add that appendix guide and remove v85's `differentiate-perforation-abscess` | 16,176 |

Every other skill byte remains unchanged. The removed filename is the one that
originally displaced the appendix guide at **case 154**. It was revised at cases
193 and 212 before reaching v85, so this is not a full reversal of the case-154
update. [Creation, later versions and exact text](appendix-capacity-history.json).
The replacement is slightly smaller than the original library, as well as retaining
12 skills; instruction content, catalog content and text length all change.

## Fresh-control results

Every score uses 400 patients; each mean combines two seeds on those same patients.
Both cohorts use **16K diagnosis context**, 4,096 output tokens per call, 20 steps,
900 seconds and thinking off. No feedback or learning occurs during evaluation.

| Patients | Library | Seed 0 | Seed 1 | Mean accuracy | Unfinished / 800 |
| --- | --- | ---: | ---: | ---: | ---: |
| Original 400 | Original, 12 skills | 83.250% | 79.000% | [81.125%](skills/interventions/appendix-capacity/intact) | 7 |
| Original 400 | Add appendix, 13 skills | 86.250% | 85.500% | [85.875%](skills/interventions/appendix-capacity/restore-13) | 11 |
| Original 400 | Replace one guide, 12 skills | 84.500% | 86.750% | [85.625%](skills/interventions/appendix-capacity/swap-12) | 8 |
| Separate 400 | Original, 12 skills | 76.000% | 74.750% | [75.375%](skills/interventions/appendix-capacity/intact) | 9 |
| Separate 400 | Add appendix, 13 skills | 79.500% | 80.250% | [79.875%](skills/interventions/appendix-capacity/restore-13) | 6 |
| Separate 400 | Replace one guide, 12 skills | 80.000% | 80.750% | [80.375%](skills/interventions/appendix-capacity/swap-12) | 3 |

![Restoration with 13 skills and replacement within 12 skills, compared with fresh intact controls on both cohorts.](../figures/appendix-capacity.png)

*Left: mean accuracy. Right: paired changes and 95% intervals. A positive change
favors the first condition named. [SVG](../figures/appendix-capacity.svg) ·
[Plot and table code](../scripts/evaluation/report_appendix_capacity.py).*

| Patients | Difference: first minus second | Change (pp) | Paired 95% interval (pp) |
| --- | --- | ---: | --- |
| Original 400 | Add appendix − original | +4.750 | +2.000 to +7.375 |
| Original 400 | Replace one guide − original | +4.500 | +1.750 to +7.250 |
| Original 400 | Replace one guide − add appendix | -0.250 | -2.375 to +1.875 |
| Separate 400 | Add appendix − original | +4.500 | +2.125 to +7.125 |
| Separate 400 | Replace one guide − original | +5.000 | +2.500 to +7.625 |
| Separate 400 | Replace one guide − add appendix | +0.500 | -1.500 to +2.500 |

The **primary comparison** is replacement within 12 skills versus original on
the original cohort: **+4.500 points [1.750, 7.250]**. Its separate-cohort result
is **+5.000 [2.500, 7.625]**. Adding a 13th skill also helps on both cohorts.
Neither replacement-versus-addition interval excludes zero: this does **not**
establish equivalence or superiority of either restoration method.

Intervals use 5,000 pathology-stratified patient bootstrap draws, keeping both
seeds together (bootstrap seed 20260924). They condition on these libraries and
are exploratory, without adjustment for multiple comparisons. These fresh
controls do not replace the historical 79.125% learning-curve point or the
[earlier restoration](clinical-rule-interventions.md) and [transfer](appendix-transfer.md) results.

## The gain comes with a tradeoff between diseases

Counts below combine both seeds. Each cohort contains the same disease mix.

| Patients / library | Appendicitis / 356 | Cholecystitis / 162 | Diverticulitis / 92 | Pancreatitis / 190 |
| --- | ---: | ---: | ---: | ---: |
| Original 400 / Original, 12 skills | 295 | 132 | 81 | 141 |
| Original 400 / Add appendix, 13 skills | 341 | 122 | 77 | 147 |
| Original 400 / Replace one guide, 12 skills | 341 | 123 | 75 | 146 |
| Separate 400 / Original, 12 skills | 285 | 102 | 70 | 146 |
| Separate 400 / Add appendix, 13 skills | 329 | 96 | 69 | 145 |
| Separate 400 / Replace one guide, 12 skills | 333 | 93 | 70 | 147 |

Against the original library, the 12-skill replacement gains **46 appendicitis
answers** on the original cohort but loses ten net across the other diseases:
**36 additional correct answers overall**. Unfinished attempts increase 7→8,
and correcting all seven originally unfinished attempts could not explain this gain.

On the separate cohort, it gains **48 appendicitis answers** and loses eight
net elsewhere: **40 additional correct answers**. Unfinished attempts fall 9→3;
even correcting all nine originally unfinished attempts could not explain a gain of 40.
In both cohorts, cholecystitis loses nine correct answers. Retaining useful
appendix guidance improves the overall score without improving every disease.

## Skill use and cost

| Patients / library | Attempts reading appendix guide / 800 | Mean skill-file reads | Mean cumulative input tokens | Mean cumulative output tokens | Mean case seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original 400 / Original, 12 skills | 0 | 3.03 | 42,913 | 349 | 14.93 |
| Original 400 / Add appendix, 13 skills | 353 | 3.31 | 45,717 | 353 | 15.19 |
| Original 400 / Replace one guide, 12 skills | 338 | 3.08 | 42,929 | 349 | 15.00 |
| Separate 400 / Original, 12 skills | 0 | 2.90 | 44,628 | 357 | 19.84 |
| Separate 400 / Add appendix, 13 skills | 326 | 3.09 | 42,952 | 346 | 19.72 |
| Separate 400 / Replace one guide, 12 skills | 309 | 3.01 | 42,377 | 348 | 19.45 |

A read means the file contents were successfully returned, not just its description
being visible. Token totals sum all calls within an attempt; they are not a single
context length. Cost averages include unfinished attempts. Of the 44 unfinished
attempts, 42 exhaust the step budget and two end with `max-tokens`.

Three A100 40GB GPUs ran independent single-GPU servers with four concurrent cases
per endpoint. Each evaluation used a fresh server; condition assignment rotated
across GPUs. Server context was 32K while the effective agent budget stayed 16K.
The [fixed plan](appendix-capacity-plan.json) records inputs and deployment; the
[results JSON](appendix-capacity-results.json) retains per-run timing, source/audit
hashes, failure reasons, skill reads and confusion counts.

The experiment supports this specific replacement at the final library. It does
not establish what would have happened during training with a different capacity,
explain the whole historical decline, validate medical instructions, or identify
an automatic retention policy. Both patient cohorts were reused and the question
was selected after earlier restoration results. There is no length-matched control.
Expanded per-case records remain on scratch, accessible through local
`runs/correct_only_01_appendix_*` entries; all 4,800 event files were checked present.
