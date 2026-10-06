# Slightly below: learning run 2, 50 cases

This is the exact **v15** library retained after **50 training cases**. It was created after training case **48** (zero-based record `steps/0047`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly below the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [cholecystitis-imaging-confirmation/SKILL.md](skills/cholecystitis-imaging-confirmation/SKILL.md)
- [cholecystitis-with-pericholecystic-fluid/SKILL.md](skills/cholecystitis-with-pericholecystic-fluid/SKILL.md)
- [ct-contrast-verification-for-leak/SKILL.md](skills/ct-contrast-verification-for-leak/SKILL.md)
- [diverticulitis-ct-interpretation/SKILL.md](skills/diverticulitis-ct-interpretation/SKILL.md)
- [imaging-interpretation-verification/SKILL.md](skills/imaging-interpretation-verification/SKILL.md)
- [lab-test-name-correctness/SKILL.md](skills/lab-test-name-correctness/SKILL.md)
- [pancreatitis-lipase-interpretation/SKILL.md](skills/pancreatitis-lipase-interpretation/SKILL.md)
