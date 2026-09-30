# Qwen3.8-27B-FP8 trajectory-only updates with 16K output: learning run 2, v49

Qwen3.8-27B-FP8 updates skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses.
Reflection receives neither evaluator correctness nor gold diagnosis. This run
uses 16,384 output tokens per reflection call, with 65,536 context tokens.

- Retained after **100 training cases**.
- Created after **case 96**, in `steps/0095/step.json` (zero-based directories).
- Library SHA-256: `d43f59a2f500f811cbeab6b999506de7e946908ba9259b1ca40b8cac7edf6ad1`.
- Creation-step SHA-256: `80c94ba7c2d4af4d68bc9b719ddc6734ca23a7b722fa79fd64ccc5503a7b5069`.
- **Holdout evaluation complete:** original 400 / 16K diagnosis **82.375%**; separate 400 / 32K diagnosis **80.875%**, each averaged over inference seeds 0 and 1. All failures count as incorrect.

These are exact generated instructions, not validated clinical guidance.
Original skill files and manifest are unchanged. Full training records remain
expanded locally. [Study and fixed protocol](../../../reflection-output-budget.md).

## Original skill files

- [commit-when-evidence-sufficient](skills/commit-when-evidence-sufficient/SKILL.md)
- [imaging-contradicts-diagnosis](skills/imaging-contradicts-diagnosis/SKILL.md)
- [include-acute-complication-in-diagnosis](skills/include-acute-complication-in-diagnosis/SKILL.md)
- [match-treatment-to-current-severity](skills/match-treatment-to-current-severity/SKILL.md)
- [prioritize-dominant-acute-process](skills/prioritize-dominant-acute-process/SKILL.md)
- [retry-unrecognized-lab-names](skills/retry-unrecognized-lab-names/SKILL.md)
