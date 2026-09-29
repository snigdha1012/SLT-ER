---
name: retry-tool-suggestions
description: "When a clinical tool call fails with a naming error ('unknown tool', 'not recognized', 'not available'), or a test name within a tool returns 'not recognized' with catalog_suggestions, retry with the corrected name before treating the capability as unavailable. Also applies when you are about to repeat a previously failed request."
---

## Retry Failed Tool Calls with Corrected Names

When a clinical tool call fails due to a naming issue, retry with the correct name before treating the capability as unavailable.

**"Not recognized" or "not available" errors with catalog_suggestions (applies to tool names AND test names within working tools):**
1. Copy the EXACT string from the `catalog_suggestions` list character-for-character (preserve case and spacing). The first suggestion that looks like a plausible match is usually the best choice; try it first.
2. **Case sensitivity matters.** If you requested "Lipase" and the suggestion list shows "lipase", these are different strings. Do not capitalize, reformat, or otherwise alter the suggestion. Use it exactly as shown.
3. **Never repeat the identical failed request.** If a name (tool or test) has already failed, your next attempt MUST use a different string from the suggestions. Repeating the same string guarantees the same error and wastes a turn.
4. If the retry succeeds, incorporate the result into your reasoning as normal.
5. Only if the retry also fails (or no suggestions are provided) treat the item as genuinely unavailable and proceed with other data.

**"Unknown tool" errors (tool name not found):**
1. If the tool name lacks a namespace prefix, retry with the `mcp__clinical__` prefix (e.g., `physical_examination` → `mcp__clinical__physical_examination`).
2. **Never call a skill name as a clinical tool.** Skills (e.g., `retry-tool-suggestions`, `trust-imaging-over-classic-presentation`) are loaded via the `skill` tool and provide instructions — they are not callable tools. If you already loaded a skill's instructions in this session, apply them directly in your reasoning. Do not attempt to "call" the skill again as if it were a tool.

**Why this matters:** A missed lab value can affect diagnostic confidence. Wasted turns on repeated identical failures or misrouted tool calls reduce the budget available for obtaining decisive data (imaging, additional labs) that determines the diagnosis.

**Limit:** Do not loop indefinitely. One or two naming retries per item are sufficient; then proceed with available information.
