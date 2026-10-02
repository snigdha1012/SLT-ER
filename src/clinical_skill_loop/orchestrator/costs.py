"""Budget tracker: rough list prices per observation, for Dr. Stewardship and reporting.

SDBench prices tests from CPT fee schedules and charges $300 per physician visit.
MIMIC-CDM has no prices, so these are coarse, fixed estimates; compare costs only
between runs that use this same table.
"""

VISIT_USD = 300.0          # physical examination (one physician encounter)
QUESTION_ROUND_USD = 300.0 # a round of history questions (SDBench: one physician visit)
LAB_TEST_USD = 50.0        # per requested laboratory test or panel
IMAGING_USD = {"ct": 1200.0, "mri": 2000.0, "mrcp": 2000.0, "ultrasound": 400.0,
               "us": 400.0, "radiograph": 150.0, "x ray": 150.0, "xray": 150.0, "hida": 900.0}
IMAGING_DEFAULT_USD = 800.0


def call_cost(name: str, arguments: dict) -> float:
    name = name.removeprefix("mcp__clinical__")
    if name == "physical_examination":
        return VISIT_USD
    if name == "laboratory_tests":
        tests = arguments.get("tests") or []
        return LAB_TEST_USD * max(1, len(tests) if isinstance(tests, list) else 1)
    if name == "imaging":
        modality = str(arguments.get("modality", "")).lower().replace("-", " ").strip()
        return IMAGING_USD.get(modality, IMAGING_DEFAULT_USD)
    return 0.0
