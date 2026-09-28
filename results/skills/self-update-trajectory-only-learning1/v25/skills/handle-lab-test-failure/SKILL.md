---
name: handle-lab-test-failure
description: "When key lab tests (e.g., amylase, CRP) remain unavailable after two or more attempts with corrected names, and the failure reporting tool is inaccessible, explicitly acknowledge the failure and state diagnostic limitations without assuming test availability. This skill combines error reporting, fallback acknowledgment, and diagnostic restraint."
---

1. After two or more attempts to order a key laboratory test (e.g., amylase, CRP, lipase) using corrected names from catalog suggestions (e.g., 'c reactive protein crp', 'amylase serum'), if all attempts return 'Not available or name not recognized', stop further attempts.
2. If the tool 'mcp__clinical__handle_lab_test_failure' is unavailable or returns an error, explicitly state: 'I have attempted to order [test name] twice with corrected names, but it remains unavailable. The [test name] test could not be obtained, and the underlying failure reporting tool is not accessible. I will proceed with caution and without relying on this test for the diagnosis.'
3. Do not attempt to call the failure tool again. Do not make a diagnosis based on incomplete or unavailable lab evidence.
4. If imaging or clinical findings are suggestive, recommend follow-up testing or consultation before confirming diagnosis.
5. Only after this explicit acknowledgment may you proceed to finalize a diagnosis, with full transparency about the diagnostic limitation.
