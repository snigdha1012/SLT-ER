---
name: enforce-action-invocation-syntax
description: "Ensure all clinical actions (physical examination, laboratory tests, imaging) are invoked via the `skill` tool with the exact tool name. Never call tools directly by name. If a direct call fails, immediately retry via the `skill` tool. This prevents execution errors from incorrect invocation."
---

When performing any clinical action:
1. Never call tools directly by name (e.g., `physical_examination`, `laboratory_tests`, `imaging`).
2. Always use the `skill` tool with the exact tool name (e.g., `skill` with `name: physical_examination`).
3. If a direct call fails (e.g., 'unknown tool'), immediately check the skill catalog.
4. Retry the call using the `skill` tool with the correct name.
5. Only proceed after successful invocation via the `skill` tool.

CRITICAL: A failed direct call is a systemic failure. Always retry via `skill` to ensure correct execution order and avoid runtime errors.

This applies to all clinical actions, including physical exams, lab requests, and imaging. Use this skill to prevent repeated tool call failures, even for high-frequency actions. It prevents wasted steps and ensures diagnostic continuity.
