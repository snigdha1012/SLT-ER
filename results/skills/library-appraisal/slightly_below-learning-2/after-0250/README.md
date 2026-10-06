# Slightly below: learning run 2, 250 cases

This is the exact **v96** library retained after **250 training cases**. It was created after training case **246** (zero-based record `steps/0245`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly below the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [appendicitis-rlq-ct-interpretation/SKILL.md](skills/appendicitis-rlq-ct-interpretation/SKILL.md)
- [cholecystitis-imaging-confirmation-required/SKILL.md](skills/cholecystitis-imaging-confirmation-required/SKILL.md)
- [cholecystitis-priority-over-pancreatitis/SKILL.md](skills/cholecystitis-priority-over-pancreatitis/SKILL.md)
- [ct-contrast-verification-for-complicated-diverticulitis/SKILL.md](skills/ct-contrast-verification-for-complicated-diverticulitis/SKILL.md)
- [ct-interpretation-tool-priority-appendicitis/SKILL.md](skills/ct-interpretation-tool-priority-appendicitis/SKILL.md)
- [diverticulitis-ct-interpretation/SKILL.md](skills/diverticulitis-ct-interpretation/SKILL.md)
- [imaging-interpretation-tool-activation/SKILL.md](skills/imaging-interpretation-tool-activation/SKILL.md)
- [imaging-location-confirmation-before-appendicitis/SKILL.md](skills/imaging-location-confirmation-before-appendicitis/SKILL.md)
- [lipase-elevation-trigger-for-pancreatitis/SKILL.md](skills/lipase-elevation-trigger-for-pancreatitis/SKILL.md)
- [pancreatitis-diagnostic-precheck/SKILL.md](skills/pancreatitis-diagnostic-precheck/SKILL.md)
- [pancreatitis-mandatory-clinical-gatekeeper/SKILL.md](skills/pancreatitis-mandatory-clinical-gatekeeper/SKILL.md)
- [tool-failure-recovery-with-internal-reasoning/SKILL.md](skills/tool-failure-recovery-with-internal-reasoning/SKILL.md)
