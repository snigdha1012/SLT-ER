---
name: enforce-lab-test-availability
description: "Only use `mcp__clinical__laboratory_tests` for lab requests. Never call `laboratory_tests`, `lab_test`, or other variants."
---

Before invoking any skill that depends on laboratory results:
1. List required tests (e.g., lipase, ALT, AST, CRP).
2. For each test:
   a. If the tool call fails due to an unknown name, check 'catalog_suggestions'.
   b. Try suggested names in sequence.
   c. If all fail, abandon the test and do not invoke the skill.
3. Only proceed if all tests are successfully completed.

CRITICAL: Use ONLY `mcp__clinical__laboratory_tests`. Do NOT call `laboratory_tests`, `lab_test`, or any other variant. This prevents tool call failures and ensures consistent, reliable lab test execution.
