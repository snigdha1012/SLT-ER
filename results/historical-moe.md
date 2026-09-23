# Historical MoE + GT trajectory: 16K then 64K

[Back to the main results](../README.md#results)

This is the earlier, separate trajectory. It is not the 64K-from-case-one MoE + GT condition in the main results.

**One learning trajectory, 1,000 training cases, 192 nonempty library versions.**
Qwen3-30B-A3B-Instruct-2507-FP8 handled both diagnosis and skill updates using
score + gold diagnosis + full trajectory feedback. The first 100 cases produced
v1–v7; training then continued from v7 through case 1,000, ending with v192 and
12 active skills. These are two stages of the same trajectory, not independent
training runs.

Reflection context was **16K for cases 1–100 and 64K for cases 101–1,000**.
Diagnosis settings, the first 100 training cases, and all 400 holdouts stayed
unchanged. See [continuation commands](../configs/README.md#extend-training-without-changing-the-holdout).

The table combines every evaluated library from both stages. "Created at" is
when the library content last changed; "Checkpoint" is the training position
represented by that snapshot. v7 was already created at case 58 and remained
unchanged through case 100. All scores use the same 400 holdouts per seed.

| Checkpoint | Library | Created at | Seed 0 | Seed 1 | Mean accuracy | Change vs empty |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | Empty (v0) | 0 | 79.50% | 81.50% | 80.500% | — |
| 13 | v3 | 13 | 77.50% | 77.75% | 77.625% | −2.875 pp |
| 48 | v6 | 48 | 82.25% | 83.75% | 83.000% | +2.500 pp |
| 100 | v7 | 58 | 82.25% | 82.25% | 82.250% | +1.750 pp |
| 150 | v19 | 149 | 89.50% | 89.25% | **89.375%** | **+8.875 pp** |
| 250 | v55 | 250 | 86.75% | 87.00% | 86.875% | +6.375 pp |
| 350 | v96 | 347 | 83.25% | 84.50% | 83.875% | +3.375 pp |
| 450 | v123 | 450 | 85.25% | 85.00% | 85.125% | +4.625 pp |
| 500 | v137 | 500 | 84.00% | 87.00% | 85.500% | +5.000 pp |
| 550 | v149 | 546 | 80.25% | 78.25% | 79.250% | −1.250 pp |
| 650 | v164 | 648 | 85.00% | 86.50% | 85.750% | +5.250 pp |
| 750 | v172 | 737 | 85.00% | 82.50% | 83.750% | +3.250 pp |
| 850 | v179 | 802 | 87.00% | 85.25% | 86.125% | +5.625 pp |
| 1,000 | v192 | 999 | 85.75% | 86.25% | 86.000% | +5.500 pp |

The 150, 350, 450, 550, 650, 750, and 850 checkpoints were added after training,
using saved libraries without further skill updates. All 26 learned-library
holdout runs passed artifact audits; the two empty-library runs were reused.
Failed or incomplete diagnosis sessions count as incorrect. Passing an artifact
audit does not mean every agent session succeeded.

**What the results show:** the final library improves on the empty baseline by
5.5 percentage points, but improvement is not monotonic. v19 has the highest
measured mean; it was selected among multiple checkpoints on these same holdouts,
so its advantage needs confirmation on independent data. Two inference seeds
measure neither independent patients nor independent learning trajectories.
The context change at case 101 also prevents isolating the effect of more
training cases from the effect of more reflection context.

**Reflection failures remain a bottleneck:** 192 updates, 455 validated no-change
decisions, and 353 rejected reflections across 1,000 cases. The first 100 cases
had 65 rejections. Of the 288 rejections in the next 900 cases, 282 exceeded the
64K context window, three exhausted the step budget, and three did not submit a
validated proposal. Rejections are not intentional decisions to retain skills.

The [comparison script](../scripts/evaluation/compare_skills.py) generates local
reports with per-seed scores, timing, GPU counts, replicas, tensor parallelism,
concurrency, and paths to audited runs. Clinical traces and generated skills
stay local.
