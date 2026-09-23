# An actual case experience from the retrieval baseline

[Back to results](../../README.md#case-knowledge-base-retrieval-baseline)

This is the summary generated after **training case 2**. The same entry is present
in the frozen 100- and 200-case knowledge bases. The three fields below are copied
verbatim from the saved experiment; they are not a synthetic example or a cleaned-up
rewrite. Patient/admission identifiers, embeddings and raw clinical records are
not included. The statements are the model's own summary, not independently
validated clinical findings or recommendations.

The search tool matches a query against `experience_pattern` and returns the
matching entry's three fields. This lets the diagnosis agent see both the type
of case and the advice extracted from it. See [the JSON entry](experience.json),
[checkpoint hashes](provenance.json), and [the search implementation](../../src/clinical_skill_loop/experience/mcp.py).

## Case pattern

`experience_pattern`

> Male patient with RUQ pain post-prandial, fever, positive Murphy's sign, leukocytosis with neutrophilia, and gallstones on ultrasound. No significant elevation in LFTs or lipase.

## Test-ordering experience

`test_ordering_experience`

> Prioritize abdominal ultrasound to assess for gallstones and sonographic Murphy's sign. Confirm leukocytosis and evaluate for mild inflammation with CRP if available. Consider imaging even if gallbladder is not distended if clinical suspicion is high.

## Diagnostic-decision experience

`diagnostic_decision_experience`

> The diagnosis of acute cholecystitis was supported by clinical findings (RUQ pain, fever, positive Murphy's sign) and imaging (gallstones), despite the gallbladder not being distended. Elevated WBC with neutrophilia provided supportive evidence. The absence of significant LFT elevation or pericholecystic fluid does not rule out acute cholecystitis, especially in early disease or with atypical presentations. The search experience was irrelevant but did not mislead. The final diagnosis is consistent with the available evidence, though the lack of gallbladder wall thickening or pericholecystic fluid represents a gap in typical ultrasound findings for cholecystitis.

## Evaluated checkpoints containing this entry

| Training cases | Entries in the knowledge base | Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 364/400 | 364/400 | 91.000% |
| 200 | 200 | 363/400 | 363/400 | 90.750% |

These scores use the full frozen knowledge bases, not this example alone.
[The experiment report](../experience.md) records the protocol and audits.
The full case collections and patient-level traces remain local.
