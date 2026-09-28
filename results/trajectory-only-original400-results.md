# Does correctness feedback improve self-update?

Trajectory-only versus published historical self-update GT/correctness-only, at the original 16K diagnosis budget.

The diagnosis model is **Qwen3-30B-A3B-Instruct-2507-FP8** in every condition. Self-update uses this same model; the stronger updater is Qwen3.8-27B-FP8.

[Audited aggregate data](trajectory-only-original400-results.json) · [Protocol](feedback-value-protocol.md)

Original 400 holdout patients; 16K diagnosis context. GT and correctness-only comparators are historical evaluations of the matching training seed and checkpoint. Trajectory-only withholds evaluator correctness and GT, including in reflection history.

| Condition | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |
| --- | ---: | ---: | ---: | ---: |
| Self-update + GT, learning run 1, 100 cases | 85.750% | 86.000% | **85.875%** | 0 / 0 |
| Self-update + correctness-only, learning run 1, 100 cases | 86.250% | 86.500% | **86.375%** | 5 / 3 |
| Self-update + trajectory-only, learning run 1, 100 cases | 10.500% | 10.000% | **10.250%** | 12 / 4 |
| Self-update + GT, learning run 1, 250 cases | 92.000% | 91.250% | **91.625%** | 6 / 8 |
| Self-update + correctness-only, learning run 1, 250 cases | 79.500% | 78.750% | **79.125%** | 2 / 3 |
| Self-update + trajectory-only, learning run 1, 250 cases | 14.000% | 14.000% | **14.000%** | 3 / 3 |
| Self-update + GT, learning run 2, 100 cases | 90.000% | 89.000% | **89.500%** | 0 / 1 |
| Self-update + correctness-only, learning run 2, 100 cases | 78.750% | 77.250% | **78.000%** | 3 / 6 |
| Self-update + trajectory-only, learning run 2, 100 cases | 78.500% | 79.750% | **79.125%** | 10 / 10 |
| Self-update + GT, learning run 2, 250 cases | 86.500% | 87.500% | **87.000%** | 0 / 0 |
| Self-update + correctness-only, learning run 2, 250 cases | 82.500% | 85.750% | **84.125%** | 26 / 12 |
| Self-update + trajectory-only, learning run 2, 250 cases | 40.000% | 30.750% | **35.375%** | 1 / 1 |

Each mean covers two inference seeds on the same 400 patients, not 800 independent patients. Unfinished sessions count as incorrect. A completed wrong answer also counts as incorrect; zero unfinished sessions does not imply zero diagnostic errors.

<details>
<summary>Why sessions receive an incorrect score</summary>

Counts sum both inference seeds (800 sessions per condition). These are disjoint score categories. A valid-format unmatched answer can name another disease, give a differential or negation, or withhold a diagnosis; this column does **not** classify all such answers as abstentions.

| Condition | Wrong target disease | Valid format, unmatched diagnosis | Invalid format | Unfinished |
| --- | ---: | ---: | ---: | ---: |
| Self-update + GT, learning run 1, 100 cases | 101 | 12 | 0 | 0 |
| Self-update + correctness-only, learning run 1, 100 cases | 66 | 35 | 0 | 8 |
| Self-update + trajectory-only, learning run 1, 100 cases | 2 | 672 | 28 | 16 |
| Self-update + GT, learning run 1, 250 cases | 50 | 3 | 0 | 14 |
| Self-update + correctness-only, learning run 1, 250 cases | 83 | 76 | 3 | 5 |
| Self-update + trajectory-only, learning run 1, 250 cases | 7 | 537 | 138 | 6 |
| Self-update + GT, learning run 2, 100 cases | 67 | 15 | 1 | 1 |
| Self-update + correctness-only, learning run 2, 100 cases | 76 | 91 | 0 | 9 |
| Self-update + trajectory-only, learning run 2, 100 cases | 98 | 48 | 1 | 20 |
| Self-update + GT, learning run 2, 250 cases | 79 | 23 | 2 | 0 |
| Self-update + correctness-only, learning run 2, 250 cases | 72 | 16 | 1 | 38 |
| Self-update + trajectory-only, learning run 2, 250 cases | 57 | 45 | 413 | 2 |

</details>

## Where the answers change

Correct answers by disease, shown as seed 0 / seed 1. Denominators are patients per seed.

