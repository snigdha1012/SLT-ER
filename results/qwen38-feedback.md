# Qwen3.8-27B-FP8 skill updates: feedback comparison

[Main results](../README.md#stronger-model-for-skill-updates) · [Recorded counts and audit hashes](qwen38-feedback.json)

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses every patient; Qwen3.8-27B-FP8
updates its skills. The correctness-only trajectory starts empty, uses training
seed 1 and the same ordered first 250 patients. Diagnosis has 16K context;
reflection has 64K from case one, 4,096 output tokens per call, 20 steps and
900 seconds. The library allows 12 skills / 32,000 bytes. These budgets were
kept fixed throughout training.

## Correctness-only: first learning run

| Training cases | Frozen library | Seed 0 | Seed 1 | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 50 | [v18](skills/qwen38-editor-correctness-only/v18) | 350/400 (87.50%) | 346/400 (86.50%) | **87.000%** |
| 100 | [v19](skills/qwen38-editor-correctness-only/v19) | 351/400 (87.75%) | 349/400 (87.25%) | **87.500%** |
| 150 | [v20](skills/qwen38-editor-correctness-only/v20) | 352/400 (88.00%) | 350/400 (87.50%) | **87.750%** |
| 250 | [v26](skills/qwen38-editor-correctness-only/v26) | 347/400 (86.75%) | 350/400 (87.50%) | **87.125%** |

**Accuracy stays between 87.000% and 87.750% across these four checkpoints.**
The 250-case result is 6.375 percentage points above the 80.750% empty-library
reference. This one trajectory does not show the large later regressions seen
in the two correctness-only self-update runs; it does not establish that the
stronger updater is consistently more stable. A second learning run is needed
to test reproducibility.

Training produced **26 accepted updates, 153 validated no-change decisions and
71 rejected reflections**. Cumulative case processing took **8.84 hours**,
including diagnosis and reflection but excluding server startup and evaluation.
The four libraries contain only 1, 1, 2 and 2 skills respectively; the model
mostly revises a large abdominal-workup guide, then adds a submission guide.
Skill count alone therefore does not measure how much instruction is retained.

## GT at 250 cases: second inference seed completed

The unchanged [GT v58 library](skills/qwen38-editor/v58), created at case 243,
now has both evaluations: **354/400 (88.50%)** for seed 0 and **340/400 (85.00%)**
for seed 1, giving **86.750%**. The correctness-only 250-case mean is **87.125%**,
a difference of **0.375 points** in this pair of learning trajectories.
The stronger updater's earlier GT result was 90.250% at 100 cases; more training
did not preserve that measured accuracy.

These are exploratory comparisons. GT training was transferred after case 114;
its seed-0 evaluation used three A6000 replicas. The new seed-1 evaluation used
one A100 replica with four concurrent cases. Correctness-only evaluations also
used one A100 replica per seed with four concurrent cases. The diagnosis agent
still enforced 16K even though evaluation servers were provisioned for 32K.
Hardware, batching and the transferred training RNG stream differ; see
[GT provenance](stronger-editor.md) and the [fixed follow-up protocol](three-a100-followup-protocol.md).

## Verification and continuation

All eight correctness-only evaluations and the added GT seed passed artifact
audits: 400 unique sessions per run, zero train/holdout patient overlap,
unchanged frozen skills and no unexpected exposed tool catalogs. This update
also rechecked all **18,000 audited case-file hashes** against the expanded logs.
Failed or incomplete sessions remain in each 400-case denominator; the
[aggregate record](qwen38-feedback.json) includes class counts and statuses.

The 250-case correctness-only training audit covers 500 distinct solve/reflection
sessions. A full archive restoration matched 11,581 audited artifact hashes.
The gold-withholding audit checked 250 initial reflection messages, 1,588
`read_case` results and one history result. Correctness-only still reveals whether
the submitted diagnosis is correct; it withholds the explicit gold label, not
all diagnostic supervision. These checks verify the recorded information boundary,
not the medical validity of the learned rules.

After this trajectory and its evaluations finished, the time gate estimated
28.1 hours for a second GT/correctness-only pair and its evaluations, with
35.0 hours remaining at that decision. The gate uses elapsed time, not holdout
scores. **The second GT run has started; correctness-only follows automatically.**
Each starts empty with training seed 2 and targets the same 250 patients.
No results from the unfinished pair are included above.
