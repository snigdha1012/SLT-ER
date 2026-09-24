# R02 Correctness-only: 250-case skill library

This exact **v91** library was evaluated after **250 training cases** in the independent second learning trajectory (training engine seed 2).
It was created after case **249** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 330/400 (82.50%) | 343/400 (85.75%) | 84.125% |

The original skill files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Versions are local to each training run.

[Checkpoint provenance](../../checkpoints.json) · [All libraries](../../README.md) · [R02 protocol, deployment and results](../../../feedback-replications.md)

## Skill files

- [appendicitis-early-ct-interpretation](skills/appendicitis-early-ct-interpretation/SKILL.md)
- [cholecystitis-ct-diagnosis](skills/cholecystitis-ct-diagnosis/SKILL.md)
- [cholecystitis-ct-interpretation-priority](skills/cholecystitis-ct-interpretation-priority/SKILL.md)
- [gallbladder-perforation-diagnosis](skills/gallbladder-perforation-diagnosis/SKILL.md)
- [imaging-availability-validation](skills/imaging-availability-validation/SKILL.md)
- [lab-value-validation-for-etiologic-diagnosis](skills/lab-value-validation-for-etiologic-diagnosis/SKILL.md)
- [obstructive-pancreatitis-first](skills/obstructive-pancreatitis-first/SKILL.md)
- [pancreatitis-clinical-diagnosis-override](skills/pancreatitis-clinical-diagnosis-override/SKILL.md)
- [pancreatitis-clinical-diagnosis-pending-imaging](skills/pancreatitis-clinical-diagnosis-pending-imaging/SKILL.md)
- [perforated-diverticulitis-diagnosis](skills/perforated-diverticulitis-diagnosis/SKILL.md)
- [perforation-confirmation-requirement](skills/perforation-confirmation-requirement/SKILL.md)
- [skill-usage-protocol](skills/skill-usage-protocol/SKILL.md)
