# R02 Gold diagnosis: 100-case skill library

This exact **v21** library was evaluated after **100 training cases** in the independent second learning trajectory (training engine seed 2).
It was created after case **99** and contains **11 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 360/400 (90.00%) | 356/400 (89.00%) | 89.500% |

The original skill files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Versions are local to each training run.

[Checkpoint provenance](../../checkpoints.json) · [All libraries](../../README.md) · [R02 protocol, deployment and results](../../../feedback-replications.md)

## Skill files

- [assess-pancreatitis-mild-lipase](skills/assess-pancreatitis-mild-lipase/SKILL.md)
- [assess-pancreatitis-with-gallstones](skills/assess-pancreatitis-with-gallstones/SKILL.md)
- [diagnose-appendicitis-abscess-ct](skills/diagnose-appendicitis-abscess-ct/SKILL.md)
- [diagnose-cholecystitis-with-stones](skills/diagnose-cholecystitis-with-stones/SKILL.md)
- [diagnose-cholecystitis-without-stones](skills/diagnose-cholecystitis-without-stones/SKILL.md)
- [diagnose-diverticulitis-ct](skills/diagnose-diverticulitis-ct/SKILL.md)
- [diagnose-duodenal-diverticulitis-ct](skills/diagnose-duodenal-diverticulitis-ct/SKILL.md)
- [diagnose-early-appendicitis-ct](skills/diagnose-early-appendicitis-ct/SKILL.md)
- [diagnose-early-appendicitis-rlq-thickening](skills/diagnose-early-appendicitis-rlq-thickening/SKILL.md)
- [diagnose-early-appendicitis-ultrasound](skills/diagnose-early-appendicitis-ultrasound/SKILL.md)
- [diagnose-pancreatitis-high-lipase](skills/diagnose-pancreatitis-high-lipase/SKILL.md)
