# Qwen3.8-27B-FP8 trajectory-only updates with 16K output: learning run 1, v26

Qwen3.8-27B-FP8 updates skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses.
Reflection receives neither evaluator correctness nor gold diagnosis. This run
uses 16,384 output tokens per reflection call, with 65,536 context tokens.

- Retained after **50 training cases**.
- Created after **case 48**, in `steps/0047/step.json` (zero-based directories).
- Library SHA-256: `e8a3477c9ff38aea381961154b61b11c85d1ec62cffa1ad3e7402b7244cbea12`.
- Creation-step SHA-256: `13ed9ee60297fabf6f004b49b4363cfb63dfa138f85a0bc272c619f28f60b690`.
- **Holdout evaluation complete:** original 400 / 16K diagnosis **81.250%**, averaged over inference seeds 0 and 1. All failures count as incorrect.

These are exact generated instructions, not validated clinical guidance.
Original skill files and manifest are unchanged. Full training records remain
expanded locally. [Study and fixed protocol](../../../reflection-output-budget.md).

## Original skill files

- [cholecystitis-vs-biliary-colic](skills/cholecystitis-vs-biliary-colic/SKILL.md)
- [gi-foreign-body-management](skills/gi-foreign-body-management/SKILL.md)
- [imaging-localization-interpretation](skills/imaging-localization-interpretation/SKILL.md)
- [mcp-clinical-tool-conventions](skills/mcp-clinical-tool-conventions/SKILL.md)
