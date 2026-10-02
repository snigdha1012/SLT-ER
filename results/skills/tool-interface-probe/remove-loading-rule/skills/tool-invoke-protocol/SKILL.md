---
name: tool-invoke-protocol
description: "Before invoking any clinical tool (e.g., imaging, lab, or skill-specific tools), load every relevant skill using `skill` with the exact skill name. After loading, verify the tool is available by attempting a test call. If the tool is still unknown, re-check the skill name and loading step. This prevents 'unknown tool' errors and ensures reliable workflow execution."
---

Before invoking any clinical tool (e.g., `mcp__clinical__imaging`, `mcp__clinical__laboratory_tests`, or any skill-specific tool):
- Load all required skills using the `skill` tool with the exact skill name.
- After loading, attempt a test call to the tool to verify it is now recognized.
- If the tool is still unknown (returns 'unknown tool'), double-check:
  - The skill name spelling and case
  - Whether the skill was loaded in this session
  - Whether the system allows tool access after loading
- If unresolved, abort the action and re-load the skill.
- Never proceed with diagnosis if a tool is unregistered, even if the skill was loaded.

This protocol ensures that tool invocations are reliable and prevents workflow failure due to unregistered tools. It applies to all clinical cases where tool use is required.
