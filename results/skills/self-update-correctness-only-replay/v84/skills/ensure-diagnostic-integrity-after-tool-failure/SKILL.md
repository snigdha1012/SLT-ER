---
name: ensure-diagnostic-integrity-after-tool-failure
description: "When diagnostic tools fail to load (return 'unknown tool'), manually verify key criteria using clinical, lab, and imaging data. Then explicitly re-apply 'integrate-clinical-evidence' to confirm full alignment before finalizing diagnosis. Prevents diagnostic paralysis when tools are unavailable."
---

When any diagnostic tool (e.g., diagnose-appendicitis, diagnose-cholecystitis) returns an 'unknown tool' error, do not retry. Instead, immediately:
- Verify clinical presentation (e.g., RUQ pain, positive Murphy's sign).
- Confirm lab findings: WBC >11 K/uL, neutrophilia (>70%), elevated LFTs (ALT/AST >40 U/L, bilirubin >1.5 mg/dL).
- Check imaging: gallstones, gallbladder wall thickening, pericholecystic fluid.
- If all key criteria are met, directly state the diagnosis and proceed to treatment.
- If any criterion is unmet, re-apply 'integrate-clinical-evidence' to reassess.

Crucially, after manual verification, explicitly re-apply 'integrate-clinical-evidence' to ensure full diagnostic integration. This step prevents premature conclusions and ensures robustness when tools fail. Do not proceed to treatment without this final integration step.
