# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 1, v16

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 50 cases.
- Created after training case **50**, recorded in `steps/0049/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `046a19abdbce5e79a00dc409852b7120028dbe860c95bd502a0b633297ad8c92`.
- Creation-step SHA-256: `f335a32928bf9b742c82eb125df7dbffa6115154aa1e11edef9c25a8d5c4a739`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-cholecystitis-management](skills/acute-cholecystitis-management/SKILL.md)
- [acute-pancreatitis-management](skills/acute-pancreatitis-management/SKILL.md)
- [gi-foreign-body-evaluation](skills/gi-foreign-body-evaluation/SKILL.md)
- [retry-tool-suggestions](skills/retry-tool-suggestions/SKILL.md)
- [trust-imaging-over-classic-presentation](skills/trust-imaging-over-classic-presentation/SKILL.md)
