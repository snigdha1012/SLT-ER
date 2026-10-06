# Far below: learning run 2, 100 cases

This is the exact **v35** library retained after **100 training cases**. It was created after training case **99** (zero-based record `steps/0098`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far below the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [avoid-alternative-diagnoses-with-lipase-elevation/SKILL.md](skills/avoid-alternative-diagnoses-with-lipase-elevation/SKILL.md)
- [confirm-lab-threshold/SKILL.md](skills/confirm-lab-threshold/SKILL.md)
- [diagnose-cholecystitis-on-normal-lipase/SKILL.md](skills/diagnose-cholecystitis-on-normal-lipase/SKILL.md)
- [enforce-confirmed-clinical-triggers/SKILL.md](skills/enforce-confirmed-clinical-triggers/SKILL.md)
- [interpret-appendicitis-ct/SKILL.md](skills/interpret-appendicitis-ct/SKILL.md)
- [interpret-diverticulitis-ct/SKILL.md](skills/interpret-diverticulitis-ct/SKILL.md)
- [interpret-duodenal-diverticulitis-ct/SKILL.md](skills/interpret-duodenal-diverticulitis-ct/SKILL.md)
- [post-op-ct-negative/SKILL.md](skills/post-op-ct-negative/SKILL.md)
- [prioritize-lipase-elevation/SKILL.md](skills/prioritize-lipase-elevation/SKILL.md)
- [recognize-cholecystitis-perforation-ct/SKILL.md](skills/recognize-cholecystitis-perforation-ct/SKILL.md)
- [recognize-cholecystitis-with-stones/SKILL.md](skills/recognize-cholecystitis-with-stones/SKILL.md)
- [verify-lab-test-availability/SKILL.md](skills/verify-lab-test-availability/SKILL.md)
