# Empty-library model baselines

[Back to the main results](../README.md#results)

Empty skill libraries, no learning. Each model ran twice on the **same 400 cases**
with engine seeds 0 and 1. Values below are the means of those two runs.

| Model | Diagnosis accuracy | Thinking |
| --- | ---: | --- |
| [Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8) | 84.50% | On |
| [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | 76.25% | On |
| [Gemma4-12B-IT](https://huggingface.co/google/gemma-4-12B-it) | 74.50% | On |
| [Qwen3-30B-A3B-Instruct-2507-FP8](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8) | 80.50% | Off |

The score measures primary diagnosis only; treatment quality is not scored.
Failed or incomplete cases count as incorrect. This is not the full upstream evaluator.

These are two stochastic runs on the same patients, not 800 independent cases.
The [scorer](../src/clinical_skill_loop/evaluation/diagnosis.py) defines the diagnosis metric;
the [Harness adapter](../src/clinical_skill_loop/agent/harness.py) defines prompts and budgets.
