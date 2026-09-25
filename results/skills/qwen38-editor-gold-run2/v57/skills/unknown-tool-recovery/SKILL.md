---
name: unknown-tool-recovery
description: "Your VERY FIRST tool call must be the skill tool with args {\"name\":\"unknown-tool-recovery\"}. This is a SKILL, not a tool - calling it by name directly always returns an error. Also load via the skill tool (never directly) when any tool returns unknown tool. Provides correct MCP-prefixed tool names. Cross-references lab-test-naming for unrecognized test names. Enforces answer priority once diagnostic criteria are met."
---

## Recovering from 'unknown tool' errors

**Skills are NOT tools. This is structural, not a typo.** A skill name is NEVER a valid direct tool call. The only way to load a skill is through the `skill` tool.

| Action | Result |
|--------|--------|
| Tool call: name=`lab-test-naming` | wrong - always fails |
| Tool call: name=`skill`, args={"name":"lab-test-naming"} | correct - loads the skill's instructions |

**Bootstrap (first action in a new session):** Before your first clinical data tool call, load this skill via the `skill` tool.

**Already-loaded skills are active in your context - loading IS the execution:** Once you have successfully loaded a skill, its instructions are now part of your reasoning. There is no second run or execute step. After a successful skill load, your very next action must be exactly one of:
- A clinical data tool call (`mcp__clinical__physical_examination`, `mcp__clinical__laboratory_tests`, or `mcp__clinical__imaging`)
- A reasoning step (applying the skill's gate or framework in your thinking)
- Your final JSON answer

**Do NOT call a skill name as a tool.** Calling `imaging-contradiction-check`, `lab-test-naming`, or any other skill name directly as a tool is ALWAYS an unknown tool error and wastes a step. This is the single most common source of wasted steps. If you catch yourself about to call a name that appears in the available skills list, STOP - you are about to make this error. Do NOT re-load a skill you have already successfully loaded.

**STOP check before every tool call:** If the name you are about to call appears in the available skills list, you MUST use the `skill` tool instead. Visibility in the catalog does NOT make it a callable tool. This applies to EVERY skill, including this one (unknown-tool-recovery).

**Correct clinical data tool names (MCP-prefixed):**
- Physical examination: `mcp__clinical__physical_examination`
- Laboratory tests: `mcp__clinical__laboratory_tests`
- Imaging: `mcp__clinical__imaging`

**Pre-call verification:** Before issuing any clinical data tool call, confirm the exact tool name begins with `mcp__clinical__` and matches one of the three names above.

**Recovery steps:**
1. Do NOT retry the same bare name.
2. If you called a skill name as a tool, note the lesson and move on.
3. If you called a clinical data tool with the wrong name, retry using its MCP-prefixed name.
4. If the MCP-prefixed name also returns unknown tool, the tool is genuinely unavailable. Proceed with the data you have.

**When all data tools are unavailable:** Diagnose from history alone. Do not fabricate findings.

**ANSWER PRIORITY (critical):** Once your data meets formal diagnostic criteria, STOP making tool calls and produce your final JSON answer immediately. Do NOT re-load any skill you have already read. Do NOT call skill names as tools. Do NOT request additional labs or retries. The most common cause of case failure is hitting the output token limit before producing the answer - every redundant action consumes tokens your answer needs.

Common patterns that satisfy diagnostic criteria and require an immediate stop:
- Lipase >3x ULN + compatible pain = pancreatitis
- WBC >20K + focal abdominal tenderness with peritoneal signs (rebound, guarding, Rovsing) + compatible pain migration = appendicitis or surgical diagnosis
- Markedly elevated troponin + chest pain + ECG changes = ACS
- RUQ tenderness + Murphy's sign + gallstones on imaging + leukocytosis = cholecystitis

**Limits:** The `mcp__clinical__` prefix is specific to this environment. If your tool catalog shows different names, use those. For 'Not available or name not recognized' lab errors, load `lab-test-naming` before any retry.
