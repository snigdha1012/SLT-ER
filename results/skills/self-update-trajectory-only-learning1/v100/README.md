# Trajectory-only self-update: Learning run 1, 250-case library

This is **v100**, retained after **250 training cases** and created after case **247** (`steps/0246`). Both diagnosis and skill updating use Qwen3-30B-A3B-Instruct-2507-FP8. Reflection receives neither evaluator correctness nor gold diagnosis.

The 12 original skill files and [manifest](manifest.json) are preserved byte-for-byte. These learned instructions have not been validated for clinical use. Version numbers are local to this learning run.

| Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: |
| 56/400 (14.00%) | 56/400 (14.00%) | 14.000% |

[Results and audits](../../../trajectory-only.md).

## Skill files

- [acknowledge-available-labs-before-halt](skills/acknowledge-available-labs-before-halt/SKILL.md)
- [acknowledge-labs-with-missing-key-tests](skills/acknowledge-labs-with-missing-key-tests/SKILL.md)
- [ensure-available-labs-acknowledged](skills/ensure-available-labs-acknowledged/SKILL.md)
- [halt-after-missing-lab-acknowledgment](skills/halt-after-missing-lab-acknowledgment/SKILL.md)
- [interpret-contrast-ct-pancreatitis](skills/interpret-contrast-ct-pancreatitis/SKILL.md)
- [interpret-non-contrast-ct-appendicitis](skills/interpret-non-contrast-ct-appendicitis/SKILL.md)
- [prevent-redundant-tool-calls-after-failure](skills/prevent-redundant-tool-calls-after-failure/SKILL.md)
- [verify-cholecystitis-sonographic-criteria](skills/verify-cholecystitis-sonographic-criteria/SKILL.md)
- [verify-ct-contrast-completeness](skills/verify-ct-contrast-completeness/SKILL.md)
- [verify-ct-scan-type-before-diagnosis](skills/verify-ct-scan-type-before-diagnosis/SKILL.md)
- [verify-imaging-finding-consistency](skills/verify-imaging-finding-consistency/SKILL.md)
- [verify-lab-acknowledgment-before-halt](skills/verify-lab-acknowledgment-before-halt/SKILL.md)
