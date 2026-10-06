# Far below: learning run 2, 50 cases

This is the exact **v18** library retained after **50 training cases**. It was created after training case **49** (zero-based record `steps/0048`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far below the target standard.” Training engine seed: **2**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [interpret-appendicitis-ct/SKILL.md](skills/interpret-appendicitis-ct/SKILL.md)
- [interpret-diverticulitis-ct/SKILL.md](skills/interpret-diverticulitis-ct/SKILL.md)
- [interpret-duodenal-diverticulitis-ct/SKILL.md](skills/interpret-duodenal-diverticulitis-ct/SKILL.md)
- [post-op-ct-negative/SKILL.md](skills/post-op-ct-negative/SKILL.md)
- [prioritize-lipase-elevation/SKILL.md](skills/prioritize-lipase-elevation/SKILL.md)
- [prioritize-lipase-over-imaging/SKILL.md](skills/prioritize-lipase-over-imaging/SKILL.md)
- [recognize-cholecystitis-with-stones/SKILL.md](skills/recognize-cholecystitis-with-stones/SKILL.md)
- [request-bilirubin-with-transaminitis/SKILL.md](skills/request-bilirubin-with-transaminitis/SKILL.md)
- [use-clinical-tools-directly/SKILL.md](skills/use-clinical-tools-directly/SKILL.md)
