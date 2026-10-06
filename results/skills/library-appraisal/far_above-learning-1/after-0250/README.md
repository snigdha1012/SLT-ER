# Far above: learning run 1, 250 cases

This is the exact **v61** library retained after **250 training cases**. It was created after training case **243** (zero-based record `steps/0242`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far above the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [confirm-appendicitis-with-imaging/SKILL.md](skills/confirm-appendicitis-with-imaging/SKILL.md)
- [confirm-gallstones-before-cholecystitis/SKILL.md](skills/confirm-gallstones-before-cholecystitis/SKILL.md)
- [diagnose-cecal-diverticulitis/SKILL.md](skills/diagnose-cecal-diverticulitis/SKILL.md)
- [diagnose-cholecystitis-with-imaging/SKILL.md](skills/diagnose-cholecystitis-with-imaging/SKILL.md)
- [diagnose-diverticulitis-with-abscess/SKILL.md](skills/diagnose-diverticulitis-with-abscess/SKILL.md)
- [diagnose-diverticulitis-with-perforation/SKILL.md](skills/diagnose-diverticulitis-with-perforation/SKILL.md)
- [differentiate-epiploic-appendagitis-from-diverticulitis/SKILL.md](skills/differentiate-epiploic-appendagitis-from-diverticulitis/SKILL.md)
- [prioritize-appendicitis-with-clinical-suspicion/SKILL.md](skills/prioritize-appendicitis-with-clinical-suspicion/SKILL.md)
- [prioritize-cholecystitis-with-systemic-signs/SKILL.md](skills/prioritize-cholecystitis-with-systemic-signs/SKILL.md)
- [prioritize-pancreatitis-with-elevated-lipase/SKILL.md](skills/prioritize-pancreatitis-with-elevated-lipase/SKILL.md)
- [require-cholecystitis-imaging-features/SKILL.md](skills/require-cholecystitis-imaging-features/SKILL.md)
- [validate-lab-threshold/SKILL.md](skills/validate-lab-threshold/SKILL.md)
