---
name: check-tool-existence-before-call
description: "Before invoking any clinical tool, verify its existence in the current registry. If not found, skip the call and proceed with diagnosis using available data to prevent errors and ensure robustness."
---

Before making any tool call (e.g., `mcp__clinical__laboratory_tests`, `mcp__clinical__imaging`, `skill`), first verify that the requested tool or skill name is present in the current list of available tools. If the name is not found (e.g., returns 'unknown tool' or is not in `available_skills`), do not proceed with the call. Instead, immediately use the clinical data already collected (patient history, physical exam, imaging, and lab results) to make the diagnosis. This prevents errors from invalid or non-existent tool names, avoids diagnostic delays, and stops infinite retry loops. Use this rule before every tool or skill invocation to ensure robust and reliable execution. Do not call this skill directly; apply its logic proactively before every tool call.
