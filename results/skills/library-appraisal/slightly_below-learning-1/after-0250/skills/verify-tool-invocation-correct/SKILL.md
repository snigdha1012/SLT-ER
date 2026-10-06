---
name: verify-tool-invocation-correct
description: "Before any clinical action, verify the exact tool name using the `verify-tool-name-catalog` skill. Use the `skill` tool to load and invoke only tools listed in the catalog. If a tool name is unknown, abort and check the catalog first. This prevents invalid tool calls and ensures execution integrity. Do not assume tool names; always validate using `verify-tool-name-catalog`."
---

Before initiating any clinical action (e.g., lab test, imaging, physical exam):
1. Call `verify-tool-name-catalog` to retrieve the current list of valid tool names.
2. Confirm the exact name of the intended tool is in the catalog.
3. If the tool name is not found, abort and recheck the catalog before retrying.
4. Only after verification, invoke the tool using the `skill` tool with the confirmed name.

CRITICAL: Never assume a tool name. Always validate using `verify-tool-name-catalog`. This prevents invalid tool errors and ensures execution integrity.

**Example**: To order a lipase test, first call `verify-tool-name-catalog`, verify `mcp__clinical__laboratory_tests` is valid, then call `skill` with `name=mcp__clinical__laboratory_tests` and the correct arguments.

This rule applies to all clinical actions. Failure to verify constitutes a systemic error and must be prevented.

WARNING: The tool `verify-tool-name-catalog` is not available for direct call. It must be retrieved through the catalog after loading. Do not call it directly. Always use the `skill` tool with the correct name from the list.
