# Correctness-only: 100-case skill library

This is the exact **v35** library evaluated after **100 training cases**.
It was created after case **99** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 345/400 (86.25%) | 346/400 (86.50%) | 86.375% |

The original files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Version numbers belong to this experiment; another arm's identically numbered version is a different library.

[Checkpoint provenance](../../checkpoints.json) · [All published libraries](../../README.md) · [Results and audits](../../../feedback.md)

## Skill files

- [avoid-epiploic-misdiagnosis](skills/avoid-epiploic-misdiagnosis/SKILL.md)
- [avoid-epiploic-sigmoid](skills/avoid-epiploic-sigmoid/SKILL.md)
- [confirm-cholecystitis-ct](skills/confirm-cholecystitis-ct/SKILL.md)
- [confirm-duodenal-leak-ct](skills/confirm-duodenal-leak-ct/SKILL.md)
- [diagnose-biliary-adenocarcinoma](skills/diagnose-biliary-adenocarcinoma/SKILL.md)
- [diagnose-pancreatitis](skills/diagnose-pancreatitis/SKILL.md)
- [evaluate-cholecystitis-risk](skills/evaluate-cholecystitis-risk/SKILL.md)
- [interpret-duodenal-perforation](skills/interpret-duodenal-perforation/SKILL.md)
- [interpret-negative-appendix-ct](skills/interpret-negative-appendix-ct/SKILL.md)
- [prevent-epiploic-without-imaging](skills/prevent-epiploic-without-imaging/SKILL.md)
- [verify-duodenal-leak-ct](skills/verify-duodenal-leak-ct/SKILL.md)
- [verify-epiploic-appendagitis-ct](skills/verify-epiploic-appendagitis-ct/SKILL.md)
