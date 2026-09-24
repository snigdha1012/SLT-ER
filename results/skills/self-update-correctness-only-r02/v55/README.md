# R02 Correctness-only: 150-case skill library

This exact **v55** library was evaluated after **150 training cases** in the independent second learning trajectory (training engine seed 2).
It was created after case **150** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 355/400 (88.75%) | 351/400 (87.75%) | 88.250% |

The original skill files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Versions are local to each training run.

[Checkpoint provenance](../../checkpoints.json) · [All libraries](../../README.md) · [R02 protocol, deployment and results](../../../feedback-replications.md)

## Skill files

- [appendicitis-early-ct-interpretation](skills/appendicitis-early-ct-interpretation/SKILL.md)
- [cholecystitis-ct-diagnosis](skills/cholecystitis-ct-diagnosis/SKILL.md)
- [fistula-diagnosis-integration](skills/fistula-diagnosis-integration/SKILL.md)
- [imaging-confirmation-for-pancreatitis](skills/imaging-confirmation-for-pancreatitis/SKILL.md)
- [imaging-finding-interpretation](skills/imaging-finding-interpretation/SKILL.md)
- [imaging-interpretation-abscess](skills/imaging-interpretation-abscess/SKILL.md)
- [lab-value-validation-for-etiologic-diagnosis](skills/lab-value-validation-for-etiologic-diagnosis/SKILL.md)
- [lesion-characterization-first](skills/lesion-characterization-first/SKILL.md)
- [obstructive-pancreatitis-clinical-bridge](skills/obstructive-pancreatitis-clinical-bridge/SKILL.md)
- [obstructive-pancreatitis-first](skills/obstructive-pancreatitis-first/SKILL.md)
- [pancreatitis-clinical-diagnosis-pending-imaging](skills/pancreatitis-clinical-diagnosis-pending-imaging/SKILL.md)
- [perforated-diverticulitis-diagnosis](skills/perforated-diverticulitis-diagnosis/SKILL.md)
