---
name: enforce-qualified-tool-call
description: "When a clinical tool call fails with 'unknown tool', immediately retry using the exact full system-qualified name without loading additional skills. Do not attempt alternative interpretations. If still failing, verify the tool name in the system catalog and retry once more."
---

When a clinical tool call fails with 'unknown tool' or similar error, immediately retry using the exact full system-qualified name (e.g., mcp__clinical__physical_examination) without loading any additional skills. Do not proceed with alternative actions, interpretations, or diagnostic steps. If the call still fails, verify the correct tool name through the system catalog (available_skills). If the catalog shows a different name, use that. If the full qualified name still fails, retry once more. Never assume a tool is available under a different name. This ensures reliable execution and prevents diagnostic delays due to naming mismatches.
