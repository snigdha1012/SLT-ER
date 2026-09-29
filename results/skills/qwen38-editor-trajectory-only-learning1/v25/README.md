# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 1, v25

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 100 cases.
- Created after training case **74**, recorded in `steps/0073/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `34cb1f341b613669f323657a818ec73f509e8d5bd4575a406574d8cb9ce98a52`.
- Creation-step SHA-256: `fc21a10e3c3ac6a71afd01cedb203ad19bd5c08d0ef3c4d5fe9c028ff4f78d28`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-cholecystitis-management](skills/acute-cholecystitis-management/SKILL.md)
- [acute-pancreatitis-management](skills/acute-pancreatitis-management/SKILL.md)
- [gi-foreign-body-evaluation](skills/gi-foreign-body-evaluation/SKILL.md)
- [retry-tool-suggestions](skills/retry-tool-suggestions/SKILL.md)
- [stable-chronic-vs-acute-new-pathology](skills/stable-chronic-vs-acute-new-pathology/SKILL.md)
- [trust-imaging-over-classic-presentation](skills/trust-imaging-over-classic-presentation/SKILL.md)
