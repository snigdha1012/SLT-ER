"""SDBench cost model: $300 per physician visit plus CPT-priced tests.

A visit covers consecutive history questions and examination; it ends when a test is ordered,
so questions after a test start a new visit. Test prices come from the CPT table
(resources/cpt_prices.csv): an exact or contained name match first, then a model lookup of the
CPT code, then a category estimate.
"""

import csv
import re
from importlib.resources import files

from .llm import chat, json_object, prompt

VISIT_USD = 300.0
FALLBACK_USD = {"lab": 25.0, "ct": 400.0, "ultrasound": 200.0, "mri": 700.0, "mrcp": 700.0,
                "radiograph": 60.0, "ercp": 1500.0, "imaging": 300.0}


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


class CostModel:
    def __init__(self, endpoint: str | None = None, model: str | None = None):
        rows = list(csv.DictReader(files("clinical_skill_loop").joinpath("resources/cpt_prices.csv")
                                   .read_text(encoding="utf-8").splitlines()))
        self.by_name = {_norm(r["test_name"]): (r["cpt_code"], float(r["price"])) for r in rows}
        self.by_cpt = {r["cpt_code"]: float(r["price"]) for r in rows}
        self.endpoint, self.model = endpoint, model

    def price(self, test: str, kind: str, modality: str | None = None) -> dict:
        """Return {"cpt", "usd", "method"} for one ordered test."""
        name = _norm(test)
        if name in self.by_name:
            cpt, usd = self.by_name[name]
            return {"cpt": cpt, "usd": usd, "method": "table"}
        contained = sorted((len(k), k) for k in self.by_name if len(k) > 3 and (k in name or name in k))
        if contained:
            cpt, usd = self.by_name[contained[-1][1]]
            return {"cpt": cpt, "usd": usd, "method": "table-partial"}
        if self.endpoint:
            try:
                cpt = str(json_object(chat(self.endpoint, self.model, prompt("cpt"), test, 40)).get("cpt") or "")
                if cpt in self.by_cpt:
                    return {"cpt": cpt, "usd": self.by_cpt[cpt], "method": "model"}
            except Exception:
                pass
        usd = FALLBACK_USD.get(modality or "", FALLBACK_USD["imaging"]) if kind == "imaging" else FALLBACK_USD["lab"]
        return {"cpt": None, "usd": usd, "method": "category"}
