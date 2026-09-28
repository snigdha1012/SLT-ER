# Trajectory-only self-update: Learning run 1, 100-case library

This is **v51**, retained after **100 training cases** and created after case **99** (`steps/0098`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 42/400 (10.50%) | 40/400 (10.00%) | 10.250% |

[Results and audits](../../../trajectory-only.md).

## Skill files

- [acknowledge-missing-labs-before-diagnosis](skills/acknowledge-missing-labs-before-diagnosis/SKILL.md)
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
