---
name: prioritize-cholecystitis-with-cholelithiasis
description: "When cholelithiasis is confirmed on ultrasound or CT, prioritize acute cholecystitis as the primary diagnosis. Only invoke after the imaging report is obtained and confirms gallstones. Use ultrasound findings if available and definitive."
---

Before invoking this skill, first use the `mcp__clinical__imaging` tool to request an ultrasound or CT of the abdomen. Wait for and fully evaluate the imaging report. Confirm that the report explicitly mentions cholelithiasis (gallstones) in the gallbladder. Only if the report confirms cholelithiasis and no alternative diagnosis (e.g., pancreatitis, bowel obstruction) is apparent, invoke this skill. Do not invoke if the report is missing, inaccessible, or does not confirm cholelithiasis. Use ultrasound findings if available and confirmed, even if CT is not requested. This prevents unnecessary tool calls and ensures timely diagnosis based on definitive imaging. Do not invoke this skill if no imaging result is returned or if the result does not confirm gallstones.
