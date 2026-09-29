# Supplementary paired comparisons: 50 and 150 training cases

Every predeclared contrast is retained, including unavailable historical records. Positive differences favor the first named condition. Self-update uses Qwen3-30B-A3B-Instruct-2507-FP8; the other updater is Qwen3.8-27B-FP8. Diagnosis always uses Qwen3-30B-A3B-Instruct-2507-FP8.

Intervals use 5,000 disease-stratified patient bootstrap resamples, seed 20260924, keeping both inference seeds together per patient. They condition on frozen libraries, not independent training trajectories; no multiplicity adjustment is applied. Historical deployments can differ.

[Machine-readable results](stronger-trajectory-only-supplementary-paired-results.json).

## Original 400 patients, 16K diagnosis

| Learning run | Training cases | Comparison: first minus second | Difference (pp) | Paired 95% interval (pp) |
| ---: | ---: | --- | ---: | --- |
| 1 | 50 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +74.250 | +70.500 to +77.750 |
| 1 | 50 | Qwen3.8 update / GT − Self-update / GT | Unavailable | No published historical evaluation |
| 1 | 50 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +1.375 | -1.625 to +4.250 |
| 1 | 50 | Self-update / correctness-only − Self-update / trajectory-only | +75.500 | +71.875 to +79.000 |
| 1 | 50 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +2.625 | +0.125 to +5.250 |
| 1 | 50 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | Unavailable | No published historical evaluation |
| 1 | 150 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +75.250 | +71.500 to +79.000 |
| 1 | 150 | Qwen3.8 update / GT − Self-update / GT | Unavailable | No published historical evaluation |
| 1 | 150 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +6.250 | +3.372 to +9.000 |
| 1 | 150 | Self-update / correctness-only − Self-update / trajectory-only | +79.000 | +75.625 to +82.375 |
| 1 | 150 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +10.000 | +6.750 to +13.250 |
| 1 | 150 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | Unavailable | No published historical evaluation |
| 2 | 50 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +15.375 | +11.250 to +19.500 |
| 2 | 50 | Qwen3.8 update / GT − Self-update / GT | -6.000 | -9.253 to -2.625 |
| 2 | 50 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +12.750 | +9.250 to +16.125 |
| 2 | 50 | Self-update / correctness-only − Self-update / trajectory-only | +7.250 | +3.375 to +11.250 |
| 2 | 50 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +4.625 | +1.500 to +7.750 |
| 2 | 50 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | -3.250 | -6.750 to +0.125 |
| 2 | 150 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +5.000 | +1.125 to +8.750 |
| 2 | 150 | Qwen3.8 update / GT − Self-update / GT | -7.500 | -10.875 to -4.125 |
| 2 | 150 | Qwen3.8 update / correctness-only − Self-update / correctness-only | -0.375 | -3.625 to +2.750 |
| 2 | 150 | Self-update / correctness-only − Self-update / trajectory-only | +9.000 | +5.500 to +12.625 |
| 2 | 150 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +3.625 | +0.875 to +6.500 |
| 2 | 150 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | -2.125 | -5.500 to +1.250 |

## Missing historical records

- This historical learning run has no published original-cohort evaluation at this checkpoint.

All failed or incomplete sessions remain incorrect. A confidence interval crossing zero does not establish equivalence. This cohort has been used previously; its results are not an independent confirmation set.
