# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 2, v18

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 100, 150 cases.
- Created after training case **67**, recorded in `steps/0066/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `450fc0c9aa22e1e383dc1a53c242d5a3e671a1e296c2e53508deb599407d77d0`.
- Creation-step SHA-256: `1d833f028fe6131df5a6d2edf81e500efb6e66845f79904b64caf895b2f839a2`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-abdominal-pain-workup](skills/acute-abdominal-pain-workup/SKILL.md)
- [transplant-pancreas-considerations](skills/transplant-pancreas-considerations/SKILL.md)
