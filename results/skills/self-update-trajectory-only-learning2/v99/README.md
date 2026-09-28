# Trajectory-only self-update: Learning run 2, 250-case library

This is **v99**, retained after **250 training cases** and created after case **245** (`steps/0244`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 160/400 (40.00%) | 123/400 (30.75%) | 35.375% |

[Results and audits](../../../trajectory-only.md).

## Skill files

- [anastomotic-strictures-post-op](skills/anastomotic-strictures-post-op/SKILL.md)
- [aortic-dissection-urgent-approach](skills/aortic-dissection-urgent-approach/SKILL.md)
- [appendicitis-ct-interpretation](skills/appendicitis-ct-interpretation/SKILL.md)
- [cholecystitis-diagnosis-with-imaging-only](skills/cholecystitis-diagnosis-with-imaging-only/SKILL.md)
- [cholecystitis-diagnosis-with-stones-and-distension](skills/cholecystitis-diagnosis-with-stones-and-distension/SKILL.md)
- [choledocholithiasis-diagnosis-guidance](skills/choledocholithiasis-diagnosis-guidance/SKILL.md)
- [chronic-mesenteric-ischemia-approach](skills/chronic-mesenteric-ischemia-approach/SKILL.md)
- [imaging-confirmation-with-tool-validation](skills/imaging-confirmation-with-tool-validation/SKILL.md)
- [infectious-colitis-diagnosis-guidance](skills/infectious-colitis-diagnosis-guidance/SKILL.md)
- [lab-test-name-resolution](skills/lab-test-name-resolution/SKILL.md)
- [lab-test-name-standardization](skills/lab-test-name-standardization/SKILL.md)
- [pancreatitis-lab-confirmation-imaging](skills/pancreatitis-lab-confirmation-imaging/SKILL.md)
