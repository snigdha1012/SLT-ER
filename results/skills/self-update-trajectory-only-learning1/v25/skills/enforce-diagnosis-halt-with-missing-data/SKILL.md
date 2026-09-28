---
name: enforce-diagnosis-halt-with-missing-data
description: "When both imaging and key laboratory tests (e.g., amylase, lipase, CRP) remain unavailable after proper failure acknowledgment, explicitly halt diagnosis and state that no definitive diagnosis can be made. Do not proceed to diagnosis until imaging and labs are available or clinical findings are strongly supportive."
---

1. After invoking 'handle-lab-test-failure' and 'require-imaging-availability-before-diagnosis' and both remain unfulfilled (e.g., labs unavailable, imaging not available), explicitly state: 'I have attempted to obtain [test names] and imaging, but both remain unavailable despite multiple attempts. I am unable to make a definitive diagnosis at this time.'
2. Do not proceed to diagnosis or treatment recommendation until at least one of the following is met: a complete imaging report is available, key lab results are obtained, or clinical findings are exceptionally clear and consistent with a specific condition (e.g., classic clinical triad of acute pancreatitis with elevated lipase and suggestive imaging).
3. If neither imaging nor labs are available but clinical presentation is strongly suggestive (e.g., severe epigastric pain, nausea, vomiting, elevated lipase), recommend urgent follow-up, repeat testing, or consultation.
4. Only after a complete, reviewed imaging report and all key lab results are available may the diagnosis be finalized.
5. If no definitive diagnosis can be made, state: 'The diagnosis remains uncertain due to lack of confirmatory imaging and laboratory data. I recommend urgent evaluation to rule out acute pancreatitis and other acute abdominal conditions.'
