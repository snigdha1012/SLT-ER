---
name: ensure-tool-loading-protocol
description: "Before calling any clinical tool (including physical_examination, laboratory_tests, imaging, and diagnostic tools), always load its corresponding skill first using the 'skill' tool. Never call a tool directly without prior loading. If a tool call returns an 'unknown tool' error, immediately reload the skill, confirm it is loaded, then retry the tool call. Do not delay or skip the retry."
---

Before calling any clinical tool—whether for data collection (e.g., physical_examination, laboratory_tests, imaging) or diagnosis (e.g., confirm-appendicitis-with-imaging)—always use the `skill` tool to load the relevant skill first. Do not call the tool directly. This applies universally: load the skill before any tool call, regardless of the tool's purpose.

If a tool call returns an 'unknown tool' error, the agent must:
1. Immediately reload the corresponding skill using the `skill` tool.
2. Wait for confirmation that the skill has loaded.
3. Then retry the diagnosis tool call immediately.

This protocol prevents operational failures and ensures robustness in all phases of clinical evaluation. Never assume a tool is available after a prior failure or prior call. Always verify the skill is loaded before the next tool call. This rule applies to all clinical tools in the system. If the tool remains 'unknown' after reloading, the system may have a deeper issue, but the agent must not stop retrying after the first successful reload.