| Condition | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis |
| --- | ---: | ---: | ---: | ---: |
| Self-update + GT, learning run 1, 100 cases | 169/178 · 168/178 | 77/81 · 77/81 | 40/46 · 40/46 | 57/95 · 59/95 |
| Self-update + correctness-only, learning run 1, 100 cases | 170/178 · 167/178 | 57/81 · 56/81 | 33/46 · 36/46 | 85/95 · 87/95 |
| Self-update + trajectory-only, learning run 1, 100 cases | 28/178 · 21/178 | 5/81 · 8/81 | 2/46 · 6/46 | 7/95 · 5/95 |
| Self-update + GT, learning run 1, 250 cases | 167/178 · 167/178 | 73/81 · 75/81 | 43/46 · 42/46 | 85/95 · 81/95 |
| Self-update + correctness-only, learning run 1, 250 cases | 145/178 · 148/178 | 62/81 · 62/81 | 39/46 · 36/46 | 72/95 · 69/95 |
| Self-update + trajectory-only, learning run 1, 250 cases | 13/178 · 12/178 | 18/81 · 16/81 | 2/46 · 2/46 | 23/95 · 26/95 |
| Self-update + GT, learning run 2, 100 cases | 173/178 · 173/178 | 68/81 · 64/81 | 35/46 · 36/46 | 84/95 · 83/95 |
| Self-update + correctness-only, learning run 2, 100 cases | 176/178 · 174/178 | 77/81 · 75/81 | 22/46 · 21/46 | 40/95 · 39/95 |
| Self-update + trajectory-only, learning run 2, 100 cases | 161/178 · 160/178 | 76/81 · 78/81 | 38/46 · 36/46 | 39/95 · 45/95 |
| Self-update + GT, learning run 2, 250 cases | 172/178 · 173/178 | 73/81 · 76/81 | 35/46 · 33/46 | 66/95 · 68/95 |
| Self-update + correctness-only, learning run 2, 250 cases | 153/178 · 162/178 | 79/81 · 77/81 | 35/46 · 36/46 | 63/95 · 68/95 |
| Self-update + trajectory-only, learning run 2, 250 cases | 77/178 · 52/178 | 52/81 · 48/81 | 3/46 · 3/46 | 28/95 · 20/95 |

<details>
<summary>All declared paired comparisons</summary>

Positive differences favor the first condition. Units are percentage points. Intervals resample patients within disease, keeping both seeds together.

| First condition | Reference condition | Difference | Paired 95% interval |
| --- | --- | ---: | ---: |
| Self-update + GT, learning run 1, 100 cases | Self-update + trajectory-only, learning run 1, 100 cases | +75.625 | +72.250 to +78.875 |
| Self-update + correctness-only, learning run 1, 100 cases | Self-update + trajectory-only, learning run 1, 100 cases | +76.125 | +72.750 to +79.500 |
| Self-update + GT, learning run 1, 250 cases | Self-update + trajectory-only, learning run 1, 250 cases | +77.625 | +74.250 to +81.000 |
| Self-update + correctness-only, learning run 1, 250 cases | Self-update + trajectory-only, learning run 1, 250 cases | +65.125 | +61.000 to +69.375 |
| Self-update + GT, learning run 2, 100 cases | Self-update + trajectory-only, learning run 2, 100 cases | +10.375 | +7.250 to +13.625 |
| Self-update + correctness-only, learning run 2, 100 cases | Self-update + trajectory-only, learning run 2, 100 cases | -1.125 | -4.250 to +1.875 |
| Self-update + GT, learning run 2, 250 cases | Self-update + trajectory-only, learning run 2, 250 cases | +51.625 | +47.500 to +55.500 |
| Self-update + correctness-only, learning run 2, 250 cases | Self-update + trajectory-only, learning run 2, 250 cases | +48.750 | +44.625 to +53.000 |

</details>

## Interpretation limits

- Training engine seeds and patient order match; historical comparators were not simultaneously rerun.
- 400 patients recur across seeds and checkpoints; unfinished sessions remain incorrect.
- Intervals condition on the learned libraries and do not measure training-trajectory variability.
- All declared pairwise intervals are reported without multiplicity adjustment.
- GT is a richer historical feedback payload, including formatting and runtime metadata; the GT contrast does not isolate the diagnosis name alone.
- All predeclared paired contrasts and patient-bootstrap intervals are in the linked aggregate data. They condition on these frozen libraries and do not establish stability across independent learning runs.
