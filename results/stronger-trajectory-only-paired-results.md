# Paired comparisons: stronger-updater trajectory-only study

Every predeclared contrast is retained, including unavailable historical records. Positive differences favor the first named condition. Self-update uses Qwen3-30B-A3B-Instruct-2507-FP8; the other updater is Qwen3.8-27B-FP8. Diagnosis always uses Qwen3-30B-A3B-Instruct-2507-FP8.

Intervals use 5,000 disease-stratified patient bootstrap resamples, seed 20260924, keeping both inference seeds together per patient. They condition on frozen libraries, not independent training trajectories; no multiplicity adjustment is applied. Historical deployments can differ.

[Machine-readable results](stronger-trajectory-only-paired-results.json).

## Original 400 patients, 16K diagnosis

| Learning run | Training cases | Comparison: first minus second | Difference (pp) | Paired 95% interval (pp) |
| ---: | ---: | --- | ---: | --- |
| 1 | 100 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +68.250 | +64.375 to +72.000 |
| 1 | 100 | Qwen3.8 update / GT − Self-update / GT | +4.375 | +1.750 to +7.003 |
| 1 | 100 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +1.125 | -2.250 to +4.500 |
| 1 | 100 | Self-update / correctness-only − Self-update / trajectory-only | +76.125 | +72.750 to +79.500 |
| 1 | 100 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +9.000 | +5.625 to +12.375 |
| 1 | 100 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | +11.750 | +8.250 to +15.250 |
| 1 | 250 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +70.500 | +66.750 to +74.125 |
| 1 | 250 | Qwen3.8 update / GT − Self-update / GT | Unavailable | Historical paired record missing |
| 1 | 250 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +8.000 | +4.500 to +11.625 |
| 1 | 250 | Self-update / correctness-only − Self-update / trajectory-only | +65.125 | +61.000 to +69.375 |
| 1 | 250 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +2.625 | -0.250 to +5.375 |
| 1 | 250 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | Unavailable | Historical paired record missing |
| 2 | 100 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +6.000 | +2.250 to +9.625 |
| 2 | 100 | Qwen3.8 update / GT − Self-update / GT | -11.750 | -15.125 to -8.125 |
| 2 | 100 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +4.125 | +0.750 to +7.500 |
| 2 | 100 | Self-update / correctness-only − Self-update / trajectory-only | -1.125 | -4.250 to +1.875 |
| 2 | 100 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | -3.000 | -5.875 to -0.125 |
| 2 | 100 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | -7.375 | -10.750 to -3.875 |
| 2 | 250 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +50.000 | +45.500 to +54.375 |
| 2 | 250 | Qwen3.8 update / GT − Self-update / GT | +0.750 | -1.875 to +3.500 |
| 2 | 250 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +6.375 | +2.875 to +9.750 |
| 2 | 250 | Self-update / correctness-only − Self-update / trajectory-only | +48.750 | +44.625 to +53.000 |
| 2 | 250 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +5.125 | +2.500 to +7.750 |
| 2 | 250 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | +2.375 | -0.875 to +5.625 |

## Separate 400 patients, 32K diagnosis

| Learning run | Training cases | Comparison: first minus second | Difference (pp) | Paired 95% interval (pp) |
| ---: | ---: | --- | ---: | --- |
| 1 | 250 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +65.375 | +61.250 to +69.250 |
| 1 | 250 | Qwen3.8 update / GT − Self-update / GT | -1.125 | -3.875 to +1.625 |
| 1 | 250 | Qwen3.8 update / correctness-only − Self-update / correctness-only | +9.250 | +5.625 to +12.875 |
| 1 | 250 | Self-update / correctness-only − Self-update / trajectory-only | +60.375 | +56.000 to +64.500 |
| 1 | 250 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +4.250 | +1.500 to +7.000 |
| 1 | 250 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | +7.000 | +4.250 to +9.750 |
| 1 | 250 | Qwen3.8 update / trajectory-only − Empty skills | +3.250 | +0.250 to +6.375 |
| 2 | 250 | Qwen3.8 update / trajectory-only − Self-update / trajectory-only | +43.250 | +39.250 to +47.375 |
| 2 | 250 | Qwen3.8 update / GT − Self-update / GT | +2.875 | -0.125 to +5.875 |
| 2 | 250 | Qwen3.8 update / correctness-only − Self-update / correctness-only | -0.375 | -3.125 to +2.375 |
| 2 | 250 | Self-update / correctness-only − Self-update / trajectory-only | +46.125 | +42.125 to +50.125 |
| 2 | 250 | Qwen3.8 update / correctness-only − Qwen3.8 update / trajectory-only | +2.500 | -0.500 to +5.375 |
| 2 | 250 | Qwen3.8 update / GT − Qwen3.8 update / trajectory-only | +3.500 | +0.625 to +6.250 |
| 2 | 250 | Qwen3.8 update / trajectory-only − Empty skills | +6.750 | +3.622 to +10.000 |

## Missing historical records

- Original250 seed0 raw record is not available locally; published aggregate is not a paired patient record.

All failed or incomplete sessions remain incorrect. A confidence interval crossing zero does not establish equivalence. Both cohorts have been used previously; do not pool their outcomes.
