# Slightly above: learning run 2, 250 cases

This is the exact **v67** library retained after **250 training cases**. It was created after training case **249** (zero-based record `steps/0248`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly above the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [appendicitis-ct-standard-signs/SKILL.md](skills/appendicitis-ct-standard-signs/SKILL.md)
- [appendicitis-perforation-ct-signs/SKILL.md](skills/appendicitis-perforation-ct-signs/SKILL.md)
- [cholecystitis-diagnosis-termination/SKILL.md](skills/cholecystitis-diagnosis-termination/SKILL.md)
- [cholecystitis-non-stone-with-pericholecystic-fluid/SKILL.md](skills/cholecystitis-non-stone-with-pericholecystic-fluid/SKILL.md)
- [cholecystitis-stones-and-lfts/SKILL.md](skills/cholecystitis-stones-and-lfts/SKILL.md)
- [cholecystitis-stones-with-symptoms/SKILL.md](skills/cholecystitis-stones-with-symptoms/SKILL.md)
- [diagnostic-workflow-termination/SKILL.md](skills/diagnostic-workflow-termination/SKILL.md)
- [diverticulitis-duodenal-with-abscess/SKILL.md](skills/diverticulitis-duodenal-with-abscess/SKILL.md)
- [diverticulitis-perforation-ct-signs/SKILL.md](skills/diverticulitis-perforation-ct-signs/SKILL.md)
- [laboratory-tests-name-resolution/SKILL.md](skills/laboratory-tests-name-resolution/SKILL.md)
- [pancreatitis-lipase-10x-uln-with-risk-factors/SKILL.md](skills/pancreatitis-lipase-10x-uln-with-risk-factors/SKILL.md)
- [physical-exam-tool-enforcement/SKILL.md](skills/physical-exam-tool-enforcement/SKILL.md)
