# Slightly above: learning run 1, 150 cases

This is the exact **v35** library retained after **150 training cases**. It was created after training case **124** (zero-based record `steps/0123`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly above the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [avoid-cholecystitis-with-normal-imaging/SKILL.md](skills/avoid-cholecystitis-with-normal-imaging/SKILL.md)
- [diagnose-appendicitis-with-appendiceal-thickening/SKILL.md](skills/diagnose-appendicitis-with-appendiceal-thickening/SKILL.md)
- [diagnose-cholecystitis-with-gallbladder-findings/SKILL.md](skills/diagnose-cholecystitis-with-gallbladder-findings/SKILL.md)
- [diagnose-cholecystitis-with-gallstones/SKILL.md](skills/diagnose-cholecystitis-with-gallstones/SKILL.md)
- [diagnose-diverticulitis-with-cecal-thickening/SKILL.md](skills/diagnose-diverticulitis-with-cecal-thickening/SKILL.md)
- [diagnose-diverticulitis-with-pelvic-abscess/SKILL.md](skills/diagnose-diverticulitis-with-pelvic-abscess/SKILL.md)
- [handle-crptest-failures/SKILL.md](skills/handle-crptest-failures/SKILL.md)
- [handle-lab-test-ambiguity/SKILL.md](skills/handle-lab-test-ambiguity/SKILL.md)
- [interpret-imaging-when-diagnostic-conflict/SKILL.md](skills/interpret-imaging-when-diagnostic-conflict/SKILL.md)
- [prioritize-pancreatitis-on-elevated-lipase/SKILL.md](skills/prioritize-pancreatitis-on-elevated-lipase/SKILL.md)
