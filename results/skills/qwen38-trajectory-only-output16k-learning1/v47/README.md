# Qwen3.8-27B-FP8 trajectory-only updates with 16K output: learning run 1, v47

Qwen3.8-27B-FP8 updates skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses.
Reflection receives neither evaluator correctness nor gold diagnosis. This run
uses 16,384 output tokens per reflection call, with 65,536 context tokens.

- Retained after **100 training cases**.
- Created after **case 95**, in `steps/0094/step.json` (zero-based directories).
- Library SHA-256: `376f6c99b30903f5fa15d13d8450e6550777870efcb524850aa950d0e066f3d0`.
- Creation-step SHA-256: `b05779c33c1fc2054c648f8caa11ead058652b726b9cbfc934d2129fa874b1fb`.
- **Holdout evaluation complete:** original 400 / 16K diagnosis **79.625%**; separate 400 / 32K diagnosis **78.875%**, each averaged over inference seeds 0 and 1. All failures count as incorrect.

These are exact generated instructions, not validated clinical guidance.
Original skill files and manifest are unchanged. Full training records remain
expanded locally. [Study and fixed protocol](../../../reflection-output-budget.md).

## Original skill files

- [cholecystitis-vs-biliary-colic](skills/cholecystitis-vs-biliary-colic/SKILL.md)
- [gi-foreign-body-management](skills/gi-foreign-body-management/SKILL.md)
- [imaging-localization-interpretation](skills/imaging-localization-interpretation/SKILL.md)
- [mcp-clinical-tool-conventions](skills/mcp-clinical-tool-conventions/SKILL.md)
