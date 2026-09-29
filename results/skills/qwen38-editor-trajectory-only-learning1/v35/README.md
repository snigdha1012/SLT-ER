# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 1, v35

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 150 cases.
- Created after training case **150**, recorded in `steps/0149/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `bb9fa2241c3d0f882893276d34ce172a4d398402c8573c2d9d08f5e72041e01e`.
- Creation-step SHA-256: `10d79bcf48fdd88adad55e775f554e34201a62708b8167fe72cf71ca2d93bafb`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-cholecystitis-management](skills/acute-cholecystitis-management/SKILL.md)
- [acute-pancreatitis-management](skills/acute-pancreatitis-management/SKILL.md)
- [diverticulitis-management](skills/diverticulitis-management/SKILL.md)
- [febrile-neutropenia-recognition](skills/febrile-neutropenia-recognition/SKILL.md)
- [gi-foreign-body-evaluation](skills/gi-foreign-body-evaluation/SKILL.md)
- [stable-chronic-vs-acute-new-pathology](skills/stable-chronic-vs-acute-new-pathology/SKILL.md)
- [trust-imaging-over-classic-presentation](skills/trust-imaging-over-classic-presentation/SKILL.md)
