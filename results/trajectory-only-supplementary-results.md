# Supplementary trajectory-only checkpoints at 50 and 150 cases

Supplementary original-400 checkpoints at 50/150, with historical self-update comparators.

The diagnosis model is **Qwen3-30B-A3B-Instruct-2507-FP8** in every condition. Self-update uses this same model; the stronger updater is Qwen3.8-27B-FP8.

[Audited aggregate data](trajectory-only-supplementary-results.json) · [Protocol](feedback-value-protocol.md)

Original 400 holdout patients; 16K diagnosis context. GT and correctness-only comparators are historical evaluations of the matching training seed and checkpoint. Trajectory-only withholds evaluator correctness and GT, including in reflection history.

| Condition | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |
| --- | ---: | ---: | ---: | ---: |
| Self-update + GT, learning run 1, 50 cases | 83.500% | 84.000% | **83.750%** | 0 / 0 |
| Self-update + correctness-only, learning run 1, 50 cases | 86.500% | 84.750% | **85.625%** | 5 / 4 |
| Self-update + trajectory-only, learning run 1, 50 cases | 10.500% | 9.750% | **10.125%** | 4 / 0 |
| Self-update + GT, learning run 1, 150 cases | 91.000% | 92.000% | **91.500%** | 0 / 0 |
| Self-update + correctness-only, learning run 1, 150 cases | 81.000% | 82.000% | **81.500%** | 2 / 1 |
| Self-update + trajectory-only, learning run 1, 150 cases | 2.500% | 2.500% | **2.500%** | 0 / 0 |
| Self-update + GT, learning run 2, 50 cases | 86.000% | 86.750% | **86.375%** | 0 / 0 |
| Self-update + correctness-only, learning run 2, 50 cases | 74.500% | 76.500% | **75.500%** | 3 / 5 |
| Self-update + trajectory-only, learning run 2, 50 cases | 68.250% | 68.250% | **68.250%** | 10 / 6 |
| Self-update + GT, learning run 2, 150 cases | 89.750% | 89.500% | **89.625%** | 0 / 0 |
| Self-update + correctness-only, learning run 2, 150 cases | 88.750% | 87.750% | **88.250%** | 0 / 0 |
| Self-update + trajectory-only, learning run 2, 150 cases | 79.000% | 79.500% | **79.250%** | 1 / 0 |

Each mean covers two inference seeds on the same 400 patients, not 800 independent patients. Unfinished sessions count as incorrect. A completed wrong answer also counts as incorrect; zero unfinished sessions does not imply zero diagnostic errors.

<details>
<summary>Why sessions receive an incorrect score</summary>

Counts sum both inference seeds (800 sessions per condition). These are disjoint score categories. A valid-format unmatched answer can name another disease, give a differential or negation, or withhold a diagnosis; this column does **not** classify all such answers as abstentions.

| Condition | Wrong target disease | Valid format, unmatched diagnosis | Invalid format | Unfinished |
| --- | ---: | ---: | ---: | ---: |
| Self-update + GT, learning run 1, 50 cases | 124 | 4 | 2 | 0 |
| Self-update + correctness-only, learning run 1, 50 cases | 46 | 60 | 0 | 9 |
| Self-update + trajectory-only, learning run 1, 50 cases | 5 | 677 | 33 | 4 |
| Self-update + GT, learning run 1, 150 cases | 64 | 4 | 0 | 0 |
| Self-update + correctness-only, learning run 1, 150 cases | 46 | 98 | 1 | 3 |
| Self-update + trajectory-only, learning run 1, 150 cases | 0 | 759 | 21 | 0 |
| Self-update + GT, learning run 2, 50 cases | 86 | 23 | 0 | 0 |
| Self-update + correctness-only, learning run 2, 50 cases | 46 | 140 | 2 | 8 |
| Self-update + trajectory-only, learning run 2, 50 cases | 93 | 145 | 0 | 16 |
| Self-update + GT, learning run 2, 150 cases | 74 | 8 | 1 | 0 |
| Self-update + correctness-only, learning run 2, 150 cases | 83 | 10 | 1 | 0 |
| Self-update + trajectory-only, learning run 2, 150 cases | 89 | 76 | 0 | 1 |

</details>

## Where the answers change

Correct answers by disease, shown as seed 0 / seed 1. Denominators are patients per seed.

