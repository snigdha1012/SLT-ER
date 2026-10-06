# Slightly below: learning run 1, 150 cases

This is the exact **v58** library retained after **150 training cases**. It was created after training case **148** (zero-based record `steps/0147`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is slightly below the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [check-skill-applicability/SKILL.md](skills/check-skill-applicability/SKILL.md)
- [diagnose-appendicitis-ct/SKILL.md](skills/diagnose-appendicitis-ct/SKILL.md)
- [diagnose-cholecystitis-early-imaging/SKILL.md](skills/diagnose-cholecystitis-early-imaging/SKILL.md)
- [diagnose-cholecystitis-early/SKILL.md](skills/diagnose-cholecystitis-early/SKILL.md)
- [diagnose-cholecystitis-imaging-labs-contraindication/SKILL.md](skills/diagnose-cholecystitis-imaging-labs-contraindication/SKILL.md)
- [diagnose-diverticulitis-colonic/SKILL.md](skills/diagnose-diverticulitis-colonic/SKILL.md)
- [diagnose-pancreatitis-labs-priority/SKILL.md](skills/diagnose-pancreatitis-labs-priority/SKILL.md)
- [diagnose-sbp-cirrhosis/SKILL.md](skills/diagnose-sbp-cirrhosis/SKILL.md)
- [enforce-action-invocation-syntax/SKILL.md](skills/enforce-action-invocation-syntax/SKILL.md)
- [improve-crp-test-robustness/SKILL.md](skills/improve-crp-test-robustness/SKILL.md)
- [prevent-diverticulitis-colonic-misuse/SKILL.md](skills/prevent-diverticulitis-colonic-misuse/SKILL.md)
- [prioritize-diverticulitis-when-abdominal-pain/SKILL.md](skills/prioritize-diverticulitis-when-abdominal-pain/SKILL.md)
