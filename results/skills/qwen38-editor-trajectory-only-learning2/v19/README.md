# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 2, v19

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 250 cases.
- Created after training case **227**, recorded in `steps/0226/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `235a56007d3bc1b4e59cf235773be37efc6b05507afa0902f7e0017a783c2f9a`.
- Creation-step SHA-256: `dee3c69087b8006a2c316b34f24c21a17c24be921f3c184a9748441b99fcc267`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-abdominal-pain-workup](skills/acute-abdominal-pain-workup/SKILL.md)
- [transplant-pancreas-considerations](skills/transplant-pancreas-considerations/SKILL.md)
