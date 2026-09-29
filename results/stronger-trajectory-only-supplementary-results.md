# Stronger-updater trajectory-only: supplementary checkpoints

Both inference seeds on the original 400 patients; 16K diagnosis context. All failed sessions count as incorrect. These supplementary checkpoints retain the existing training trajectories.

| Learning run | Training cases | Library | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seed 0 / 1 |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 50 | [v16](skills/qwen38-editor-trajectory-only-learning1/v16) | 83.250% | 85.500% | 84.375% | 1 / 2 |
| 1 | 150 | [v35](skills/qwen38-editor-trajectory-only-learning1/v35) | 77.500% | 78.000% | 77.750% | 4 / 10 |
| 2 | 50 | [v15](skills/qwen38-editor-trajectory-only-learning2/v15) | 83.500% | 83.750% | 83.625% | 0 / 1 |
| 2 | 150 | [v18](skills/qwen38-editor-trajectory-only-learning2/v18) | 84.500% | 84.000% | 84.250% | 0 / 2 |

Learning run 2 retains exactly the same v18 library at 100 and 150 cases, created after case 67. The fresh evaluation difference is inference variation, not a skill update.

[Audited aggregate data](stronger-trajectory-only-supplementary-results.json). Both cohorts and these learning trajectories have been examined before; these results do not independently confirm a selected best checkpoint.

[All 24 declared supplementary paired comparisons](stronger-trajectory-only-supplementary-paired-results.md) are available: 20 computed and four unavailable because the historical GT Learning run 1 lacks evaluations at these checkpoints.
