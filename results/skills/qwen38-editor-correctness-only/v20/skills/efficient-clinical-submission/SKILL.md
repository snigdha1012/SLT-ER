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
- **Do not perform a verification pass** that only re-reads or re-requests data you already possess.

### When to submit immediately:
Once you have imaging confirmation of your diagnosis (e.g., CT showing the target organ abnormality consistent with your clinical picture) and supporting labs or clinical context, proceed directly to your pre-submission check and submit. No further data gathering is needed.

### If you sense you are approaching your response limit:
- Stop all tool calls immediately.
- Produce the final JSON answer now with the diagnosis and treatment you already have sufficient evidence for.
- An incomplete JSON (e.g., a truncated '{"') scores zero; a complete JSON with your best-supported diagnosis scores.
