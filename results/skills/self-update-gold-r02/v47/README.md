# R02 Gold diagnosis: 250-case skill library

This exact **v47** library was evaluated after **250 training cases** in the independent second learning trajectory (training engine seed 2).
It was created after case **250** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 346/400 (86.50%) | 350/400 (87.50%) | 87.000% |

The original skill files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Versions are local to each training run.

[Checkpoint provenance](../../checkpoints.json) · [All libraries](../../README.md) · [R02 protocol, deployment and results](../../../feedback-replications.md)

## Skill files

- [assess-pancreatitis-mild-lipase](skills/assess-pancreatitis-mild-lipase/SKILL.md)
- [avoid-redundant-labs-when-ct-diagnostic](skills/avoid-redundant-labs-when-ct-diagnostic/SKILL.md)
- [diagnose-appendicitis-abscess-ct](skills/diagnose-appendicitis-abscess-ct/SKILL.md)
- [diagnose-appendicitis-phlegmon-ct](skills/diagnose-appendicitis-phlegmon-ct/SKILL.md)
- [diagnose-cholecystitis-with-impacted-stone](skills/diagnose-cholecystitis-with-impacted-stone/SKILL.md)
- [diagnose-cholecystitis-without-stones](skills/diagnose-cholecystitis-without-stones/SKILL.md)
- [diagnose-diverticulitis-ct](skills/diagnose-diverticulitis-ct/SKILL.md)
- [diagnose-early-appendicitis-rlq-thickening](skills/diagnose-early-appendicitis-rlq-thickening/SKILL.md)
- [diagnose-early-appendicitis-ultrasound](skills/diagnose-early-appendicitis-ultrasound/SKILL.md)
- [diagnose-pancreatitis-high-lipase](skills/diagnose-pancreatitis-high-lipase/SKILL.md)
- [diagnose-perforated-viscus-free-air](skills/diagnose-perforated-viscus-free-air/SKILL.md)
- [prioritize-lipase-test-pancreatitis](skills/prioritize-lipase-test-pancreatitis/SKILL.md)
