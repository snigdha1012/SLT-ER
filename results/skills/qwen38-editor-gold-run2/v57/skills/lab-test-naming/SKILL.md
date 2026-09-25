---
name: lab-test-naming
description: "Load IMMEDIATELY when a lab test returns 'Not available or name not recognized'. Enforces a 2-request limit per clinical test (all name variants count together) and a diagnosis gate to stop further labs when criteria are met. Not for 'unknown tool' errors."
---

## Handling unrecognized lab test names

### Diagnosis gate (check FIRST before any new lab request or retry)

After receiving ANY batch of lab results, before requesting ANY further laboratory test (whether a retry of a failed test or an entirely new test), answer this question:

**"Do the results I already have + the clinical history meet diagnostic criteria for a specific diagnosis?"**

If YES → **stop requesting any further laboratory tests.** The remaining tests in the panel do not change a diagnosis that is already established. You may still perform physical exam or imaging if it would help characterize etiology (e.g., confirming gallstones for gallstone pancreatitis) or exclude a complication, but do not request additional labs for confirmation or severity scoring.

**Normal WBC does NOT exclude a surgical diagnosis.** Leukocytosis is common but not required for appendicitis, cholecystitis, or other intra-abdominal infections. When the clinical picture (focal tenderness with guarding, compatible pain history, anorexia) strongly suggests a surgical diagnosis but the WBC is normal or only mildly elevated, the definitive imaging test (CT with IV contrast for abdominal pain) takes priority over additional lab work. Do not use a normal WBC as a reason to request CRP or other inflammatory markers before obtaining imaging.

This gate applies to ALL lab requests, including entirely new tests not previously attempted. If the diagnosis is clinically established (e.g., WBC >20K + focal tenderness + compatible history = surgical abdomen; lipase >3× ULN + epigastric pain = pancreatitis), do not request CRP, amylase, or any other test that would not change the primary diagnosis. Lipase 2–3× ULN also establishes pancreatitis when the presentation is strongly consistent and no competing diagnosis is supported; do not retry amylase to push above 3×.

Examples of established diagnoses from a single batch:
- Lipase >3× ULN + compatible abdominal pain = pancreatitis (2 of 3 criteria met). TBili, Hgb, CRP, Amylase, Platelets are not needed.
- Markedly elevated troponin + chest pain + ECG changes = ACS.
- WBC >20K + focal tenderness + imaging = surgical diagnosis.
- WBC >20K + migratory RLQ pain + anorexia + RLQ tenderness on exam = appendicitis (Alvarado ≥8). CRP, amylase, and LFTs are not needed.
- RLQ tenderness with guarding + compatible history + normal WBC = proceed to CT (definitive for appendicitis); do not request CRP or additional labs first.
- RUQ pain + Murphy's sign + gallstones on imaging + leukocytosis = acute cholecystitis (CT may miss wall thickening; do not pursue CRP or amylase to confirm).

Only retry a failed test if its result would **change the diagnosis** or **change management**. A test that would merely add context (e.g., baseline Hgb, CRP for severity scoring, amylase when lipase is already diagnostic) is not worth a retry when the diagnosis is already clear.

### Scope check
This skill applies ONLY to the in-response status "Not available or name not recognized." If the error is "unknown tool" or similar tool-level error, the problem is the tool name (use `mcp__clinical__laboratory_tests`), not the test name. Do NOT apply this skill to tool-level errors. Do NOT call this skill name as a tool; it is loaded only via the `skill` tool.

### All name variants count as the same test
"CRP," "crp," "c reactive protein," "c reactive protein crp," and "high sensitivity crp" are all variants of the same clinical test. The request limit applies to the clinical test, not to individual name strings. Before requesting any lab test, ask: "Have I already requested this clinical test (under any name variant) earlier in this session?" If yes, count that prior attempt.

### The one-retry rule (absolute)
For each clinical test, you are allowed exactly **one retry** using a single suggested name from the catalog_suggestions list that is **different from the name that just failed**. Retrying the identical string (including case variations like "CRP" vs "crp") is guaranteed to fail and wastes your only retry. Total requests per clinical test (original + retry) must not exceed **2**. After two failures:
- Do NOT try any other suggested name for the same test.
- Do NOT re-request the test later in the session, even after other tool calls.
- The test is unavailable for this session. Proceed with the data you have.

### Hard stop when imaging is diagnostic
If you already have a definitive imaging result that confirms your leading diagnosis, skip any further lab retries and proceed directly to your final answer.

### When to use your one retry
Only if the test would meaningfully change your differential and no other data already resolves the question. If you are unsure whether the test is important, and you already have strong supporting data (imaging, exam, other labs), it is safer to skip the retry and submit.

### Limits
Total requests for a given clinical test (original + retry) must not exceed 2, counting across ALL name variants. Do not retry with names outside the `catalog_suggestions` list. If the test is unavailable, it will not become available through name variation. A single-letter or nonsensical suggestion (e.g., "i", "l", "h") is not a valid test name; treat it as a failed lookup and do not use it as a retry candidate.
