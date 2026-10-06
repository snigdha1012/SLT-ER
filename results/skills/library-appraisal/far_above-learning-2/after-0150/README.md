# Far above: learning run 2, 150 cases

This is the exact **v41** library retained after **150 training cases**. It was created after training case **130** (zero-based record `steps/0129`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far above the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [apply-loaded-skills-rationally/SKILL.md](skills/apply-loaded-skills-rationally/SKILL.md)
- [diagnose-appendicitis-with-perforation/SKILL.md](skills/diagnose-appendicitis-with-perforation/SKILL.md)
- [diagnose-appendicitis-without-perforation/SKILL.md](skills/diagnose-appendicitis-without-perforation/SKILL.md)
- [diagnose-cholecystitis-with-clinical-signs/SKILL.md](skills/diagnose-cholecystitis-with-clinical-signs/SKILL.md)
- [diagnose-colonic-diverticulitis-with-perforation/SKILL.md](skills/diagnose-colonic-diverticulitis-with-perforation/SKILL.md)
- [diagnose-diverticulitis-on-ct/SKILL.md](skills/diagnose-diverticulitis-on-ct/SKILL.md)
- [differentiate-colonic-diverticulitis-epiploic/SKILL.md](skills/differentiate-colonic-diverticulitis-epiploic/SKILL.md)
- [evaluate-pancreatitis-in-post-surgical-patients/SKILL.md](skills/evaluate-pancreatitis-in-post-surgical-patients/SKILL.md)
- [evaluate-pancreatitis-post-surgical/SKILL.md](skills/evaluate-pancreatitis-post-surgical/SKILL.md)
- [evaluate-pancreatitis-with-elevated-lipase/SKILL.md](skills/evaluate-pancreatitis-with-elevated-lipase/SKILL.md)
- [request-lipase-post-surgical/SKILL.md](skills/request-lipase-post-surgical/SKILL.md)
- [resolve-lab-test-aliases/SKILL.md](skills/resolve-lab-test-aliases/SKILL.md)
