# Trajectory-only self-update: Learning run 2, 100-case library

This is **v37**, retained after **100 training cases** and created after case **95** (`steps/0094`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 314/400 (78.50%) | 319/400 (79.75%) | 79.125% |

[Results and audits](../../../trajectory-only.md).

## Skill files

- [appendix-perforation-ct-interpretation](skills/appendix-perforation-ct-interpretation/SKILL.md)
- [appendix-uncertainty-approach](skills/appendix-uncertainty-approach/SKILL.md)
- [cholecystitis-diagnosis-with-gallstones](skills/cholecystitis-diagnosis-with-gallstones/SKILL.md)
- [cholecystitis-diagnosis-with-imaging-confirmation](skills/cholecystitis-diagnosis-with-imaging-confirmation/SKILL.md)
- [cholecystitis-diagnosis-without-gallstones](skills/cholecystitis-diagnosis-without-gallstones/SKILL.md)
- [cholecystitis-diagnosis-without-imaging](skills/cholecystitis-diagnosis-without-imaging/SKILL.md)
- [choledocholithiasis-diagnosis-guidance](skills/choledocholithiasis-diagnosis-guidance/SKILL.md)
- [chronic-mesenteric-ischemia-approach](skills/chronic-mesenteric-ischemia-approach/SKILL.md)
- [diverticulitis-perforation-ct-interpretation](skills/diverticulitis-perforation-ct-interpretation/SKILL.md)
- [hepatocellular-injury-workup](skills/hepatocellular-injury-workup/SKILL.md)
- [pancreatitis-lab-confirmation-imaging](skills/pancreatitis-lab-confirmation-imaging/SKILL.md)
- [resilient-lab-request-implementation](skills/resilient-lab-request-implementation/SKILL.md)
