# Slightly below: learning run 2, 150 cases

This is the exact **v54** library retained after **150 training cases**. It was created after training case **146** (zero-based record `steps/0145`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly below the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [appendicitis-rlq-ct-interpretation/SKILL.md](skills/appendicitis-rlq-ct-interpretation/SKILL.md)
- [cholecystitis-clinical-confirmation-when-imaging-unavailable/SKILL.md](skills/cholecystitis-clinical-confirmation-when-imaging-unavailable/SKILL.md)
- [cholecystitis-imaging-confirmation/SKILL.md](skills/cholecystitis-imaging-confirmation/SKILL.md)
- [ct-contrast-verification-after-noncontrast-perforation/SKILL.md](skills/ct-contrast-verification-after-noncontrast-perforation/SKILL.md)
- [ct-contrast-verification-for-complicated-diverticulitis/SKILL.md](skills/ct-contrast-verification-for-complicated-diverticulitis/SKILL.md)
- [ct-contrast-verification-for-leak/SKILL.md](skills/ct-contrast-verification-for-leak/SKILL.md)
- [diverticulitis-ct-interpretation/SKILL.md](skills/diverticulitis-ct-interpretation/SKILL.md)
- [imaging-unavailability-escalation/SKILL.md](skills/imaging-unavailability-escalation/SKILL.md)
- [lab-test-name-correctness/SKILL.md](skills/lab-test-name-correctness/SKILL.md)
- [lipase-elevation-trigger-for-pancreatitis/SKILL.md](skills/lipase-elevation-trigger-for-pancreatitis/SKILL.md)
- [pancreatitis-lipase-interpretation-enhanced/SKILL.md](skills/pancreatitis-lipase-interpretation-enhanced/SKILL.md)
- [pancreatitis-over-cholecystitis-when-lipase-elevated/SKILL.md](skills/pancreatitis-over-cholecystitis-when-lipase-elevated/SKILL.md)
