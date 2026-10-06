# Slightly above: learning run 2, 50 cases

This is the exact **v11** library retained after **50 training cases**. It was created after training case **45** (zero-based record `steps/0044`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly above the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [appendicitis-perforation-ct-signs/SKILL.md](skills/appendicitis-perforation-ct-signs/SKILL.md)
- [cholecystitis-non-stone-with-pericholecystic-fluid/SKILL.md](skills/cholecystitis-non-stone-with-pericholecystic-fluid/SKILL.md)
- [cholecystitis-urgent-if-stones-and-systemic/SKILL.md](skills/cholecystitis-urgent-if-stones-and-systemic/SKILL.md)
- [diverticulitis-duodenal-with-abscess/SKILL.md](skills/diverticulitis-duodenal-with-abscess/SKILL.md)
- [diverticulitis-perforation-ct-signs/SKILL.md](skills/diverticulitis-perforation-ct-signs/SKILL.md)
- [diverticulitis-when-ct-shows-cecal-thickening/SKILL.md](skills/diverticulitis-when-ct-shows-cecal-thickening/SKILL.md)
- [imaging-overrides-symptoms/SKILL.md](skills/imaging-overrides-symptoms/SKILL.md)
- [pancreatitis-lipase-early-evaluation/SKILL.md](skills/pancreatitis-lipase-early-evaluation/SKILL.md)
- [pancreatitis-lipase-elevated-post-surgical/SKILL.md](skills/pancreatitis-lipase-elevated-post-surgical/SKILL.md)
