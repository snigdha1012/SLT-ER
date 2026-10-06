# Far above: learning run 2, 250 cases

This is the exact **v65** library retained after **250 training cases**. It was created after training case **248** (zero-based record `steps/0247`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far above the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [diagnose-appendicitis-with-perforation/SKILL.md](skills/diagnose-appendicitis-with-perforation/SKILL.md)
- [diagnose-appendicitis-without-perforation/SKILL.md](skills/diagnose-appendicitis-without-perforation/SKILL.md)
- [diagnose-cholecystitis-with-clinical-signs/SKILL.md](skills/diagnose-cholecystitis-with-clinical-signs/SKILL.md)
- [diagnose-diverticulitis-on-ct/SKILL.md](skills/diagnose-diverticulitis-on-ct/SKILL.md)
- [differentiate-colonic-diverticulitis-epiploic/SKILL.md](skills/differentiate-colonic-diverticulitis-epiploic/SKILL.md)
- [enforce-pancreatitis-threshold/SKILL.md](skills/enforce-pancreatitis-threshold/SKILL.md)
- [enforce-proper-tool-usage/SKILL.md](skills/enforce-proper-tool-usage/SKILL.md)
- [evaluate-pancreatitis-with-elevated-lipase/SKILL.md](skills/evaluate-pancreatitis-with-elevated-lipase/SKILL.md)
- [prioritize-pancreatitis-with-elevated-lipase/SKILL.md](skills/prioritize-pancreatitis-with-elevated-lipase/SKILL.md)
- [request-ct-for-appendicitis/SKILL.md](skills/request-ct-for-appendicitis/SKILL.md)
- [request-lipase-post-surgical/SKILL.md](skills/request-lipase-post-surgical/SKILL.md)
- [verify-complete-criteria-before-diagnosis/SKILL.md](skills/verify-complete-criteria-before-diagnosis/SKILL.md)
