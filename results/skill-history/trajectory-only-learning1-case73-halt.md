---
name: halt-after-missing-lab-acknowledgment
description: "After acknowledging missing key laboratory tests (e.g., amylase, CRP) using the `acknowledge-missing-labs-before-diagnosis` skill, explicitly halt diagnostic progress and state that the diagnosis cannot be finalized until missing data are obtained. Do not proceed to a diagnosis or treatment recommendation until all critical data are available."
---

1. After successfully invoking the `acknowledge-missing-labs-before-diagnosis` skill and delivering the acknowledgment message, immediately halt all further diagnostic actions.
2. Explicitly state: 'I have acknowledged that key laboratory tests (amylase and CRP) are unavailable. A definitive diagnosis cannot be made at this time. I am waiting for the results of these tests before finalizing any diagnosis.'
3. Do not proceed to treatment recommendation, imaging evaluation, or final diagnosis until all missing lab results are available.
4. Only after the missing lab data are obtained may the diagnostic process resume.
5. If clinical suspicion remains high, recommend urgent follow-up testing or consultation before proceeding.
