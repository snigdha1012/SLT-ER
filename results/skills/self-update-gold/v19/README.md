# Gold diagnosis: 50-case skill library

This is the exact **v19** library evaluated after **50 training cases**.
It was created after case **49** and contains **10 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 334/400 (83.50%) | 336/400 (84.00%) | 83.750% |

The original files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Version numbers belong to this experiment; another arm's identically numbered version is a different library.

[Checkpoint provenance](../../checkpoints.json) · [All published libraries](../../README.md) · [Results and audits](../../../feedback.md)

## Skill files

- [diagnose-appendicitis-ct](skills/diagnose-appendicitis-ct/SKILL.md)
- [diagnose-cholecystitis-clinical-extended](skills/diagnose-cholecystitis-clinical-extended/SKILL.md)
- [diagnose-cholecystitis-clinical](skills/diagnose-cholecystitis-clinical/SKILL.md)
- [diagnose-diverticulitis-clinical](skills/diagnose-diverticulitis-clinical/SKILL.md)
- [diagnose-diverticulitis-ct](skills/diagnose-diverticulitis-ct/SKILL.md)
- [diagnose-diverticulitis-general](skills/diagnose-diverticulitis-general/SKILL.md)
- [diagnose-duodenal-diverticulitis-ct](skills/diagnose-duodenal-diverticulitis-ct/SKILL.md)
- [diagnose-epiploic-appendagitis-ct](skills/diagnose-epiploic-appendagitis-ct/SKILL.md)
- [rule-out-pancreatitis-post-gastrectomy](skills/rule-out-pancreatitis-post-gastrectomy/SKILL.md)
- [rule-out-pancreatitis-with-lipase](skills/rule-out-pancreatitis-with-lipase/SKILL.md)
