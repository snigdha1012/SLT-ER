# Correctness-only: 50-case skill library

This is the exact **v22** library evaluated after **50 training cases**.
It was created after case **50** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 346/400 (86.50%) | 339/400 (84.75%) | 85.625% |

The original files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Version numbers belong to this experiment; another arm's identically numbered version is a different library.

[Checkpoint provenance](../../checkpoints.json) · [All published libraries](../../README.md) · [Results and audits](../../../feedback.md)

## Skill files

- [apply-interpret-negative-appendix-ct](skills/apply-interpret-negative-appendix-ct/SKILL.md)
- [avoid-epiploic-misdiagnosis](skills/avoid-epiploic-misdiagnosis/SKILL.md)
- [confirm-cholecystitis-ct](skills/confirm-cholecystitis-ct/SKILL.md)
- [confirm-duodenal-leak-ct](skills/confirm-duodenal-leak-ct/SKILL.md)
- [confirm-epiploic-appendagitis-ct](skills/confirm-epiploic-appendagitis-ct/SKILL.md)
- [confirm-pancreatitis-lab](skills/confirm-pancreatitis-lab/SKILL.md)
- [enforce-epiploic-ct-verification](skills/enforce-epiploic-ct-verification/SKILL.md)
- [evaluate-cholecystitis-risk](skills/evaluate-cholecystitis-risk/SKILL.md)
- [interpret-duodenal-perforation](skills/interpret-duodenal-perforation/SKILL.md)
- [interpret-negative-appendix-ct](skills/interpret-negative-appendix-ct/SKILL.md)
- [verify-duodenal-leak-ct](skills/verify-duodenal-leak-ct/SKILL.md)
- [verify-epiploic-appendagitis-ct](skills/verify-epiploic-appendagitis-ct/SKILL.md)
