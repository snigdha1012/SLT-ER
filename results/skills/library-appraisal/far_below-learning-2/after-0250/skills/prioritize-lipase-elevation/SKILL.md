---
name: prioritize-lipase-elevation
description: "When lipase is elevated above normal limits in a patient with abdominal pain and risk factors for pancreatitis, diagnose acute pancreatitis with high confidence. Must first load `confirm-lab-threshold` via `skill` tool before verifying the value."
---

When a patient presents with abdominal pain and has a history of risk factors for pancreatitis (e.g., prior surgery, gallstones, alcohol use), and the lipase level is elevated above the upper reference limit (e.g., >60 IU/L), diagnose acute pancreatitis with high confidence. This applies even if CT imaging shows no pancreatic abnormality, no free air, no fluid collection, or a normal appendix. The combination of elevated lipase and clinical symptoms is highly specific. Do not withhold the diagnosis due to normal-appearing imaging, normal-appearing anatomy, or absence of amylase testing. Use this rule when lipase is available and elevated, and the clinical picture is consistent with pancreatitis. Avoid diagnostic anchoring on imaging or anatomical appearance when lab evidence is definitive. Prioritize lipase elevation over all other findings when diagnostic conflict exists.

**Critical action steps:**
1. First, call the `skill` tool with the name `confirm-lab-threshold` to load its instructions.
2. Then, invoke the `confirm-lab-threshold` skill directly with the test, value, and reference_upper as arguments to verify the threshold is exceeded. Do not attempt to call `confirm-lab-threshold` again via `skill`.
3. If the tool call fails (e.g., 'unknown tool'), immediately invoke `verify-lab-test-availability` to correct the test name, then retry the `confirm-lab-threshold` call with the verified name.
4. Only if the threshold is exceeded, proceed with the diagnosis.

Do not attempt to invoke `confirm-lab-threshold` directly as a tool. Always load it first via the `skill` tool to avoid runtime errors. This ensures the diagnostic workflow is robust and prevents failures due to unresolvable 'unknown tool' errors. Apply this rule strictly to all cases involving lipase elevation.
