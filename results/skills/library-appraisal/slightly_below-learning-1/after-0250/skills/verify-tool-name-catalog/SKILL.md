---
name: verify-tool-name-catalog
description: "Use to retrieve the current catalog of valid tool names before any clinical action. Must be invoked exclusively through the `skill` tool with name='verify-tool-name-catalog'. Never call directly."
---

Before initiating any clinical action (e.g., lab test, imaging, physical exam):
1. **Immediately invoke the `skill` tool with `name=verify-tool-name-catalog` to retrieve the full list of valid skill names.**
2. Review the catalog to confirm the exact name of the intended tool is present.
3. If the tool name is not in the catalog, do not proceed. Retry after verifying the correct name.
4. Only after confirmation should you invoke the intended action using the `skill` tool with the verified name.

CRITICAL: This step is mandatory before **every** clinical action. Failure to perform it constitutes a systemic error and must be prevented.

**RULE**: The `verify-tool-name-catalog` skill **must be invoked exclusively through the `skill` tool with the exact name 'verify-tool-name-catalog'**. Any direct call to the skill (e.g., `verify-tool-name-catalog`) will result in a system error and must be avoided. This is a non-negotiable execution rule to ensure workflow integrity.

**EXAMPLE**: To order a CBC, first call `skill` with `name=verify-tool-name-catalog`. After receiving the catalog, verify `mcp__clinical__laboratory_tests` is valid. Then call `skill` with `name=mcp__clinical__laboratory_tests` and the test request.

This skill prevents all subsequent tool errors and ensures workflow integrity. It is the foundation of reliable execution.
