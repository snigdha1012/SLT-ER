---
name: use-clinical-tools-directly
description: "After confirming tool availability in the system's catalog, call clinical tools (e.g., mcp__clinical__imaging, mcp__clinical__laboratory_tests) directly by their exact canonical name. Do not use placeholder or generic names, and do not invoke a separate verification step unless the tool is not listed. Ensure the tool name matches exactly as provided in the available tools list."
---

When a clinical task is proposed, first access the system's catalog of available tools. Confirm that the required tool (e.g., mcp__clinical__imaging) exists in the list. If it does, call it directly with its exact canonical name. Do not use placeholder or generic tools such as 'verify-tool-availability' unless explicitly listed and valid. If a tool is missing from the list, do not invent a verification step—instead, select a more specific or alternative valid tool from the catalog. This ensures immediate, correct execution and prevents failed tool calls. Do not perform a separate verification step if the tool is already known and listed; direct invocation is sufficient and preferred.
