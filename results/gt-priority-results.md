# GT learning: what does the cholecystitis priority rule change?

**All 12 evaluations completed and passed audits; all 4,800 diagnosis attempts
finished.** Removing two explicit cholecystitis-over-pancreatitis passages
improves the original-cohort mean **88.000%→90.125%**. The gain is concentrated
in pancreatitis, with some lost cholecystitis answers. The separate-cohort gain
is smaller and uncertain. This supports an effect of the selected instructions,
not an explanation of the full historical 150→250 decline.

[Fixed protocol](gt-priority-protocol.md) · [Task plan](gt-priority-plan.json) ·
[Exact edit](gt-priority.diff) · [Snapshot hashes](gt-priority-intervention.json) ·
[Audited results, confusion counts and paired transitions](gt-priority-results.json).

## What was tested

GT self-update Learning run 2 retains **v47 after 250 training cases**.
Qwen3-30B-A3B-Instruct-2507-FP8 both learned that library and diagnoses here.
Three conditions receive fresh evaluations with inference seeds 0 and 1:

- **Intact:** keep the original 12 skills.
- **Remove explicit priority:** delete 241 of 1,646 bytes from
  `diagnose-cholecystitis-with-impacted-stone`: the description's explicit
  pancreatitis-override clause and the body's final override sentence.
  Every other byte remains unchanged; there are still 12 skills.
- **Remove whole document:** delete that skill, retaining the other 11.

The selective edit retains the document's other cholecystitis claims and its
safeguards for non-obstructing stones. The [v38 description](skill-history/gt-learning2-v38-impacted-stone.md)
already favored cholecystitis before case 211; [v39](skill-history/gt-learning2-v39-impacted-stone.md)
reinforces it and remains unchanged through v47. This is not an isolated test
of the case-211 edit. [Version and training-case provenance](gt-priority-history.json).

## Accuracy with fresh controls

| Patients / diagnosis context | Intact | Remove explicit priority | Remove whole document |
| --- | ---: | ---: | ---: |
| Original 400 / 16K | [88.000%](skills/interventions/gt-priority/intact) | [90.125%](skills/interventions/gt-priority/delete-priority) | [89.250%](skills/interventions/gt-priority/delete-document) |
| Separate 400 / 32K | [85.125%](skills/interventions/gt-priority/intact) | [86.125%](skills/interventions/gt-priority/delete-priority) | [85.375%](skills/interventions/gt-priority/delete-document) |

Each cell averages two seeds on the same 400 patients. Historical curve scores
remain unchanged; the original 250-case mean was 87.000%, not the fresh 88.000%
control used here. The two cohorts use different context budgets and were both
used previously; their absolute scores are not a controlled context comparison.

| Cohort | Difference: first minus second | Change (pp) | Paired 95% interval (pp) |
| --- | --- | ---: | --- |
| Original | Priority removal − intact | +2.125 | +0.250 to +4.125 |
| Original | Document removal − intact | +1.250 | −1.375 to +3.875 |
| Original | Priority removal − document removal | +0.875 | −1.250 to +3.000 |
| Separate | Priority removal − intact | +1.000 | −1.000 to +3.000 |
| Separate | Document removal − intact | +0.250 | −2.250 to +2.750 |
| Separate | Priority removal − document removal | +0.750 | −1.500 to +3.000 |

The original-cohort priority-removal contrast was primary. Intervals use 5,000
pathology-stratified patient bootstrap draws, keeping both seeds together;
they condition on these libraries and are not multiplicity-adjusted. Only that
primary interval excludes zero. Neither superiority to whole-document deletion
nor transfer of the overall gain is established.

## More pancreatitis answers, fewer cholecystitis answers

![Accuracy and disease-specific correct counts for the three GT priority-rule conditions.](../figures/gt-priority.png)

*Each row uses a different patient set and diagnosis context. Correct counts
sum both inference seeds; paired intervals are reported above.
[SVG](../figures/gt-priority.svg) · [Plot code](../scripts/evaluation/plot_gt_priority.py).*

| Correct answers across both seeds | Original: intact / priority removal / document removal | Separate: intact / priority removal / document removal |
| --- | ---: | ---: |
| Appendicitis / 356 | 346 / 346 / 352 | 341 / 342 / 342 |
| Cholecystitis / 162 | 151 / 146 / 126 | 127 / 119 / 98 |
| Diverticulitis / 92 | 65 / 65 / 62 | 60 / 59 / 61 |
| Pancreatitis / 190 | 142 / 164 / 174 | 153 / 169 / 182 |
| Unfinished attempts / 800 | 0 / 0 / 0 | 0 / 0 / 0 |

On the original patients, selective removal gains **22 pancreatitis** answers
and loses **five cholecystitis** answers, for 17 additional correct answers.
Whole-document removal pushes further in the same direction: 32 more
pancreatitis answers but 25 fewer cholecystitis answers, plus three net gains
in the other diseases. On the separate patients, selective removal gains
16 pancreatitis answers and loses eight cholecystitis answers, with zero net
change in the other diseases. This is a shift in diagnostic preference, not
uniform improvement across diseases or recovery of unfinished sessions.

## Per-seed scores and usage

| Patients | Condition | Seed 0 | Seed 1 | Attempts reading the target document / 800 | Mean cumulative input tokens per attempt |
| --- | --- | ---: | ---: | ---: | ---: |
| Original | Intact | 87.500% | 88.500% | 208 | 25,569 |
| Original | Priority removal | 90.000% | 90.250% | 174 | 24,558 |
| Original | Document removal | 90.750% | 87.750% | 0 | 24,202 |
| Separate | Intact | 86.250% | 84.000% | 202 | 27,100 |
| Separate | Priority removal | 85.250% | 87.000% | 156 | 25,959 |
| Separate | Document removal | 85.500% | 85.250% | 0 | 24,849 |

Input totals sum all calls, not a single context window. The edit changes the
skill description as well as its body, and the document is read less often.
Thus the effect may involve both which guidance is retrieved and how it is
applied. There is no length-matched control. The original wrong patient trace
motivated the test but does not stand in for its aggregate result.

This is a post-hoc edit selected from a historical learning curve. Other skills
changed during that curve; this experiment holds them fixed at v47. It does not
show that GT generally causes harmful updates, validate the generated medical
claims, or establish a general repair policy. Expanded per-case logs and exact
skill snapshots are retained in scratch and linked from local `runs/gt_02_priority_*`.
