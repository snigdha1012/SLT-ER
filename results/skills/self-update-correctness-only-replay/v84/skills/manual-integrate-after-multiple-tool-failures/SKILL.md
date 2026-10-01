---
name: manual-integrate-after-multiple-tool-failures
description: "When multiple integration tools fail simultaneously, manually verify clinical, lab, and imaging criteria and directly state the diagnosis and treatment if all criteria are met. Prevents diagnostic paralysis after cascading tool failures."
---

When two or more integration-related tools (e.g., integrate-clinical-evidence, ensure-diagnostic-integrity-after-tool-failure) return 'unknown tool' errors in sequence, manually verify all key diagnostic criteria using available data:
- Clinical: migratory abdominal pain, RLQ tenderness, anorexia, fever
- Physical exam: RLQ tenderness without guarding or rebound
- Lab: WBC >11 K/uL, neutrophilia (>70%)
- Imaging: appendix diameter ≥9 mm, fat stranding, wall discontinuity, fluid collection

Explicitly confirm that all criteria are satisfied. If so, directly state the diagnosis and treatment without further tool calls. Do not abandon the diagnosis path. This ensures diagnostic continuity and prevents paralysis when multiple tools are unavailable. Apply this skill after a chain of tool failures, before finalizing the response.
