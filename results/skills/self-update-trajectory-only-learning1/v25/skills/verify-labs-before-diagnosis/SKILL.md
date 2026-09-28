---
name: verify-labs-before-diagnosis
description: "After two failed attempts to order a key lab (e.g., CRP, amylase, lipase) using catalog-suggested names, explicitly acknowledge the failure and proceed with caution. Do not attempt to order the test again. Use this skill to ensure consistent error handling and avoid invalid tool calls."
---

1. After requesting key laboratory tests (e.g., CRP, amylase, lipase, WBC), if any test returns 'Not available or name not recognized', immediately check the catalog suggestions provided in the response.
2. Retry the request using the exact suggested test name (e.g., 'c reactive protein crp' for CRP, 'amylase serum' for amylase, 'lipase' for lipase).
3. If the second attempt also fails, do not make a diagnosis based on incomplete or unavailable lab results, even if imaging or clinical findings are suggestive.
4. Explicitly state: 'I have attempted to order [test name] twice with corrected names, but it remains unavailable in the system. I will proceed with caution and without relying on this test for the diagnosis.'
5. Do not call any tool to report failure if the tool is not available. Use only existing tools.
6. If critical labs are missing and imaging is ambiguous, recommend follow-up testing or consultation before confirming diagnosis.
