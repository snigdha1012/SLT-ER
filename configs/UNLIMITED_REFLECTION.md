# Unlimited-step reflection for new runs

Use a fresh run directory. Do not resume a capped-step experiment with changed
settings. The default and historical configs still enforce their original cap.

Select the following `--feedback-config` in the existing learning command:

| Reviser / feedback | Config |
| --- | --- |
| Qwen, trajectory only | `configs/feedback-trajectory-only-64k-unlimited.toml` |
| Qwen, correct/incorrect | `configs/feedback-score-only-64k-unlimited.toml` |
| Qwen, correct diagnosis | `configs/feedback-64k-unlimited.toml` |
| Qwen, clinical guidelines | `configs/feedback-gold-guideline-64k-unlimited.toml` |
| Gemma reflection | `configs/gemma/feedback-unlimited.toml` |
| Qwen3.8 teacher directly revising, trajectory only | `configs/feedback-qwen38-trajectory-only-64k-unlimited.toml` |
| Qwen3.8 teacher directly revising, correct/incorrect | `configs/feedback-qwen38-score-only-64k-unlimited.toml` |
| Qwen3.8 teacher directly revising, correct diagnosis | `configs/feedback-qwen38-64k-unlimited.toml` |

Keep the corresponding feedback mode unchanged. In personalized advice, use the
student's unlimited feedback config above AND select
`configs/personalized-teacher-native-unlimited.toml` in the existing advisor
configuration if the advisor should also have no step cap. The two sessions have
independent settings; enabling one does not enable the other.

`unlimited_steps = true` disables the wrapper's model-step check and removes the
step-limit sentence from the model prompt. `max_steps = 20` remains as an inactive
fallback field in those configs. A 900-second wall-time limit still applies,
including while the SDK waits without sending events. Context and per-response
output caps, models, sampling and skill validation are unchanged. A context-limit
termination is recorded as `ContextBudgetExceeded`, not a successful reflection.

Diagnosis and holdout configs do NOT enable unlimited steps and retain the
20-step limit. Run reflection in the main thread of its own Linux/macOS process:
the hard wall-time timer uses SIGALRM and must not overwrite an existing timer.
This matches the deployed Vista/Miata learning-lane process arrangement.

For clinical guidelines, follow `GUIDELINES_RERUN.md`, substituting only the
unlimited feedback config named above for a new protocol run. Its historical
20-step instructions remain applicable to the original capped protocol.
