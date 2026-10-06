# Slightly below: learning run 1, 50 cases

This is the exact **v31** library retained after **50 training cases**. It was created after training case **50** (zero-based record `steps/0049`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly below the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [check-skill-applicability/SKILL.md](skills/check-skill-applicability/SKILL.md)
- [diagnose-appendicitis-ct/SKILL.md](skills/diagnose-appendicitis-ct/SKILL.md)
- [diagnose-cholecystitis-early-imaging/SKILL.md](skills/diagnose-cholecystitis-early-imaging/SKILL.md)
- [diagnose-cholecystitis-early/SKILL.md](skills/diagnose-cholecystitis-early/SKILL.md)
- [diagnose-diverticulitis-upper-gi/SKILL.md](skills/diagnose-diverticulitis-upper-gi/SKILL.md)
- [diagnose-epiploic-appendagitis-imaging/SKILL.md](skills/diagnose-epiploic-appendagitis-imaging/SKILL.md)
- [diagnose-pancreatitis-labs-priority/SKILL.md](skills/diagnose-pancreatitis-labs-priority/SKILL.md)
- [diagnose-pancreatitis-labs/SKILL.md](skills/diagnose-pancreatitis-labs/SKILL.md)
- [diagnose-sbp-cirrhosis/SKILL.md](skills/diagnose-sbp-cirrhosis/SKILL.md)
- [enforce-lab-test-availability/SKILL.md](skills/enforce-lab-test-availability/SKILL.md)
- [prevent-diverticulitis-colonic-misuse/SKILL.md](skills/prevent-diverticulitis-colonic-misuse/SKILL.md)
