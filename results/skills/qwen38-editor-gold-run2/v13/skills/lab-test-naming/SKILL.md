---
name: lab-test-naming
description: "Load when a laboratory test request returns status 'Not available or name not recognized'. Enforces an absolute one-retry limit and a hard stop when imaging already confirms the diagnosis. Do NOT load for 'unknown tool' errors."
---

## Handling unrecognized lab test names

When a laboratory test request returns a status of "Not available or name not recognized," the response includes a `catalog_suggestions` field listing name variants the system does recognize.

**Scope check:** This skill applies ONLY to the in-response status "Not available or name not recognized." If the error is "unknown tool" or similar tool-level error, the problem is the tool name (use `mcp__clinical__laboratory_tests`), not the test name. Do not apply this skill to tool-level errors.

**The one-retry rule (absolute):** For each clinical test you want (e.g., CRP, lipase), you are allowed exactly **one retry** using a single suggested name from the catalog. After that one retry also fails:
- Do NOT try any other suggested name for the same test.
- Do NOT re-attempt a name you have already tried, regardless of capitalization, word order, or where in the session you are.
- Do NOT re-request the test later in the session, even after other tool calls.
- The test is unavailable for this session. Proceed with the data you have.

**Tracking your attempts:** Before requesting any lab test, ask: "Have I already tried this test or a variant of it earlier in this session?" If yes, do not request it again. This applies even after you have made other tool calls in between and even if the suggestion list has changed. A name that failed once will not succeed on a second attempt.

**Hard stop when imaging is diagnostic:** If you already have a definitive imaging result that confirms your leading diagnosis (e.g., CT showing the specific pathology), skip any further lab retries and proceed directly to your final answer. Do not spend additional steps on tests that cannot change a diagnosis already established by imaging.

**When to use your one retry:** Only if the test would meaningfully change your differential and no other data already resolves the question. If you are unsure whether the test is important, and you already have strong supporting data (imaging, exam, other labs), it is safer to skip the retry and submit.

**Limits:** Total requests for a given clinical test (original + retry) must not exceed 2. Do not retry with names outside the `catalog_suggestions` list. If the test is unavailable, it will not become available through name variation.
