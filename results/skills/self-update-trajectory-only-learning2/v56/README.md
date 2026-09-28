# Trajectory-only self-update: Learning run 2, 150-case library

This is **v56**, retained after **150 training cases** and created after case **149** (`steps/0148`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

Supplementary evaluation is pending. This saved library is published for inspection; no accuracy is reported yet.

## Skill files

- [appendix-uncertainty-approach](skills/appendix-uncertainty-approach/SKILL.md)
- [cholecystitis-diagnosis-with-gallstones](skills/cholecystitis-diagnosis-with-gallstones/SKILL.md)
- [cholecystitis-diagnosis-with-imaging-confirmation](skills/cholecystitis-diagnosis-with-imaging-confirmation/SKILL.md)
- [cholecystitis-diagnosis-without-imaging](skills/cholecystitis-diagnosis-without-imaging/SKILL.md)
- [cholecystitis-urgent-imaging-guidance](skills/cholecystitis-urgent-imaging-guidance/SKILL.md)
- [choledocholithiasis-diagnosis-guidance](skills/choledocholithiasis-diagnosis-guidance/SKILL.md)
- [chronic-mesenteric-ischemia-approach](skills/chronic-mesenteric-ischemia-approach/SKILL.md)
- [diverticulitis-ct-interpretation-with-internal-air](skills/diverticulitis-ct-interpretation-with-internal-air/SKILL.md)
- [infectious-colitis-diagnosis-guidance](skills/infectious-colitis-diagnosis-guidance/SKILL.md)
- [lab-test-name-standardization](skills/lab-test-name-standardization/SKILL.md)
- [pancreatitis-lab-confirmation-imaging](skills/pancreatitis-lab-confirmation-imaging/SKILL.md)
- [post-cholecystectomy-bile-leak-interpretation](skills/post-cholecystectomy-bile-leak-interpretation/SKILL.md)
