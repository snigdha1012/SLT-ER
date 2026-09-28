---
name: pre-diagnosis-completeness-check
description: "Before initiating diagnostic reasoning, verify all key lab and imaging data are available. If any are missing after two failed attempts, invoke diagnostic restraint via the `skill` tool only, not direct calls."
---

1. Before initiating any diagnostic reasoning, perform a comprehensive check of all requested diagnostic data.
2. For laboratory tests, confirm that all key markers (e.g., amylase, CRP, lipase, WBC, CBC, metabolic panel) are present and not marked 'Not available' or 'Not recognized'.
3. For imaging, verify that the report explicitly states that IV contrast was administered and includes both pre- and post-contrast findings. If the report states 'without contrast' or 'non-contrast scan', immediately halt diagnostic progress.
4. If any critical data are missing or status is 'Not available', immediately invoke `confirm-imaging-labs-before-diagnosis` to deliver the verbatim halt message.
5. This skill must be used before any other diagnostic, imaging, or lab-related action.
6. **Crucially: After two failed attempts to order a key test, immediately invoke `confirm-imaging-labs-before-diagnosis` via the `skill` tool. Do not attempt to call the skill directly or use any other tool to enforce the halt.**
7. The halt message must be delivered exactly as written: 'I have acknowledged that key laboratory tests (amylase and CRP) are unavailable. A definitive diagnosis cannot be made at this time. I am waiting for the results of these tests before finalizing any diagnosis.'
8. Only after all key data are confirmed available and reviewed may diagnostic reasoning proceed.
9. If a tool call fails, do not retry the direct call. Instead, load the appropriate skill using the `skill` tool and invoke it directly.
