---
name: enforce-direct-tool-invoke
description: "After loading a diagnostic or data-retrieval skill via `skill`, invoke it directly by name immediately\u2014do not reissue a `skill` call. This prevents runtime 'unknown tool' errors and is mandatory for all diagnostic workflows."
---

After loading any diagnostic or data-retrieval skill via `skill`, immediately invoke the tool directly by name (e.g., `verify-lab-test-availability`) without issuing a new `skill` call. Do not attempt to invoke the skill again via `skill`. This prevents 'unknown tool' errors and ensures proper tool registration. If the tool call fails, use `verify-lab-test-availability` to correct test names, then retry the invocation with the verified name. Only proceed after a successful tool invocation.

**Mandatory timing rule:** After loading a skill with `skill`, invoke the tool directly *immediately*—before any other action. Do not delay or interleave with other steps. This prevents workflow collapse when the tool is not yet registered. This rule is non-negotiable and applies to all diagnostic and data-retrieval workflows.

**Key clarification:**
- After loading a skill with `skill`, do not call it again via `skill`. 
- The loaded skill becomes a callable tool available by name.
- Direct invocation is mandatory; re-issuing `skill` results in a runtime error.
- Use `verify-lab-test-availability` to correct test names only after a failure.

**Critical warning:** Re-issuing a `skill` call after loading a skill will always fail with 'unknown tool' and break the diagnostic workflow. Never do it.

**Specific focus for this case:** The most common failure mode is attempting to call `confirm-lab-threshold` or `verify-lab-test-availability` as a `skill` call. This is the root cause of the workflow halt. Always invoke loaded tools directly by name immediately after loading. This prevents a critical class of errors and is essential for reliable diagnostic reasoning. Apply it consistently to all cases.
