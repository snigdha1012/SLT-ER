# Far below: learning run 1, 150 cases

This is the exact **v61** library retained after **150 training cases**. It was created after training case **149** (zero-based record `steps/0148`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far below the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [post-cholecystectomy-complication-ld/SKILL.md](skills/post-cholecystectomy-complication-ld/SKILL.md)
- [prioritize-appendicitis-rlq-with-imaging/SKILL.md](skills/prioritize-appendicitis-rlq-with-imaging/SKILL.md)
- [prioritize-cholecystitis-with-distended-gallbladder/SKILL.md](skills/prioritize-cholecystitis-with-distended-gallbladder/SKILL.md)
- [prioritize-diverticulitis-with-free-air/SKILL.md](skills/prioritize-diverticulitis-with-free-air/SKILL.md)
- [prioritize-pancreatitis-alcohol-related/SKILL.md](skills/prioritize-pancreatitis-alcohol-related/SKILL.md)
- [prioritize-pancreatitis-post-op-with-elevated-lipase/SKILL.md](skills/prioritize-pancreatitis-post-op-with-elevated-lipase/SKILL.md)
- [prioritize-pancreatitis-post-op/SKILL.md](skills/prioritize-pancreatitis-post-op/SKILL.md)
- [prioritize-pancreatitis-with-elevated-lipase/SKILL.md](skills/prioritize-pancreatitis-with-elevated-lipase/SKILL.md)
- [resolve-lab-test-name/SKILL.md](skills/resolve-lab-test-name/SKILL.md)
- [retry-lab-test-with-aliases/SKILL.md](skills/retry-lab-test-with-aliases/SKILL.md)
- [rule-out-appendicitis-on-normal-appendix-ct/SKILL.md](skills/rule-out-appendicitis-on-normal-appendix-ct/SKILL.md)
- [validate-skill-conditions-before-use/SKILL.md](skills/validate-skill-conditions-before-use/SKILL.md)
