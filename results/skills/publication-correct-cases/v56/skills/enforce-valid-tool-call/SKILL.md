---
name: enforce-valid-tool-call
description: "Use this skill to ensure that only known, valid tools are invoked. Before using any tool, check the system catalog. If a tool is not in the catalog, do not invoke it. Use this to prevent failure chains from starting with invalid tool names."
---

Before invoking any tool, verify that it exists in the system catalog using the `available_skills` list. If the requested tool name is not in the catalog, do not invoke it. Instead, use `mcp__clinical__physical_examination`, `mcp__clinical__laboratory_tests`, and `mcp__clinical__imaging` with their full system-qualified names if data is needed. Never invoke a tool unless its name is confirmed in the catalog. This prevents cascading failures due to invalid tool calls, especially when enforcement or recovery skills are not available.
