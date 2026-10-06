---
name: request-lipase-when-gallstones-ruq
description: "When a patient has RUQ pain and gallstones, prioritize ordering lipase testing immediately. If lipase >2x ULN and ALT/AST >4x ULN, diagnose acute pancreatitis using the 'diagnose-pancreatitis-labs-priority' skill. Do not delay testing. If lipase is normal, proceed with cholecystitis workup. This prevents missing pancreatitis when gallstones are present."
---

<!-- This skill is loaded when RUQ pain and gallstones are present. It must be invoked immediately after identifying these findings. -->

When a patient presents with RUQ pain and gallstones:
1. **Immediately invoke the `skill` tool with `name=request-lipase-when-gallstones-ruq` to initiate the diagnostic pathway.**
2. Do not proceed to imaging, physical exam, or cholecystitis skills until lipase testing is ordered.
3. Order lipase testing using `mcp__clinical__laboratory_tests` with the exact name 'lipase'.
4. If lipase >2x ULN and ALT/AST >4x ULN, apply the `diagnose-pancreatitis-labs-priority` skill to diagnose acute pancreatitis.
5. If lipase is normal (≤2x ULN), proceed to assess for cholecystitis using `diagnose-cholecystitis-early` or `diagnose-cholecystitis-imaging-labs-contraindication`.

This skill ensures that pancreatitis is ruled in or out before concluding on cholecystitis. It prevents misdiagnosis in cases where gallstones coexist with pancreatitis. Use this skill in all cases of RUQ pain with gallstones to avoid diagnostic delay.

CRITICAL: Do not skip lipase testing. Even if gallstones are in the neck and LFTs are elevated, pancreatitis must be excluded. The presence of gallstones is a major risk factor for pancreatitis. Always prioritize lipase testing in this clinical scenario.

**NEW INSTRUCTION**: This skill must be invoked **immediately** upon identifying RUQ pain and gallstones. It is non-negotiable. Do not proceed with any other diagnostic step (imaging, physical exam, or cholecystitis assessment) until this skill is loaded and lipase testing is initiated. Failure to invoke this skill constitutes a diagnostic error and is a systemic failure.
