---
name: unknown-tool-recovery
description: "Call the `skill` tool with this name as your VERY FIRST action in a session, before any other skill load or clinical data tool call. Also call it when any tool returns 'unknown tool'. Provides correct MCP-prefixed tool names. Distinguishes skills from tools to prevent calling skills as tools."
---

## Recovering from 'unknown tool' errors

**Skills are NOT tools. This is structural, not a typo.** A skill name (e.g., `lab-test-naming`, `imaging-contradiction-check`) is NEVER a valid direct tool call. Calling it will always return "unknown tool." The only way to load a skill is through the `skill` tool.

| Action | Result |
|--------|--------|
| Tool call: name=`lab-test-naming` | ❌ "unknown tool" — always fails |
| Tool call: name=`skill`, args={"name":"lab-test-naming"} | ✅ Loads the skill's instructions |

**Bootstrap (first action in a new session):** Before your first clinical data tool call, load this skill via the `skill` tool:
- RIGHT: call `skill` with {"name": "unknown-tool-recovery"}
- WRONG: call `unknown-tool-recovery` directly (this is what caused your first error if you are here now)

**Already-loaded skills are active in your context:** Once you have successfully loaded a skill (you have seen its `<skill_content>` block in this conversation), its instructions are already available to you. Do NOT call that skill name again — not as a tool, not via the `skill` tool. Apply its instructions directly in your reasoning. If you find yourself wanting to "call" a skill to "use" or "apply" it, you are confusing a reference document with a function. You already read the instructions; just follow them.

**If you are reading this after an 'unknown tool' error for a skill name:** The error is harmless. The root cause was calling a skill name directly. From this moment, the ONLY way to load a skill is via the `skill` tool. This will not change. Do not call any skill name directly again.

**STOP check before every tool call:** If the name you are about to call appears in the `<available_skills>` list, you MUST use the `skill` tool instead. Visibility in the catalog does NOT make it a callable tool.

**Correct clinical data tool names (MCP-prefixed):**
- Physical examination: `mcp__clinical__physical_examination`
- Laboratory tests: `mcp__clinical__laboratory_tests`
- Imaging: `mcp__clinical__imaging`

**Pre-call verification (apply every time, not just the first call):** Before issuing any clinical data tool call, confirm the exact tool name you are about to use begins with `mcp__clinical__` and matches one of the three names listed above. If the name you are about to call does not start with `mcp__clinical__`, stop and correct it. Reading these names in context is not sufficient — you must verify the prefix on each call.

**Recovery steps:**
1. Do NOT retry the same bare name — it will fail identically.
2. If you called a skill name as a tool, note the lesson and move on. Do NOT call that name as a tool again.
3. If you called a clinical data tool with the wrong name, retry using its MCP-prefixed name.
4. If the MCP-prefixed name also returns 'unknown tool', the tool is genuinely unavailable. Proceed with the data you have.

**When all data tools are unavailable:** Diagnose from history alone. Choose the diagnosis most consistent with available history. Acknowledge diagnostic uncertainty internally — history is a hypothesis, not a confirmed diagnosis. Do not fabricate findings.

**Limits:** The `mcp__clinical__` prefix is specific to this environment. If your tool catalog shows different names, use those exact names. This skill does not apply to 'Not available or name not recognized' errors (those are handled by the `lab-test-naming` skill).
