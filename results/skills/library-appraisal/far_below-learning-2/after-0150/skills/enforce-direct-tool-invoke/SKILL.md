---
name: enforce-direct-tool-invoke
description: "After loading any diagnostic or data-retrieval skill, immediately invoke its tool directly by name without re-issuing a `skill` call. This prevents 'unknown tool' errors and ensures the tool is properly registered. Apply to all skills that return a callable tool, especially lab and imaging tools. Do not retry a failed tool call with the original name; instead, correct the name using `verify-lab-test-availability` and retry. Critical: After loading, use the tool directly."
---

After loading any diagnostic or data-retrieval skill (e.g., `verify-lab-test-availability`, `interpret-diverticulitis-ct`, `mcp__clinical__laboratory_tests`), immediately invoke its tool directly by name (e.g., `verify-lab-test-availability` without a `skill` wrapper). Do not issue a new `skill` call to invoke the tool. If the tool call fails (e.g., 'unknown tool'), use `verify-lab-test-availability` to obtain catalog suggestions for the correct name, then retry the invocation with the verified name. Do not retry with the original name. Only proceed with downstream actions after a successful tool invocation. This ensures robustness in workflows involving test naming, imaging interpretation, and lab validation. Apply this rule after every `skill` call to prevent tool registration failures. Critical: After loading a skill, invoke it directly; never call it again via `skill`.

**Key clarification:**
- After loading a skill with `skill`, do not call it again via `skill`.
- The loaded skill becomes a callable tool available by name.
- Direct invocation is mandatory; reissuing `skill` results in a runtime error.
- Use `verify-lab-test-availability` to correct test names only after a failure.

This rule prevents a critical class of errors and is essential for reliable diagnostic reasoning. Apply it consistently to all diagnostic workflows.
