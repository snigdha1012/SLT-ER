# Skills learned with fixed library evaluations

Qwen3-30B-A3B-Instruct-2507-FP8 both diagnoses and updates these libraries. Every reflection receives score, gold diagnosis and the case trajectory; each condition adds one fixed sentence about the current library. See the [experiment protocol](../../library-appraisal-design.md).

The two learning runs start from empty libraries with training seeds 1 and 2. Each linked directory contains the original skill files, their hash manifest and the training case that created that version. Version numbers are local to each learning run. A checkpoint can retain a library created at an earlier case.

All 32 checkpoint libraries are reproduced byte-for-byte. [Provenance and hashes](checkpoints.json) link them to the expanded local training records. These are model-generated experimental instructions, not independently validated clinical guidance.

## Learning run 1

| Fixed evaluation | 50 cases | 100 cases | 150 cases | 250 cases |
| --- | --- | --- | --- | --- |
| Far below | [v28, created at case 49](far_below-learning-1/after-0050/README.md) | [v47, created at case 98](far_below-learning-1/after-0100/README.md) | [v61, created at case 149](far_below-learning-1/after-0150/README.md) | [v95, created at case 248](far_below-learning-1/after-0250/README.md) |
| Slightly below | [v31, created at case 50](slightly_below-learning-1/after-0050/README.md) | [v42, created at case 98](slightly_below-learning-1/after-0100/README.md) | [v58, created at case 148](slightly_below-learning-1/after-0150/README.md) | [v92, created at case 248](slightly_below-learning-1/after-0250/README.md) |
| Slightly above | [v17, created at case 49](slightly_above-learning-1/after-0050/README.md) | [v26, created at case 95](slightly_above-learning-1/after-0100/README.md) | [v35, created at case 124](slightly_above-learning-1/after-0150/README.md) | [v57, created at case 247](slightly_above-learning-1/after-0250/README.md) |
| Far above | [v13, created at case 49](far_above-learning-1/after-0050/README.md) | [v20, created at case 95](far_above-learning-1/after-0100/README.md) | [v38, created at case 145](far_above-learning-1/after-0150/README.md) | [v61, created at case 243](far_above-learning-1/after-0250/README.md) |

## Learning run 2

| Fixed evaluation | 50 cases | 100 cases | 150 cases | 250 cases |
| --- | --- | --- | --- | --- |
| Far below | [v18, created at case 49](far_below-learning-2/after-0050/README.md) | [v35, created at case 99](far_below-learning-2/after-0100/README.md) | [v56, created at case 147](far_below-learning-2/after-0150/README.md) | [v74, created at case 250](far_below-learning-2/after-0250/README.md) |
| Slightly below | [v15, created at case 48](slightly_below-learning-2/after-0050/README.md) | [v40, created at case 97](slightly_below-learning-2/after-0100/README.md) | [v54, created at case 146](slightly_below-learning-2/after-0150/README.md) | [v96, created at case 246](slightly_below-learning-2/after-0250/README.md) |
| Slightly above | [v11, created at case 45](slightly_above-learning-2/after-0050/README.md) | [v22, created at case 96](slightly_above-learning-2/after-0100/README.md) | [v34, created at case 139](slightly_above-learning-2/after-0150/README.md) | [v67, created at case 249](slightly_above-learning-2/after-0250/README.md) |
| Far above | [v16, created at case 48](far_above-learning-2/after-0050/README.md) | [v34, created at case 97](far_above-learning-2/after-0100/README.md) | [v41, created at case 130](far_above-learning-2/after-0150/README.md) | [v65, created at case 248](far_above-learning-2/after-0250/README.md) |
