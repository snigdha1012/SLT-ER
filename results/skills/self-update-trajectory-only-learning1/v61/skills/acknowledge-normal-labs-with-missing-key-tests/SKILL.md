---
name: acknowledge-normal-labs-with-missing-key-tests
description: "When key laboratory tests (e.g., amylase, CRP) are missing after two failed attempts, explicitly acknowledge available normal laboratory findings (e.g., WBC, CBC) in the halt message to maintain clinical transparency and support ongoing risk stratification."
---

1. After invoking a halt skill (e.g., `confirm-imaging-labs-before-diagnosis`, `enforce-halt-with-missing-labs`) due to missing key labs (e.g., amylase, CRP), check if any laboratory tests are available and normal (within reference range).
2. If available and normal, explicitly acknowledge them in the halt message using the exact format: 'Available normal findings include: [test name] [value] [unit], [test name] [value] [unit].'
3. Then state: 'However, key tests (amylase, CRP) remain unavailable. A definitive diagnosis cannot be made until these results are obtained.'
4. Do not diagnose, treat, or proceed to imaging evaluation.
5. The message must be delivered exactly as written; no paraphrasing.
6. Use this skill only when all available labs are normal; if any are abnormal, use the standard halt skill without modification.
7. This skill must be invoked after the primary halt message to ensure clinical transparency.
