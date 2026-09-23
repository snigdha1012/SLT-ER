# Correctness-only: 250-case skill library

This is the exact **v85** library evaluated after **250 training cases**.
It was created after case **247** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 318/400 (79.50%) | 315/400 (78.75%) | 79.125% |

The original files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Version numbers belong to this experiment; another arm's identically numbered version is a different library.

[Checkpoint provenance](../../checkpoints.json) · [All published libraries](../../README.md) · [Results and audits](../../../feedback.md)

## Skill files

- [avoid-epiploic-misdiagnosis](skills/avoid-epiploic-misdiagnosis/SKILL.md)
- [avoid-epiploic-sigmoid](skills/avoid-epiploic-sigmoid/SKILL.md)
- [confirm-duodenal-leak-ct](skills/confirm-duodenal-leak-ct/SKILL.md)
- [confirm-obstruction-ct](skills/confirm-obstruction-ct/SKILL.md)
- [confirm-perforation-ct](skills/confirm-perforation-ct/SKILL.md)
- [diagnose-mirizzi-syndrome](skills/diagnose-mirizzi-syndrome/SKILL.md)
- [diagnose-pancreatitis-contrast](skills/diagnose-pancreatitis-contrast/SKILL.md)
- [differentiate-perforation-abscess](skills/differentiate-perforation-abscess/SKILL.md)
- [evaluate-cholecystitis-risk](skills/evaluate-cholecystitis-risk/SKILL.md)
- [require-imaging-for-cholecystitis](skills/require-imaging-for-cholecystitis/SKILL.md)
- [validate-imaging-availability](skills/validate-imaging-availability/SKILL.md)
- [verify-bile-leak-ct](skills/verify-bile-leak-ct/SKILL.md)
