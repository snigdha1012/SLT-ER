# Documentation index

## Development

- [Architecture and experiment contract](architecture.md)
- [Operations and command map](operations.md)
- [Collaboration review](collaboration_review.md)
- [Next implementation steps](next_steps.md)
- [Initial research findings](research.md)
- [Contribution workflow](../CONTRIBUTING.md)

## Frozen protocols

- [Original 27B baseline](baseline_protocol.md)
- [Qwen9B and Gemma12B](small_model_protocol.md)
- [Qwen30B-A3B MoE](moe_protocol.md)
- [Second generation replicate](seed_repeat_protocol.md)

## Results

The current aggregate view is the [two-seed comparison](seed_comparison.md).
Historical [four-model](model_comparison.md) and [three-model](small_model_comparison.md)
comparisons each describe the first run only.

| Model | Seed 0 | Seed 1 |
| --- | --- | --- |
| Qwen27B | [Report](baseline_results.md) | [Report](baseline_27b_seed1_results.md) |
| Qwen9B | [Report](baseline_qwen35_9b_results.md) | [Report](baseline_qwen35_9b_seed1_results.md) |
| Gemma12B | [Report](baseline_gemma4_12b_results.md) | [Report](baseline_gemma4_12b_seed1_results.md) |
| Qwen30B-A3B MoE | [Report](baseline_qwen3_moe_results.md) | [Report](baseline_qwen3_moe_seed1_results.md) |

Reports contain aggregate results only. Patient-level artifacts remain in ignored
local run directories; a Git checkout does not include that evidence.
