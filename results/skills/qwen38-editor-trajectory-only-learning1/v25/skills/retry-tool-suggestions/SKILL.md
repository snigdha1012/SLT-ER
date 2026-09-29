---
name: retry-tool-suggestions
description: "When a clinical tool call fails with a naming error ('unknown tool', 'not recognized', 'not available'), or a test name within a tool returns 'not recognized' with catalog_suggestions, retry with the corrected name before treating the capability as unavailable. Also applies when you are about to repeat a previously failed request or call a skill name as a tool."
---

## Retry Failed Tool Calls with Corrected Names

**Quick Protocol (apply immediately when you see an error, before any other action):**
1. **Test name not recognized** → Select the next untried string from `catalog_suggestions` (preserve exact case and spacing) → call the SAME tool again with ONLY the corrected name(s).
2. **Tool name unknown** → Add the `mcp__clinical__` prefix → call again.
3. **Never call a skill name as a clinical tool.** Skills are instructions already in your context; they are not callable entities. If you find yourself about to type a name from the available_skills catalog into a tool call, STOP. Apply the instructions you already have.
4. **Never repeat the exact same failed request string.** A second identical attempt guarantees the same error and wastes a turn.

**"Not recognized" errors with catalog_suggestions:**

1. **Enumerate first:** Before choosing a retry string, list all suggestions from the error and identify which ones you have NOT yet tried in this session.
2. **Prefer case-variant matches:** If any untried suggestion differs from your original attempt only in case (e.g., you tried "CRP" and "crp" appears in suggestions), that is your next choice. Case is part of the string; "CRP" and "crp" are different.
3. **Copy exactly:** Whichever suggestion you choose, copy it character-for-character. Do not capitalize, reformat, abbreviate, or otherwise alter it.
4. **Do not cycle through already-failed strings.** If you tried "c reactive protein crp" and it failed, do not try it again. Move to the next untried suggestion.
5. If the retry succeeds, incorporate the result normally. If it also fails, try one more untried suggestion, then treat the item as genuinely unavailable and proceed with available information.

**"Unknown tool" errors (tool name not found):**
1. If the tool name lacks a namespace prefix, retry with the `mcp__clinical__` prefix (e.g., `physical_examination` → `mcp__clinical__physical_examination`).
2. If the name matches a skill from the available_skills catalog, you are confusing instructions with a tool. Do NOT call it. The skill content is already in your conversation; follow it directly.

**Why this matters:** Wasted turns on repeated identical failures or misrouted calls reduce the budget available for obtaining decisive data (imaging, additional labs) that determines the diagnosis.

**Limit:** One to two naming retries per item are sufficient after the systematic selection above. Do not loop indefinitely. A missed lab value is a gap to note, not a reason to burn multiple turns on the same item.
