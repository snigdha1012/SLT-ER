# Far below: learning run 1, 50 cases

This is the exact **v28** library retained after **50 training cases**. It was created after training case **49** (zero-based record `steps/0048`).

**Qwen3-30B-A3B-Instruct-2507-FP8** performs both diagnosis and skill updates. Reflection receives the score, gold diagnosis and full trajectory, plus the fixed sentence: “The current skill library is far below the target standard.” Training engine seed: **1**. Reflection context is 64K from the first case.

The original skill files and [manifest](manifest.json) are unchanged. Version numbers are local to each learning run. These are learned experimental instructions, not validated clinical guidance.

[Checkpoint provenance](../../checkpoints.json)

## Skill files

- [abort-failing-lab-test/SKILL.md](skills/abort-failing-lab-test/SKILL.md)
- [identify-epiploic-appendagitis-ct/SKILL.md](skills/identify-epiploic-appendagitis-ct/SKILL.md)
- [prioritize-appendicitis-rlq-with-imaging/SKILL.md](skills/prioritize-appendicitis-rlq-with-imaging/SKILL.md)
- [prioritize-appendicitis-rlq/SKILL.md](skills/prioritize-appendicitis-rlq/SKILL.md)
- [prioritize-diverticulitis-with-free-air/SKILL.md](skills/prioritize-diverticulitis-with-free-air/SKILL.md)
- [prioritize-pancreatitis-post-op/SKILL.md](skills/prioritize-pancreatitis-post-op/SKILL.md)
- [recognize-pancreatitis-from-lfts-and-pancreatic-imaging/SKILL.md](skills/recognize-pancreatitis-from-lfts-and-pancreatic-imaging/SKILL.md)
- [resolve-lab-test-name-and-aliases/SKILL.md](skills/resolve-lab-test-name-and-aliases/SKILL.md)
- [resolve-lab-test-name-with-filter/SKILL.md](skills/resolve-lab-test-name-with-filter/SKILL.md)
- [resolve-lab-test-name/SKILL.md](skills/resolve-lab-test-name/SKILL.md)
- [retry-lab-test-with-aliases/SKILL.md](skills/retry-lab-test-with-aliases/SKILL.md)
- [verify-lfts-with-imaging/SKILL.md](skills/verify-lfts-with-imaging/SKILL.md)
