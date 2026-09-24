# R02 Correctness-only: 100-case skill library

This exact **v40** library was evaluated after **100 training cases** in the independent second learning trajectory (training engine seed 2).
It was created after case **96** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 315/400 (78.75%) | 309/400 (77.25%) | 78.000% |

The original skill files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Versions are local to each training run.

[Checkpoint provenance](../../checkpoints.json) · [All libraries](../../README.md) · [R02 protocol, deployment and results](../../../feedback-replications.md)

## Skill files

- [appendicitis-early-ct-interpretation](skills/appendicitis-early-ct-interpretation/SKILL.md)
- [cholestatic-liver-pattern-interpretation](skills/cholestatic-liver-pattern-interpretation/SKILL.md)
- [clinical-diagnosis-when-imaging-unavailable](skills/clinical-diagnosis-when-imaging-unavailable/SKILL.md)
- [fistula-diagnosis-integration](skills/fistula-diagnosis-integration/SKILL.md)
- [imaging-confirmation-for-pancreatitis](skills/imaging-confirmation-for-pancreatitis/SKILL.md)
- [imaging-finding-interpretation](skills/imaging-finding-interpretation/SKILL.md)
- [imaging-first-rule](skills/imaging-first-rule/SKILL.md)
- [imaging-interpretation-abscess](skills/imaging-interpretation-abscess/SKILL.md)
- [imaging-interpretation-integration-validation](skills/imaging-interpretation-integration-validation/SKILL.md)
- [lab-value-validation-for-etiologic-diagnosis](skills/lab-value-validation-for-etiologic-diagnosis/SKILL.md)
- [lesion-characterization-first](skills/lesion-characterization-first/SKILL.md)
- [obstructive-pancreatitis-first](skills/obstructive-pancreatitis-first/SKILL.md)
