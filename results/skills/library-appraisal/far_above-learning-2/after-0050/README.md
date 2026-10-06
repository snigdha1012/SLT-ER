# Far above: learning run 2, 50 cases

This is the exact **v16** library retained after **50 training cases**. It was created after training case **48** (zero-based record `steps/0047`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far above the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [diagnose-appendicitis-with-perforation/SKILL.md](skills/diagnose-appendicitis-with-perforation/SKILL.md)
- [diagnose-cholecystitis-with-clinical-signs/SKILL.md](skills/diagnose-cholecystitis-with-clinical-signs/SKILL.md)
- [diagnose-colonic-diverticulitis-with-perforation/SKILL.md](skills/diagnose-colonic-diverticulitis-with-perforation/SKILL.md)
- [diagnose-diverticulitis-on-ct/SKILL.md](skills/diagnose-diverticulitis-on-ct/SKILL.md)
- [differentiate-colonic-diverticulitis-epiploic/SKILL.md](skills/differentiate-colonic-diverticulitis-epiploic/SKILL.md)
- [evaluate-pancreatitis-post-surgical/SKILL.md](skills/evaluate-pancreatitis-post-surgical/SKILL.md)
- [prioritize-pancreatitis-with-high-lipase/SKILL.md](skills/prioritize-pancreatitis-with-high-lipase/SKILL.md)
