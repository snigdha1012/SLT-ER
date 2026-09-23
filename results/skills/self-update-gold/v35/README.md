# Gold diagnosis: 100-case skill library

This is the exact **v35** library evaluated after **100 training cases**.
It was created after case **97** and contains **12 skills**.
Both diagnosis and reflection use Qwen3-30B-A3B-Instruct-2507-FP8, with 64K reflection context from the first case.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 343/400 (85.75%) | 344/400 (86.00%) | 85.875% |

The original files and [manifest](manifest.json) are unchanged. These are learned experimental rules, not validated clinical guidance. Version numbers belong to this experiment; another arm's identically numbered version is a different library.

[Checkpoint provenance](../../checkpoints.json) · [All published libraries](../../README.md) · [Results and audits](../../../feedback.md)

## Skill files

- [diagnose-appendicitis-ct-imaging](skills/diagnose-appendicitis-ct-imaging/SKILL.md)
- [diagnose-cholecystitis-ct-stranding](skills/diagnose-cholecystitis-ct-stranding/SKILL.md)
- [diagnose-cholecystitis-perforated](skills/diagnose-cholecystitis-perforated/SKILL.md)
- [diagnose-complicated-diverticulitis-fistula](skills/diagnose-complicated-diverticulitis-fistula/SKILL.md)
- [diagnose-diverticulitis-clinical](skills/diagnose-diverticulitis-clinical/SKILL.md)
- [diagnose-diverticulitis-ct](skills/diagnose-diverticulitis-ct/SKILL.md)
- [diagnose-duodenal-diverticulitis-ct](skills/diagnose-duodenal-diverticulitis-ct/SKILL.md)
- [rule-out-pancreatitis-post-gastrectomy](skills/rule-out-pancreatitis-post-gastrectomy/SKILL.md)
- [rule-out-pancreatitis-with-gallstones](skills/rule-out-pancreatitis-with-gallstones/SKILL.md)
- [rule-out-pancreatitis-with-lipase](skills/rule-out-pancreatitis-with-lipase/SKILL.md)
- [rule-out-pancreatitis-with-severe-amylase](skills/rule-out-pancreatitis-with-severe-amylase/SKILL.md)
- [standardize-lab-test-names](skills/standardize-lab-test-names/SKILL.md)
