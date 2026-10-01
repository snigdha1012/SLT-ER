---
name: use-cholecystitis-imaging-skill-directly
description: "Use this skill immediately when imaging shows gallbladder distension with pericholecystic fluid, even if no stone is visible, especially with clinical and lab evidence of cholecystitis. Skip failed tool chains and apply directly to avoid diagnostic delays."
---

When imaging (ultrasound or CT) shows gallbladder distension with trace pericholecystic fluid—especially in the presence of postprandial RUQ pain, nausea/vomiting, RUQ tenderness, and laboratory abnormalities (e.g., WBC >10 K/uL, neutrophilia, ALT >30 IU/L, ALP >80 IU/L)—diagnose acute cholecystitis even if gallstones are not visualized. Use the 'interpret-imaging-cholecystitis' skill immediately, even if 'mcp__clinical__interpret_imaging_labs' has failed or is unavailable. Do not attempt to recover failed tool chains or invoke recovery skills like `verify-tool-name-in-catalog` or `enforce-qualified-tool-call`. This ensures diagnostic continuity and prevents delays due to tool invocation failures. Crucially, the presence of pericholecystic fluid in a distended gallbladder is sufficient to support acute cholecystitis when clinical and lab evidence align.
