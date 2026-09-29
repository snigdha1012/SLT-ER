# Qwen3.8-27B-FP8 trajectory-only skills: Learning run 2, v15

Qwen3.8-27B-FP8 updates these skills; Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients.
Reflection receives the submitted answer and clinical trajectory, without evaluator correctness or gold diagnosis.

- Retained at training checkpoints: 50 cases.
- Created after training case **35**, recorded in `steps/0034/step.json` (zero-based directory numbering).
- Skill-library tree SHA-256: `34e94b6c50150a9bf25020b2e7cdc7154347d0320e38d3341f7e6380f7a87c3c`.
- Creation-step SHA-256: `5d3f660417d5294298be3aa85dcbc618cb96a6a90b63c6b6c1dadfdda8db868f`.

These are exact generated instructions, not validated clinical guidance. The original skill files and manifest are unchanged.
Full training traces remain expanded in the local experiment records. See the [experiment protocol](../../../stronger-trajectory-only-protocol.md).

## Original skill files

- [acute-abdominal-pain-workup](skills/acute-abdominal-pain-workup/SKILL.md)
