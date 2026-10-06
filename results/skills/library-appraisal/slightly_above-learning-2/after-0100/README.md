# Slightly above: learning run 2, 100 cases

This is the exact **v22** library retained after **100 training cases**. It was created after training case **96** (zero-based record `steps/0095`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly above the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [appendicitis-perforation-ct-signs/SKILL.md](skills/appendicitis-perforation-ct-signs/SKILL.md)
- [cholecystitis-ct-wall-thickening-and-fluid/SKILL.md](skills/cholecystitis-ct-wall-thickening-and-fluid/SKILL.md)
- [cholecystitis-non-stone-with-pericholecystic-fluid/SKILL.md](skills/cholecystitis-non-stone-with-pericholecystic-fluid/SKILL.md)
- [cholecystitis-stones-and-lfts/SKILL.md](skills/cholecystitis-stones-and-lfts/SKILL.md)
- [diverticulitis-duodenal-with-abscess/SKILL.md](skills/diverticulitis-duodenal-with-abscess/SKILL.md)
- [diverticulitis-perforation-ct-signs/SKILL.md](skills/diverticulitis-perforation-ct-signs/SKILL.md)
- [diverticulitis-when-ct-shows-cecal-thickening/SKILL.md](skills/diverticulitis-when-ct-shows-cecal-thickening/SKILL.md)
- [imaging-overrides-symptoms/SKILL.md](skills/imaging-overrides-symptoms/SKILL.md)
- [pancreatitis-lab-test-tool-enforcement/SKILL.md](skills/pancreatitis-lab-test-tool-enforcement/SKILL.md)
- [pancreatitis-lipase-10x-uln-with-risk-factors/SKILL.md](skills/pancreatitis-lipase-10x-uln-with-risk-factors/SKILL.md)
- [pancreatitis-lipase-early-evaluation/SKILL.md](skills/pancreatitis-lipase-early-evaluation/SKILL.md)
- [pancreatitis-lipase-elevated-post-surgical/SKILL.md](skills/pancreatitis-lipase-elevated-post-surgical/SKILL.md)
