# Trajectory-only self-update: Learning run 2, 50-case library

This is **v18**, retained after **50 training cases** and created after case **49** (`steps/0048`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

Supplementary evaluation is pending. This saved library is published for inspection; no accuracy is reported yet.

## Skill files

- [appendix-uncertainty-approach](skills/appendix-uncertainty-approach/SKILL.md)
- [cautious-appendix-ct-interpretation](skills/cautious-appendix-ct-interpretation/SKILL.md)
- [cholecystitis-diagnosis-caution](skills/cholecystitis-diagnosis-caution/SKILL.md)
- [cholecystitis-diagnosis-with-gallstones](skills/cholecystitis-diagnosis-with-gallstones/SKILL.md)
- [cholecystitis-diagnosis-with-imaging-confirmation](skills/cholecystitis-diagnosis-with-imaging-confirmation/SKILL.md)
- [cholecystitis-diagnosis-without-imaging](skills/cholecystitis-diagnosis-without-imaging/SKILL.md)
- [chronic-mesenteric-ischemia-approach](skills/chronic-mesenteric-ischemia-approach/SKILL.md)
- [chronic-post-op-pain-evaluation](skills/chronic-post-op-pain-evaluation/SKILL.md)
- [diverticulitis-perforation-ct-interpretation](skills/diverticulitis-perforation-ct-interpretation/SKILL.md)
- [hepatocellular-injury-workup](skills/hepatocellular-injury-workup/SKILL.md)
- [imaging-confirmation-enforcement](skills/imaging-confirmation-enforcement/SKILL.md)
- [resilient-lab-request-implementation](skills/resilient-lab-request-implementation/SKILL.md)
