# R02 Correctness-only: 50-case skill library

This exact **v20** library was evaluated after **50 training cases** in the independent second learning trajectory (training engine seed 2).
It was created after case **49** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 298/400 (74.50%) | 306/400 (76.50%) | 75.500% |

The original skill files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Versions are local to each training run.

[Checkpoint provenance](../../checkpoints.json) · [All libraries](../../README.md) · [R02 protocol, deployment and results](../../../feedback-replications.md)

## Skill files

- [classic-imaging-interpretation](skills/classic-imaging-interpretation/SKILL.md)
- [clinical-diagnosis-when-imaging-unavailable](skills/clinical-diagnosis-when-imaging-unavailable/SKILL.md)
- [imaging-confirmation-over-clinical-suspicion](skills/imaging-confirmation-over-clinical-suspicion/SKILL.md)
- [imaging-finding-interpretation](skills/imaging-finding-interpretation/SKILL.md)
- [imaging-interpretation-abscess](skills/imaging-interpretation-abscess/SKILL.md)
- [imaging-interpretation-integration-validation](skills/imaging-interpretation-integration-validation/SKILL.md)
- [imaging-interpretation-integration](skills/imaging-interpretation-integration/SKILL.md)
- [imaging-unavailable-diagnosis-prevention](skills/imaging-unavailable-diagnosis-prevention/SKILL.md)
- [lab-test-name-correction-improvement](skills/lab-test-name-correction-improvement/SKILL.md)
- [lab-test-name-correction](skills/lab-test-name-correction/SKILL.md)
- [lab-value-validation-for-etiologic-diagnosis](skills/lab-value-validation-for-etiologic-diagnosis/SKILL.md)
- [lesion-characterization-first](skills/lesion-characterization-first/SKILL.md)
