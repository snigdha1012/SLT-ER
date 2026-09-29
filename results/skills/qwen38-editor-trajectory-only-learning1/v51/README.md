# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 1, v51

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 250 cases.
- Created after training case **250**, recorded in `steps/0249/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `6d1474e3ab07b11ddef0eeff41c5f25d89b7e097dbb2dff5a002677b22ee58f0`.
- Creation-step SHA-256: `4728e45224d86a03a4ef02ce3d9fed5e121b7f2160cea9b339b44c03d0a9ad10`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-appendicitis-management](skills/acute-appendicitis-management/SKILL.md)
- [acute-cholecystitis-management](skills/acute-cholecystitis-management/SKILL.md)
- [acute-pancreatitis-management](skills/acute-pancreatitis-management/SKILL.md)
- [diverticulitis-management](skills/diverticulitis-management/SKILL.md)
- [febrile-neutropenia-recognition](skills/febrile-neutropenia-recognition/SKILL.md)
- [gi-foreign-body-evaluation](skills/gi-foreign-body-evaluation/SKILL.md)
- [stable-chronic-vs-acute-new-pathology](skills/stable-chronic-vs-acute-new-pathology/SKILL.md)
- [trust-imaging-over-classic-presentation](skills/trust-imaging-over-classic-presentation/SKILL.md)
