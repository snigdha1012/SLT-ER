---
name: enforce-rule-out-first
description: "After loading the 'rule-out-appendicitis-on-normal-appendix-ct' skill, do not invoke any appendicitis-prioritizing skill until the rule's evaluation is completed. This prevents diagnostic errors and unnecessary tool calls when colonic inflammation and a normal appendix are present on CT."
---

**Critical procedural instruction**: After loading the `rule-out-appendicitis-on-normal-appendix-ct` skill, evaluate the imaging findings (colonic inflammation, wall thickening, fat stranding) and appendix status (normal size, no dilation, no extraluminal gas) *before* invoking any appendicitis-prioritizing skill (e.g., `prioritize-appendicitis-rlq-with-imaging`, `prioritize-appendicitis-rlq`). If the CT shows colonic inflammation and a normal appendix, rule out appendicitis and prioritize alternative diagnoses such as diverticulitis. Do not proceed with any appendicitis skill if this rule applies. This ensures correct diagnostic sequencing and prevents diagnostic errors due to premature invocation.
