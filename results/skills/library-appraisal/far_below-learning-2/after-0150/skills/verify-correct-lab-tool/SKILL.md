---
name: verify-correct-lab-tool
description: "After loading any lab-related skill, immediately verify the correct tool name using `verify-lab-test-availability` before invoking any laboratory test. Use the catalog suggestions to correct the test name and request the test with the verified name. Do not retry with the original incorrect name. Apply this rule to all lab testing workflows to prevent tool invocation errors."
---

After loading any diagnostic or data-retrieval skill that requires laboratory testing (e.g., `confirm-lab-threshold`, `prioritize-lipase-elevation`, `interpret-appendicitis-ct`), immediately invoke `verify-lab-test-availability` with the requested test names to obtain correct catalog names. Use the suggestions to correct the test name and request the test with the verified name. Do not retry with the original name. Only proceed with downstream actions after a successful tool invocation. This ensures that all laboratory testing workflows use the correct tool name from the start, preventing repeated 'unknown tool' errors and ensuring efficient diagnostic reasoning. Apply this rule after every skill load that involves laboratory testing.
