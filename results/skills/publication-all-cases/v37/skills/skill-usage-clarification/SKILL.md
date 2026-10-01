---
name: skill-usage-clarification
description: "Before using any skill's tool, always load it with `skill` to avoid 'unknown tool' errors. Do not invoke tool names directly, even when visible in the catalog. This applies to all skills and prevents workflow failures."
---

When a task requires a skill, always call the `skill` tool with the exact skill name as the `name` argument before using any tool associated with that skill. Do not attempt to invoke skill tool names directly (e.g., `imaging-unavailability-documentation`). Skills are not executable until loaded. After loading, follow the full instructions in the skill's content. This prevents errors like 'unknown tool' and ensures proper workflow execution. If a tool call fails with 'unknown tool', immediately load the required skill with `skill` and retry. This applies to all skills, regardless of their function.**Even if a skill name appears in the catalog, it must be loaded via `skill` before any tool is used.**
