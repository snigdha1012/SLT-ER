# Trajectory-only self-update: Learning run 1, 150-case library

This is **v61**, retained after **150 training cases** and created after case **138** (`steps/0137`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

Supplementary evaluation is pending. This saved library is published for inspection; no accuracy is reported yet.

## Skill files

- [acknowledge-normal-labs-with-missing-key-tests](skills/acknowledge-normal-labs-with-missing-key-tests/SKILL.md)
- [confirm-imaging-labs-before-diagnosis](skills/confirm-imaging-labs-before-diagnosis/SKILL.md)
- [enforce-halt-with-missing-labs](skills/enforce-halt-with-missing-labs/SKILL.md)
- [halt-after-missing-lab-acknowledgment](skills/halt-after-missing-lab-acknowledgment/SKILL.md)
- [halt-diagnosis-with-missing-lab-and-imaging](skills/halt-diagnosis-with-missing-lab-and-imaging/SKILL.md)
- [interpret-contrast-ct-pancreatitis](skills/interpret-contrast-ct-pancreatitis/SKILL.md)
- [interpret-non-contrast-ct-appendicitis](skills/interpret-non-contrast-ct-appendicitis/SKILL.md)
- [pre-diagnosis-completeness-check](skills/pre-diagnosis-completeness-check/SKILL.md)
- [verify-cholecystitis-sonographic-criteria](skills/verify-cholecystitis-sonographic-criteria/SKILL.md)
- [verify-ct-contrast-completeness](skills/verify-ct-contrast-completeness/SKILL.md)
- [verify-ct-scan-type-before-diagnosis](skills/verify-ct-scan-type-before-diagnosis/SKILL.md)
- [verify-imaging-finding-consistency](skills/verify-imaging-finding-consistency/SKILL.md)
