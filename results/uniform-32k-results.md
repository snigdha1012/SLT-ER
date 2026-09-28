# Final skill libraries with a uniform 32K diagnosis budget

Uniform 32K diagnosis on the previously used separate 400-patient cohort; frozen final libraries.

The diagnosis model is **Qwen3-30B-A3B-Instruct-2507-FP8** in every condition. Self-update uses this same model; the stronger updater is Qwen3.8-27B-FP8.

[Audited aggregate data](uniform-32k-results.json) · [Protocol](feedback-value-protocol.md)

All nonempty libraries are frozen after 250 training cases. This is the separate 400-patient cohort, already used in earlier evaluations. It is not a never-used test set. These 32K results do not replace the original 16K learning curves.

| Condition | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |
| --- | ---: | ---: | ---: | ---: |
| Empty skills | 77.500% | 77.500% | **77.500%** | 0 / 0 |
| Self-update + GT, learning run 1 | 89.250% | 88.500% | **88.875%** | 0 / 3 |
| Self-update + GT, learning run 2 | 85.250% | 84.500% | **84.875%** | 1 / 0 |
| Self-update + correctness-only, learning run 1 | 73.750% | 77.750% | **75.750%** | 3 / 3 |
| Self-update + correctness-only, learning run 2 | 87.000% | 87.250% | **87.125%** | 1 / 0 |
| Qwen3.8-27B-FP8 update + GT, learning run 1 | 86.750% | 88.750% | **87.750%** | 1 / 0 |
| Qwen3.8-27B-FP8 update + GT, learning run 2 | 86.250% | 89.250% | **87.750%** | 1 / 1 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 1 | 85.500% | 84.500% | **85.000%** | 0 / 0 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 2 | 87.500% | 86.000% | **86.750%** | 0 / 0 |
| Self-update + trajectory-only, learning run 1 | 15.750% | 15.000% | **15.375%** | 4 / 2 |
| Self-update + trajectory-only, learning run 2 | 44.000% | 38.000% | **41.000%** | 0 / 1 |

Each mean covers two inference seeds on the same 400 patients, not 800 independent patients. Unfinished sessions count as incorrect. A completed wrong answer also counts as incorrect; zero unfinished sessions does not imply zero diagnostic errors.

<details>
<summary>Why sessions receive an incorrect score</summary>

Counts sum both inference seeds (800 sessions per condition). These are disjoint score categories. A valid-format unmatched answer can name another disease, give a differential or negation, or withhold a diagnosis; this column does **not** classify all such answers as abstentions.

| Condition | Wrong target disease | Valid format, unmatched diagnosis | Invalid format | Unfinished |
| --- | ---: | ---: | ---: | ---: |
| Empty skills | 54 | 125 | 1 | 0 |
| Self-update + GT, learning run 1 | 77 | 9 | 0 | 3 |
| Self-update + GT, learning run 2 | 90 | 27 | 3 | 1 |
| Self-update + correctness-only, learning run 1 | 109 | 79 | 0 | 6 |
| Self-update + correctness-only, learning run 2 | 74 | 28 | 0 | 1 |
| Qwen3.8-27B-FP8 update + GT, learning run 1 | 63 | 31 | 3 | 1 |
| Qwen3.8-27B-FP8 update + GT, learning run 2 | 50 | 45 | 1 | 2 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 1 | 74 | 45 | 1 | 0 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 2 | 58 | 45 | 3 | 0 |
| Self-update + trajectory-only, learning run 1 | 16 | 554 | 101 | 6 |
| Self-update + trajectory-only, learning run 2 | 54 | 56 | 361 | 1 |

</details>

## Where the answers change

Correct answers by disease, shown as seed 0 / seed 1. Denominators are patients per seed.

