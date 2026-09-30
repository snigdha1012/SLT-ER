# Qwen3.8-27B-FP8 trajectory-only updates with 16K output: learning run 2, v23

Qwen3.8-27B-FP8 updates skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses.
Reflection receives neither evaluator correctness nor gold diagnosis. This run
uses 16,384 output tokens per reflection call, with 65,536 context tokens.

- Retained after **50 training cases**.
- Created after **case 50**, in `steps/0049/step.json` (zero-based directories).
- Library SHA-256: `52ece007a685fba901827a35011056b3270decc75822a6f0a68b66635703f814`.
- Creation-step SHA-256: `b67f71149f82d612361b470806ac96b884517914a7db54cd36b267b24dd7fab5`.
- **Holdout evaluation complete:** original 400 / 16K diagnosis **80.125%**, averaged over inference seeds 0 and 1. All failures count as incorrect.

These are exact generated instructions, not validated clinical guidance.
Original skill files and manifest are unchanged. Full training records remain
expanded locally. [Study and fixed protocol](../../../reflection-output-budget.md).

## Original skill files

- [commit-when-evidence-sufficient](skills/commit-when-evidence-sufficient/SKILL.md)
- [imaging-contradicts-diagnosis](skills/imaging-contradicts-diagnosis/SKILL.md)
- [match-treatment-to-current-severity](skills/match-treatment-to-current-severity/SKILL.md)
- [prioritize-dominant-acute-process](skills/prioritize-dominant-acute-process/SKILL.md)
- [retry-unrecognized-lab-names](skills/retry-unrecognized-lab-names/SKILL.md)
