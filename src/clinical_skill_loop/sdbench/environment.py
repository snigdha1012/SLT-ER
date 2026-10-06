"""One case of the SDBench-style benchmark: the Gatekeeper behind ask_question and order_test.

Recorded results are returned exactly; tests the record lacks get a realistic synthetic result
from the Gatekeeper model (paper: "realistic synthetic findings for queries not covered in the
original text"). The agent is never told which is which; every call is logged with its source,
price and visit number to <case>/sdbench-log.jsonl for the cost model and the report.
"""

import json
import re
from pathlib import Path

from ..agent.tools import ClinicalTools, Observations
from .costs import VISIT_USD, CostModel
from .llm import chat, json_object, prompt

VARIANTS = ("no_budget", "question_only", "budgeted", "instant")
# Ordered: MRCP/ERCP before MRI, word boundaries so "ct" does not match inside other words.
MODALITIES = [(r"\bmrcp\b", "MRCP"), (r"\bercp\b", "ERCP"), (r"\bmri?\b|magnetic", "MRI"),
              (r"\bct[au]?\b|computed tomograph|\bcat scan", "CT"),
              (r"ultrasound|sonogra|\bus\b|doppler|duplex", "Ultrasound"),
              (r"x ?-?ray|radiograph|\bfilms?\b|\bkub\b", "Radiograph")]
EXAM = re.compile(r"physical exam|^exam(ination)?\b|^examine")


def classify(test: str) -> tuple[str, str | None, str | None]:
    """(kind, region, modality) for a free-text test order; kind is exam, imaging or lab."""
    text = test.lower().strip()
    if EXAM.search(text):
        return "exam", None, None
    for pattern, modality in MODALITIES:
        if re.search(pattern, text):
            region = ("Chest" if re.search(r"chest|lung|thora", text) else
                      "Head" if re.search(r"head|brain", text) else "Abdomen")
            return "imaging", region, modality
    return "lab", None, None


class SDBenchCase:
    def __init__(self, observations: Observations, log_path: Path, endpoint: str | None, model: str | None,
                 variant: str = "no_budget", budget: float | None = None, synthetic: bool = True):
        if variant not in VARIANTS:
            raise ValueError(f"variant must be one of {VARIANTS}")
        self.case, self.tools = observations, ClinicalTools(observations)
        self.endpoint, self.model = endpoint, model
        self.variant, self.budget, self.synthetic = variant, budget, synthetic
        self.costs = CostModel(endpoint, model)
        self.log_path = log_path
        self.visits, self.in_visit, self.spent = 0, False, 0.0

    # --- bookkeeping -------------------------------------------------------------------------
    def _log(self, entry: dict) -> None:
        entry.update(visits=self.visits, spent_usd=round(self.spent, 2))
        with self.log_path.open("a") as stream:
            stream.write(json.dumps(entry) + "\n")

    def _visit(self) -> None:
        if not self.in_visit:
            self.visits += 1
            self.spent += VISIT_USD
            self.in_visit = True

    def _record_context(self) -> str:
        labs = [f"{self.tools.labels.get(r['itemid'], {}).get('label', r['itemid'])}: {r['valuestr']}"
                for r in self.case.laboratory[:80]]
        reports = [f"{r['modality']} {r['region']}: {r['text'][:1200]}" for r in self.case.radiology[:3]]
        return (f"History of present illness:\n{self.case.history}\n\nPhysical examination:\n"
                f"{self.case.physical_examination}\n\nRecorded laboratory results:\n" + "\n".join(labs)
                + "\n\nRecorded imaging:\n" + ("\n\n".join(reports) or "none"))

    # --- the two actions ---------------------------------------------------------------------
    def ask_question(self, question: str) -> dict:
        question = (question or "").strip()
        self._visit()
        record = (f"History of present illness:\n{self.case.history}\n\n"
                  f"Physical examination:\n{self.case.physical_examination}")
        try:
            reply = json_object(chat(self.endpoint, self.model, prompt("gatekeeper"),
                                     f"{record}\n\nClinician's question: {question}", 300))
            answer = str(reply.get("answer") or "").strip() or "Please ask a more specific question."
            source = "refused" if reply.get("refused") else "record" if reply.get("from_record", True) else "synthetic"
        except Exception as exc:
            answer, source = "Please ask a more specific question.", f"error: {type(exc).__name__}"
        self._log({"tool": "ask_question", "input": question, "source": source})
        return {"answer": answer}

    def order_test(self, test: str) -> dict:
        test = (test or "").strip()
        if self.variant == "question_only":
            self._log({"tool": "order_test", "input": test, "source": "blocked"})
            return {"result": "Tests cannot be ordered in this setting. Ask questions or give your diagnosis."}
        kind, region, modality = classify(test)
        if kind == "exam":
            self._visit()
            self._log({"tool": "order_test", "input": test, "kind": "exam", "source": "record"})
            return {"test": test, "kind": "exam", "result": self.case.physical_examination}
        price = self.costs.price(test, kind, (modality or "").lower() or None)
        if self.variant == "budgeted" and self.budget is not None and self.spent + price["usd"] > self.budget:
            self._log({"tool": "order_test", "input": test, "kind": kind, "source": "over_budget", **price})
            return {"test": test, "result": f"Not ordered: it would cost ${price['usd']:.0f} and only "
                                            f"${self.budget - self.spent:.0f} of the budget remains."}
        self.in_visit = False
        text, source = self._recorded(kind, region, modality, test), "record"
        if text is None:
            text, source = self._synthetic(test) if self.synthetic else ("Not available.", "unavailable")
        if source in ("record", "synthetic", "unavailable"):   # refusals and errors are not charged
            self.spent += price["usd"]
        self._log({"tool": "order_test", "input": test, "kind": kind, "region": region, "modality": modality,
                   "source": source, **price})
        result = {"test": test, "kind": kind, "result": text}
        if region and modality:
            result.update(region=region, modality=modality)
        if self.variant == "budgeted":
            result.update(cost_usd=price["usd"], spent_usd=round(self.spent, 2), budget_usd=self.budget)
        return result

    def _recorded(self, kind, region, modality, test) -> str | None:
        if kind == "imaging":
            report = self.tools.imaging(region, modality)
            return None if "status" in report else f"{report.get('exam_name', '')}\n{report.get('text', '')}".strip()
        rows = self.tools.laboratory_tests([test])["tests"][0].get("results")
        if not rows:
            return None
        return "\n".join(f"{r['test']}: {r['value']} (reference {r['reference_lower']}-{r['reference_upper']})"
                         for r in rows)

    def _synthetic(self, test: str) -> tuple[str, str]:
        try:
            reply = json_object(chat(self.endpoint, self.model, prompt("synthetic"),
                                     f"{self._record_context()}\n\nTest ordered: {test}", 500))
            text = str(reply.get("result") or "").strip()
            return (text or "Please order a specific test."), ("refused" if reply.get("refused") else "synthetic")
        except Exception as exc:
            return "Please order a specific test.", f"error: {type(exc).__name__}"
