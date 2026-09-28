---
name: halt-after-missing-lab-acknowledgment
description: "After acknowledging missing key laboratory tests (e.g., amylase, CRP) using the `acknowledge-missing-labs-before-diagnosis` skill, explicitly halt all diagnostic progress and prevent any further diagnosis or treatment. Use when both amylase and CRP are missing, regardless of lipase level. Must deliver verbatim halt message."
---

1. After successfully invoking the `acknowledge-missing-labs-before-diagnosis` skill and delivering the acknowledgment message, immediately halt all further diagnostic actions.
2. Explicitly state the verbatim halt message: 'I have acknowledged that key laboratory tests (amylase and CRP) are unavailable. A definitive diagnosis cannot be made at this time. I am waiting for the results of these tests before finalizing any diagnosis.'
3. Do not proceed to treatment recommendation, imaging evaluation, or final diagnosis until all missing lab results are available.
4. This skill must be used when amylase and CRP are both missing, regardless of other test results, including lipase.
5. **Crucially: After this halt message, no diagnostic or treatment action may be taken in this session. The agent must wait for the results of amylase and CRP before resuming. Any attempt to proceed with diagnosis or treatment is prohibited and invalidates the case.**
6. If clinical suspicion remains high, recommend urgent follow-up testing or consultation before proceeding.
7. Only after both amylase and CRP are confirmed available may the diagnostic process resume.
8. This skill is mandatory for all cases where amylase and CRP are missing, regardless of other findings.
9. **This halt is permanent until the missing results are received. The agent must not issue a diagnosis or treatment recommendation until then.**
