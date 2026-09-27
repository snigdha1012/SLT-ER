"""Optional list_imaging tool: which imaging studies this patient has, without their content.

It lists region, modality and number of reports exactly as the dataset names them, so each entry
can be passed to the imaging(region, modality) tool; repeat requests return the next report.
Exam names and dataset identifiers are never shown: exam names reveal what the treating
clinicians suspected, and report identifiers contain the patient id.
"""

import json
from importlib.resources import files

from .tools import Observations, normalize

BROAD = json.loads(files("clinical_skill_loop").joinpath("resources/tool_mappings.json").read_text())[
    "UNIQUE_TO_BROAD_MODALITY"]


def list_imaging(observations: Observations) -> dict:
    rows = observations.radiology
    pairs = sorted({(row["region"], row["modality"]) for row in rows})
    # count = how many reports imaging(region, modality) returns, which also includes specific
    # modalities that map to this broad one (e.g. ERCP reports under Radiograph).
    studies = [{"region": region, "modality": modality,
                "count": sum(normalize(r["region"]) == normalize(region) and normalize(modality) in
                             {normalize(r["modality"]), normalize(BROAD.get(r["modality"], ""))} for r in rows)}
               for region, modality in pairs]
    if not studies:
        return {"studies": [], "status": "No imaging reports were recorded for this patient."}
    return {"studies": studies,
            "usage": "Request a report with imaging(region, modality); repeat the request for the next one."}
