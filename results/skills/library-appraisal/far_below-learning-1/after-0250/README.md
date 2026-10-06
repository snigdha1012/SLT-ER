# Far below: learning run 1, 250 cases

This is the exact **v95** library retained after **250 training cases**. It was created after training case **248** (zero-based record `steps/0247`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far below the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [avoid-redundant-imaging-after-result/SKILL.md](skills/avoid-redundant-imaging-after-result/SKILL.md)
- [enforce-rule-out-first/SKILL.md](skills/enforce-rule-out-first/SKILL.md)
- [post-cholecystectomy-complication-ld/SKILL.md](skills/post-cholecystectomy-complication-ld/SKILL.md)
- [prioritize-appendicitis-when-appendix-abnormal/SKILL.md](skills/prioritize-appendicitis-when-appendix-abnormal/SKILL.md)
- [prioritize-cholecystitis-with-cholelithiasis/SKILL.md](skills/prioritize-cholecystitis-with-cholelithiasis/SKILL.md)
- [prioritize-cholecystitis-with-distended-gallbladder/SKILL.md](skills/prioritize-cholecystitis-with-distended-gallbladder/SKILL.md)
- [prioritize-diverticulitis-with-abscess-and-wall-thickening/SKILL.md](skills/prioritize-diverticulitis-with-abscess-and-wall-thickening/SKILL.md)
- [prioritize-pancreatitis-alcohol-related/SKILL.md](skills/prioritize-pancreatitis-alcohol-related/SKILL.md)
- [prioritize-pancreatitis-post-op-with-elevated-lipase/SKILL.md](skills/prioritize-pancreatitis-post-op-with-elevated-lipase/SKILL.md)
- [resolve-pancreatitis-cholecystitis-conflict/SKILL.md](skills/resolve-pancreatitis-cholecystitis-conflict/SKILL.md)
- [retry-lab-test-with-aliases/SKILL.md](skills/retry-lab-test-with-aliases/SKILL.md)
- [rule-out-appendicitis-on-normal-appendix-ct/SKILL.md](skills/rule-out-appendicitis-on-normal-appendix-ct/SKILL.md)
