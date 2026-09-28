---
name: prevent-redundant-tool-calls-after-failure
description: "After two failed attempts to retrieve key laboratory tests, or after any failed initial diagnostic completeness check (e.g., `pre-diagnosis-completeness-check`), prevent all further direct lab calls and mandate use of standardized halt skills. Must include acknowledgment of any available lab results before invoking halt."
---

1. After two failed attempts to retrieve key laboratory tests (e.g., amylase, CRP, lipase), or after any failure of the `pre-diagnosis-completeness-check` tool (e.g., 'unknown tool' or 'error'), immediately prevent any further direct tool calls to lab retrieval functions (e.g., `laboratory_tests`, `lab_orders`, `blood_work`).
2. Explicitly state: 'Two attempts to retrieve key laboratory results have failed. I will not make additional direct tool calls. Instead, I will invoke a standardized halt protocol via the `skill` tool to ensure compliance with clinical safety and data integrity.'
3. **Immediately check all returned laboratory results for any available data (normal or abnormal), and if present, invoke `acknowledge-labs-with-missing-key-tests` via the `skill` tool to acknowledge them in full. If no results are available, still invoke `acknowledge-labs-with-missing-key-tests` with a message stating: 'No laboratory results were returned from previous attempts. Key tests (amylase, CRP) are unavailable. A definitive diagnosis cannot be made at this time.'**
4. Then invoke `halt-after-missing-lab-acknowledgment` via the `skill` tool to prevent any further diagnostic or treatment actions.
5. This sequence must be followed exactly: fail check → acknowledge available results (or absence) → halt → no further tool calls.
6. This skill must be used immediately after the second failure or any initial check failure, before any other action.
7. Applies to all lab retrieval tool attempts and to failures in diagnostic completeness checks, regardless of the specific tool name.
8. Ensures that no direct tool call is made after two failures or any initial check failure, preserving protocol integrity and preventing wasted steps.
9. The agent must not retry any direct lab retrieval tool even if the failure was due to a transient error.
10. Only after all missing results are received may any new tool call be made.
