---
name: validate-skill-conditions-before-use
description: "Before invoking a skill, validate that all conditions in its body are confirmed or present in the available data. If any condition is not met, do not invoke the skill. Apply this before every skill call to avoid incorrect diagnostic decisions."
---

Before invoking any skill, verify that all clinical conditions specified in the skill's body are confirmed by available data (e.g., lab results, imaging findings, patient history). If any required condition is missing or not met (e.g., lipase >60 IU/L for `prioritize-pancreatitis-severe-hypertriglyceridemia`), do not invoke the skill. Instead, proceed with diagnosis using other relevant skills or clinical data. This prevents misapplication of skills due to incomplete or false conditions. Apply this rule before every skill call to ensure diagnostic accuracy and avoid overdiagnosis based on incomplete criteria.
