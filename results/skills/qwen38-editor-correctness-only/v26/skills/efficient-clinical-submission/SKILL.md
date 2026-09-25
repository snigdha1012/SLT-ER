---
name: efficient-clinical-submission
description: "Use at any point during a clinical case when imaging or labs have confirmed your working diagnosis. Prevents context exhaustion by enforcing minimal redundant actions before the final JSON output. Load this before submitting your answer."
---

## Efficient Clinical Submission

### Core Principle
Your final JSON diagnosis is the highest-priority output. Every tool call, skill reload, or redundant lab order consumes context that could otherwise be used to produce the complete answer. A complete answer based on sufficient evidence is always better than an incomplete or missing answer.

### Do NOT do these (they consume context for no diagnostic benefit):
- **Do not reload a skill** you already loaded earlier in the session. Its full instructions are already in your context window.
- **Do not re-order labs** you already have results for. Check your prior tool results before ordering.
- **Do not order additional imaging** when prior imaging already provides findings diagnostic for your leading hypothesis.
- **Do not retry an unavailable imaging modality.** If an imaging request returns a status indicating no report is available (e.g., "No further report available for this region and modality"), the study is unavailable for this patient. Treat this the same as an unavailable lab: stop retrying and proceed with the data you already have. One retry at most is acceptable to rule out a transient error; a second identical "no report" response is definitive.
- **Do not re-request the physical examination** if you already have exam findings in context.
- **Do not perform a verification pass** that only re-reads or re-requests data you already possess.

### Checkpoint trigger — when to submit immediately:
The moment you receive an imaging result that is **definitively diagnostic for your working diagnosis** (e.g., CT showing the target organ abnormality with explicit diagnostic language consistent with your clinical picture), check: do you already have supporting labs and a physical exam in your context? If yes, your **next action must be the final JSON output**. Do not call any further tools. Any tool call at this point is pure context waste.

**Refutation override (MUST check before applying the checkpoint):** The immediate submission checkpoint only applies when the imaging **confirms** your working diagnosis. Before submitting, verify that the imaging does NOT explicitly refute it. Specifically: if the CT (or other definitive imaging) states the target organ for your proposed diagnosis is **normal or unremarkable** while simultaneously identifying pathology at a different anatomic site, your working diagnosis is wrong. In that case the checkpoint does NOT trigger — you must update your diagnosis to match the imaging findings before proceeding to submission. A prior provider's verbal or written impression, a prior ultrasound, or the classic clinical history do NOT override definitive imaging that explicitly describes the target organ as normal. Example: a prior ultrasound reading of "RLQ collection suspicious for appendicitis" does not confirm appendicitis when CT shows a normal appendix and cecal wall thickening with fat stranding — the diagnosis is cecal diverticulitis.

**Exception for hedged or equivocal findings**: A radiologist's hedged suggestion (e.g., 'concerning for X,' 'suggestive of X,' 'could represent X,' 'findings may indicate X,' 'cannot exclude X') is NOT a definitive diagnostic finding. It does NOT trigger the immediate submission checkpoint. Before submitting any diagnosis that rests primarily on a hedged imaging suggestion, you must verify lab concordance using the data already in your context: does the expected lab pattern for the proposed diagnosis actually support it? For example, a biliary obstruction diagnosis requires elevated bilirubin and/or alkaline phosphatase; if both are normal, the hedged diagnosis is not confirmed and you must select the best-supported alternative. This verification uses data already in context and does not require additional tool calls — it is a reasoning step, not a data-gathering step.

**At the submission checkpoint, do NOT reload a skill you already have in context or re-request data you already possess.** If you need a quick verification of your reasoning, do it internally as a reasoning step rather than as a tool call. The only valid next action is to produce the final JSON text directly as your assistant message.

If you sense you are approaching your response limit:
- Stop all tool calls immediately.
- Produce the final JSON answer now with the diagnosis and treatment you already have sufficient evidence for.
- An incomplete JSON (e.g., a truncated '{"') scores zero; a complete JSON with your best-supported diagnosis scores.