| Condition | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis |
| --- | ---: | ---: | ---: | ---: |
| Self-update + GT, learning run 1, 50 cases | 171/178 · 169/178 | 80/81 · 79/81 | 35/46 · 37/46 | 48/95 · 51/95 |
| Self-update + correctness-only, learning run 1, 50 cases | 168/178 · 166/178 | 63/81 · 58/81 | 36/46 · 38/46 | 79/95 · 77/95 |
| Self-update + trajectory-only, learning run 1, 50 cases | 19/178 · 17/178 | 7/81 · 6/81 | 2/46 · 4/46 | 14/95 · 12/95 |
| Self-update + GT, learning run 1, 150 cases | 172/178 · 171/178 | 74/81 · 77/81 | 38/46 · 38/46 | 80/95 · 82/95 |
| Self-update + correctness-only, learning run 1, 150 cases | 170/178 · 171/178 | 53/81 · 53/81 | 35/46 · 37/46 | 66/95 · 67/95 |
| Self-update + trajectory-only, learning run 1, 150 cases | 4/178 · 3/178 | 3/81 · 2/81 | 0/46 · 0/46 | 3/95 · 5/95 |
| Self-update + GT, learning run 2, 50 cases | 157/178 · 157/178 | 78/81 · 76/81 | 38/46 · 39/46 | 71/95 · 75/95 |
| Self-update + correctness-only, learning run 2, 50 cases | 161/178 · 164/178 | 62/81 · 65/81 | 32/46 · 33/46 | 43/95 · 44/95 |
| Self-update + trajectory-only, learning run 2, 50 cases | 143/178 · 136/178 | 73/81 · 74/81 | 36/46 · 36/46 | 21/95 · 27/95 |
| Self-update + GT, learning run 2, 150 cases | 174/178 · 172/178 | 61/81 · 65/81 | 36/46 · 34/46 | 88/95 · 87/95 |
| Self-update + correctness-only, learning run 2, 150 cases | 173/178 · 169/178 | 65/81 · 57/81 | 33/46 · 34/46 | 84/95 · 91/95 |
| Self-update + trajectory-only, learning run 2, 150 cases | 151/178 · 153/178 | 74/81 · 76/81 | 40/46 · 40/46 | 51/95 · 49/95 |

<details>
<summary>All declared paired comparisons</summary>

Positive differences favor the first condition. Units are percentage points. Intervals resample patients within disease, keeping both seeds together.

| First condition | Reference condition | Difference | Paired 95% interval |
| --- | --- | ---: | ---: |
| Self-update + GT, learning run 1, 50 cases | Self-update + trajectory-only, learning run 1, 50 cases | +73.625 | +70.125 to +77.000 |
| Self-update + correctness-only, learning run 1, 50 cases | Self-update + trajectory-only, learning run 1, 50 cases | +75.500 | +71.875 to +79.000 |
| Self-update + GT, learning run 1, 150 cases | Self-update + trajectory-only, learning run 1, 150 cases | +89.000 | +86.250 to +91.625 |
| Self-update + correctness-only, learning run 1, 150 cases | Self-update + trajectory-only, learning run 1, 150 cases | +79.000 | +75.625 to +82.375 |
| Self-update + GT, learning run 2, 50 cases | Self-update + trajectory-only, learning run 2, 50 cases | +18.125 | +14.375 to +21.875 |
| Self-update + correctness-only, learning run 2, 50 cases | Self-update + trajectory-only, learning run 2, 50 cases | +7.250 | +3.375 to +11.250 |
| Self-update + GT, learning run 2, 150 cases | Self-update + trajectory-only, learning run 2, 150 cases | +10.375 | +6.625 to +14.125 |
| Self-update + correctness-only, learning run 2, 150 cases | Self-update + trajectory-only, learning run 2, 150 cases | +9.000 | +5.500 to +12.625 |

</details>

## Interpretation limits

- Training engine seeds and patient order match; historical comparators were not simultaneously rerun.
- 400 patients recur across seeds and checkpoints; unfinished sessions remain incorrect.
- Intervals condition on the learned libraries and do not measure training-trajectory variability.
- All declared pairwise intervals are reported without multiplicity adjustment.
- GT is a richer historical feedback payload, including formatting and runtime metadata; the GT contrast does not isolate the diagnosis name alone.
- All predeclared paired contrasts and patient-bootstrap intervals are in the linked aggregate data. They condition on these frozen libraries and do not establish stability across independent learning runs.