| Condition | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis |
| --- | ---: | ---: | ---: | ---: |
| Empty skills | 164/178 · 165/178 | 56/81 · 57/81 | 29/46 · 30/46 | 61/95 · 58/95 |
| Self-update + GT, learning run 1 | 165/178 · 169/178 | 64/81 · 60/81 | 42/46 · 42/46 | 86/95 · 83/95 |
| Self-update + GT, learning run 2 | 170/178 · 170/178 | 63/81 · 65/81 | 30/46 · 27/46 | 78/95 · 76/95 |
| Self-update + correctness-only, learning run 1 | 146/178 · 143/178 | 43/81 · 55/81 | 34/46 · 34/46 | 72/95 · 79/95 |
| Self-update + correctness-only, learning run 2 | 170/178 · 167/178 | 75/81 · 72/81 | 32/46 · 35/46 | 71/95 · 75/95 |
| Qwen3.8-27B-FP8 update + GT, learning run 1 | 166/178 · 172/178 | 73/81 · 73/81 | 38/46 · 39/46 | 70/95 · 71/95 |
| Qwen3.8-27B-FP8 update + GT, learning run 2 | 170/178 · 172/178 | 62/81 · 65/81 | 39/46 · 40/46 | 74/95 · 80/95 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 1 | 164/178 · 163/178 | 69/81 · 68/81 | 40/46 · 42/46 | 69/95 · 65/95 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 2 | 170/178 · 165/178 | 65/81 · 67/81 | 35/46 · 36/46 | 80/95 · 76/95 |
| Self-update + trajectory-only, learning run 1 | 19/178 · 16/178 | 13/81 · 4/81 | 0/46 · 5/46 | 31/95 · 35/95 |
| Self-update + trajectory-only, learning run 2 | 96/178 · 78/178 | 45/81 · 41/81 | 4/46 · 7/46 | 31/95 · 26/95 |

<details>
<summary>All declared paired comparisons</summary>

Positive differences favor the first condition. Units are percentage points. Intervals resample patients within disease, keeping both seeds together.

| First condition | Reference condition | Difference | Paired 95% interval |
| --- | --- | ---: | ---: |
| Self-update + GT, learning run 1 | Empty skills | +11.375 | +8.000 to +14.750 |
| Self-update + GT, learning run 2 | Empty skills | +7.375 | +3.750 to +11.000 |
| Self-update + correctness-only, learning run 1 | Empty skills | -1.750 | -5.375 to +1.750 |
| Self-update + correctness-only, learning run 2 | Empty skills | +9.625 | +6.375 to +12.878 |
| Qwen3.8-27B-FP8 update + GT, learning run 1 | Empty skills | +10.250 | +7.250 to +13.250 |
| Qwen3.8-27B-FP8 update + GT, learning run 2 | Empty skills | +10.250 | +7.375 to +13.250 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 1 | Empty skills | +7.500 | +4.500 to +10.500 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 2 | Empty skills | +9.250 | +6.125 to +12.500 |
| Self-update + trajectory-only, learning run 1 | Empty skills | -62.125 | -66.125 to -58.125 |
| Self-update + trajectory-only, learning run 2 | Empty skills | -36.500 | -40.625 to -32.375 |
| Self-update + GT, learning run 1 | Self-update + correctness-only, learning run 1 | +13.125 | +9.875 to +16.500 |
| Qwen3.8-27B-FP8 update + GT, learning run 1 | Qwen3.8-27B-FP8 update + correctness-only, learning run 1 | +2.750 | +0.247 to +5.250 |
| Qwen3.8-27B-FP8 update + GT, learning run 1 | Self-update + GT, learning run 1 | -1.125 | -3.875 to +1.625 |
| Self-update + GT, learning run 1 | Self-update + trajectory-only, learning run 1 | +73.500 | +69.875 to +77.000 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 1 | Self-update + correctness-only, learning run 1 | +9.250 | +5.625 to +12.875 |
| Self-update + correctness-only, learning run 1 | Self-update + trajectory-only, learning run 1 | +60.375 | +56.000 to +64.500 |
| Self-update + GT, learning run 2 | Self-update + correctness-only, learning run 2 | -2.250 | -4.750 to +0.375 |
| Qwen3.8-27B-FP8 update + GT, learning run 2 | Qwen3.8-27B-FP8 update + correctness-only, learning run 2 | +1.000 | -1.500 to +3.500 |
| Qwen3.8-27B-FP8 update + GT, learning run 2 | Self-update + GT, learning run 2 | +2.875 | -0.125 to +5.875 |
| Self-update + GT, learning run 2 | Self-update + trajectory-only, learning run 2 | +43.875 | +39.875 to +47.875 |
| Qwen3.8-27B-FP8 update + correctness-only, learning run 2 | Self-update + correctness-only, learning run 2 | -0.375 | -3.125 to +2.375 |
| Self-update + correctness-only, learning run 2 | Self-update + trajectory-only, learning run 2 | +46.125 | +42.125 to +50.125 |

</details>

## Interpretation limits

- Two inference seeds share 400 patients; failures count as incorrect.
- Patient-bootstrap intervals condition on these libraries, not independent learning trajectories.
- All declared pairwise intervals are reported without multiplicity adjustment.
- Historical 16K results are not fresh controls for a causal context-effect claim.
- GT is a richer historical feedback payload, including formatting and runtime metadata; the GT contrast does not isolate the diagnosis name alone.
- All predeclared paired contrasts and patient-bootstrap intervals are in the linked aggregate data. They condition on these frozen libraries and do not establish stability across independent learning runs.
