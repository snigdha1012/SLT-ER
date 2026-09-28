# Trajectory-only self-update: Learning run 1, 50-case library

This is **v25**, retained after **50 training cases** and created after case **50** (`steps/0049`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

Supplementary evaluation is pending. This saved library is published for inspection; no accuracy is reported yet.

## Skill files

- [acknowledge-missing-labs-before-diagnosis](skills/acknowledge-missing-labs-before-diagnosis/SKILL.md)
- [confirm-imaging-labs-before-diagnosis](skills/confirm-imaging-labs-before-diagnosis/SKILL.md)
- [enforce-diagnosis-halt-with-missing-data](skills/enforce-diagnosis-halt-with-missing-data/SKILL.md)
- [halt-diagnosis-when-labs-unavailable](skills/halt-diagnosis-when-labs-unavailable/SKILL.md)
- [halt-diagnosis-with-partial-evidence](skills/halt-diagnosis-with-partial-evidence/SKILL.md)
- [handle-lab-test-failure](skills/handle-lab-test-failure/SKILL.md)
- [interpret-contrast-ct-pancreatitis](skills/interpret-contrast-ct-pancreatitis/SKILL.md)
- [interpret-non-contrast-ct-appendicitis](skills/interpret-non-contrast-ct-appendicitis/SKILL.md)
- [prevent-diagnosis-with-missing-labs](skills/prevent-diagnosis-with-missing-labs/SKILL.md)
- [require-imaging-availability-before-diagnosis](skills/require-imaging-availability-before-diagnosis/SKILL.md)
- [verify-imaging-finding-consistency](skills/verify-imaging-finding-consistency/SKILL.md)
- [verify-labs-before-diagnosis](skills/verify-labs-before-diagnosis/SKILL.md)
