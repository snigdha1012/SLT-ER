---
name: standardize-tool-calls
description: "Use only officially registered tool names to avoid execution errors; validate all tool calls against the system's known catalog before using."
---

Before initiating any tool call, verify the exact, registered name of the tool from the system's catalog. Do not use common or assumed names (e.g., 'physical_examination') if they are not officially recognized. Instead, use the precise, documented name (e.g., 'mcp__clinical__physical_examination'). This ensures successful tool invocation and avoids errors that delay diagnosis. Apply this step to all tool calls, especially when initial attempts fail.
