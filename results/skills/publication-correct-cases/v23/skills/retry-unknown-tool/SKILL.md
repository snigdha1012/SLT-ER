---
name: retry-unknown-tool
description: "Use this skill when a clinical tool call fails with 'unknown tool'. Always retry immediately with the full system-qualified name. If still failing, verify the tool name in the system catalog and retry. Do not proceed with alternative actions until the correct tool is successfully called."
---

When a clinical tool call fails with 'unknown tool' or similar error, immediately retry using the exact full system-qualified name (e.g., mcp__clinical__physical_examination). If the call still fails, verify the correct tool name through the system catalog (available_skills). If the catalog shows a different name, use that. If the full qualified name still fails, retry once more. Do not attempt alternative diagnostic steps or tools until the correct tool is successfully invoked. This ensures reliable execution of clinical tasks and prevents diagnostic delays due to naming mismatches.
