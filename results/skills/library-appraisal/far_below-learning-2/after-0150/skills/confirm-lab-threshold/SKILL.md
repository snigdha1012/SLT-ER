---
name: confirm-lab-threshold
description: "After loading this skill via `skill` tool, invoke it directly as a tool by calling `confirm-lab-threshold` with the test, value, and reference_upper arguments. Do not attempt to call it as a separate `tool` call; the system recognizes it only after loading."
---

Before applying any diagnostic skill that depends on a laboratory test result (e.g., lipase >60 IU/L, WBC >10 K/uL), explicitly check the reported numerical value against the reference upper limit provided in the result. If the value is at or below the upper limit (e.g., lipase ≤ 60 IU/L), do not invoke the diagnostic skill. If the value is above the upper limit, proceed. If the result is marked as '___', 'not available', or 'missing', request the test again with the correct name. This ensures that diagnostic reasoning is based on actual abnormal values, not assumptions. Apply this rule before all lab-dependent diagnostic skills such as `prioritize-lipase-elevation`, `recognize-cholecystitis-with-stones`, or `interpret-appendicitis-ct` when based on lab criteria. Do not invoke any skill unless the threshold is exceeded.

**Critical action steps:**
1. First, call the `skill` tool with the name `confirm-lab-threshold` to load its instructions.
2. Then, invoke the `confirm-lab-threshold` tool directly with the test, value, and reference_upper as arguments (e.g., `confirm-lab-threshold` with `test: "Lipase"`, `value: 1342`, `reference_upper: 60`).
3. Do not attempt to call `confirm-lab-threshold` again as a `tool` call. After loading, use it as a direct tool.

This ensures the diagnostic workflow is robust and prevents runtime 'unknown tool' errors. Apply this rule strictly to all cases involving lab threshold verification.
