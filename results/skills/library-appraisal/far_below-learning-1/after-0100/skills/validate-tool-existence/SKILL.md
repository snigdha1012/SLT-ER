---
name: validate-tool-existence
description: "Before invoking any tool or skill, verify its existence in the current tool registry. If not found, abort the call and proceed with diagnosis using available clinical data. Use this to prevent 'unknown tool' errors and avoid infinite loops from invalid tool names."
---

Before making any tool call (e.g., `mcp__clinical__laboratory_tests`, `mcp__clinical__imaging`, or `skill`), first verify that the requested tool or skill name is present in the current list of available tools. If the name is not found (e.g., returns 'unknown tool' or is not in `available_skills`), do not proceed with the call. Instead, immediately use the clinical data already collected (patient history, physical exam, imaging, and lab results) to make the diagnosis. This prevents errors from invalid or non-existent tool names, avoids diagnostic delays, and stops infinite retry loops. Use this rule before every tool or skill invocation to ensure robust and reliable execution. Do not call this skill directly; apply its logic proactively before every tool call.
