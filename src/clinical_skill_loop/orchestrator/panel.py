"""Round protocol of the virtual panel: parse each round's decision and choose the next prompt.

Pure functions only, so the gate can be tested without a model or the Harness.
"""

import json
import re
from dataclasses import dataclass, field

from ..agent.tools import normalize
from .settings import PanelSettings

# Generic acute-abdominal-pain workup items checked by the checklist gate (requested names, any outcome).
CORE_LABS = {"complete blood count": re.compile(r"\bcbc\b|blood count|white blood|\bwbc\b|hemogram"),
             "liver and metabolic panel": re.compile(r"\bcmp\b|\bbmp\b|\blft|liver|metabolic|\balt\b|"
                                                     r"\bast\b|bilirubin|alkaline|chem"),
             "lipase": re.compile(r"lipase|amylase")}
MAIN_ABDOMINAL_MODALITIES = {"ct", "ultrasound"}
# Listed abdominal studies the v3 gate expects to be read at least once (others are optional).
KEY_LISTED_MODALITIES = {"ct", "ultrasound", "mrcp", "mri"}


# Same region/modality rules as ClinicalTools.imaging, so the ledger records what the tool matched.
def _region(text: str) -> str:
    r = normalize(text)
    return "abdomen" if any(x in r for x in ["abdom", "pelvi", "ruq", "right upper", "gallbladder"]) else r


def _modality(text: str) -> str:
    m = normalize(text)
    return {"us": "ultrasound", "ultrasonography": "ultrasound", "x ray": "radiograph",
            "xray": "radiograph", "computed tomography": "ct", "magnetic resonance imaging": "mri"}.get(m, m)

_DECISION = re.compile(r"DECISION\s*:\s*(\{.*?\})", re.DOTALL | re.IGNORECASE)


@dataclass(frozen=True)
class Decision:
    action: str                 # "order_tests", "diagnose", or "missing" when unparseable
    leading_diagnosis: str | None
    confidence: float | None


def parse_decision(text: str) -> Decision:
    """Read the last DECISION line; anything malformed is 'missing' rather than guessed."""
    for raw in reversed(_DECISION.findall(text or "")):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            continue
        action = str(value.get("action", "")).strip().lower()
        action = {"request_tests": "order_tests"}.get(action, action)
        if action not in {"order_tests", "ask_questions", "diagnose"}:
            continue
        confidence = value.get("confidence")
        try:
            confidence = min(1.0, max(0.0, float(confidence)))
        except (TypeError, ValueError):
            confidence = None
        leading = value.get("leading_diagnosis")
        return Decision(action, leading.strip() if isinstance(leading, str) and leading.strip() else None,
                        confidence)
    return Decision("missing", None, None)


@dataclass
class Ledger:
    """The checklist's record of what was obtained and what is not recorded for this patient."""
    obtained: list[str] = field(default_factory=list)
    unavailable: list[str] = field(default_factory=list)
    exam: bool = False
    labs_requested: set[str] = field(default_factory=set)
    abdominal_imaging_obtained: set[str] = field(default_factory=set)
    abdominal_imaging_unrecorded: set[str] = field(default_factory=set)
    no_abdominal_imaging_listed: bool = False    # list_imaging showed no abdominal study
    imaging_listed: bool = False
    listed_abdominal: dict[str, str] = field(default_factory=dict)   # normalized modality -> name as listed
    questions_asked: int = 0

    def add(self, name: str, arguments: dict, result_text: str | None) -> None:
        name = name.removeprefix("mcp__clinical__")
        if name == "physical_examination":
            self.exam = True
            self._note(self.obtained, "physical examination")
        elif name == "imaging":
            label = f"imaging {arguments.get('region', '?')} {arguments.get('modality', '?')}"
            missing = "No further report" in (result_text or "")
            self._note(self.unavailable if missing else self.obtained, label)
            if _region(str(arguments.get("region", ""))) == "abdomen":
                modality = _modality(str(arguments.get("modality", "")))
                (self.abdominal_imaging_unrecorded if missing else self.abdominal_imaging_obtained).add(modality)
        elif name == "list_imaging":
            try:
                studies = json.loads(result_text or "{}").get("studies")
            except (json.JSONDecodeError, AttributeError):
                studies = None
            if isinstance(studies, list):
                self.imaging_listed = True
                abdominal = [x for x in studies if isinstance(x, dict) and _region(str(x.get("region", ""))) == "abdomen"]
                self.no_abdominal_imaging_listed = not abdominal
                self.listed_abdominal = {_modality(str(x.get("modality", ""))): str(x.get("modality", ""))
                                         for x in abdominal}
        elif name == "ask_question":
            self.questions_asked += 1
        elif name == "order_test":                     # SDBench benchmark mode
            try:
                result = json.loads(result_text or "{}")
            except json.JSONDecodeError:
                result = {}
            kind, test = result.get("kind"), str(arguments.get("test", ""))
            if kind == "exam":
                self.exam = True
            elif kind == "lab":
                self.labs_requested.add(normalize(test))
            elif kind == "imaging" and _region(str(result.get("region", ""))) == "abdomen":
                self.abdominal_imaging_obtained.add(_modality(str(result.get("modality", ""))))
            if kind:
                self._note(self.obtained, test)
        elif name == "laboratory_tests":
            try:
                rows = json.loads(result_text or "{}").get("tests", [])
            except (json.JSONDecodeError, AttributeError):
                rows = []
            for test in arguments.get("tests") or []:
                if isinstance(test, str):
                    self.labs_requested.add(normalize(test))
            for row in rows if isinstance(rows, list) else []:
                if isinstance(row, dict) and row.get("requested"):
                    self._note(self.obtained if row.get("results") else self.unavailable, str(row["requested"]))

    @staticmethod
    def _note(items: list[str], label: str) -> None:
        if label.lower() not in {x.lower() for x in items}:
            items.append(label)

    def missing_workup(self, history_check: bool = False, imaging_list_check: bool = False) -> list[str]:
        """Core items never requested; a request reported as not recorded counts as done."""
        missing = ["history questions (ask_question)"] if history_check and not self.questions_asked else []
        missing += [] if self.exam else ["physical examination"]
        missing += [item for item, pattern in CORE_LABS.items()
                    if not any(pattern.search(test) for test in self.labs_requested)]
        if imaging_list_check:
            if not self.imaging_listed:
                missing.append("imaging list (call list_imaging, then read the listed abdominal studies)")
            else:
                unread = [name for m, name in sorted(self.listed_abdominal.items())
                          if m in KEY_LISTED_MODALITIES and m not in self.abdominal_imaging_obtained]
                if unread:
                    missing.append("listed abdominal imaging not yet read: " + ", ".join(unread)
                                   + " (request each with imaging, region Abdomen)")
            return missing
        if (not self.abdominal_imaging_obtained and not self.no_abdominal_imaging_listed
                and not MAIN_ABDOMINAL_MODALITIES <= self.abdominal_imaging_unrecorded):
            tried = sorted(self.abdominal_imaging_unrecorded)
            missing.append("abdominal imaging" + (f" (not recorded: {', '.join(tried)}; request "
                                                  f"{' or '.join(sorted(MAIN_ABDOMINAL_MODALITIES - set(tried)))})"
                                                  if tried else " (CT or Ultrasound)"))
        return missing

    def text(self) -> str:
        if not (self.obtained or self.unavailable):
            return ""
        return (f"Ledger. Already obtained (do not repeat): {', '.join(self.obtained) or 'none'}. "
                f"Not recorded for this patient (do not re-request under other names): "
                f"{', '.join(self.unavailable) or 'none'}.\n")


@dataclass
class PanelState:
    round: int = 0
    evidence_rounds: int = 0      # rounds in which at least one observation was requested
    challenged: bool = False
    spent_usd: float = 0.0
    ledger: Ledger = field(default_factory=Ledger)
    workup_nudges: int = 0


def first_prompt(case_message: str, panel: PanelSettings) -> str:
    return (f"{case_message}\n\n" + round_header(1, panel, PanelState())
            + "Take your first action, then end with your notes and the DECISION line.")


def round_header(number: int, panel: PanelSettings, state: PanelState) -> str:
    budget = (f" Estimated spend so far: ${state.spent_usd:,.0f} of ${panel.budget_usd:,.0f}."
              if panel.budget_usd is not None else f" Estimated spend so far: ${state.spent_usd:,.0f}.")
    return (f"[Orchestrator] Round {number} of at most {panel.max_rounds}. "
            f"Evidence rounds so far: {state.evidence_rounds}.{budget}\n" + state.ledger.text())


def next_prompt(decision: Decision, ordered: int, panel: PanelSettings, state: PanelState) -> str | None:
    """Return the next round's prompt, or None when the diagnosis is accepted."""
    header = round_header(state.round + 1, panel, state)
    over_budget = panel.budget_usd is not None and state.spent_usd >= panel.budget_usd
    if decision.action == "diagnose":
        if over_budget:
            return None
        if state.evidence_rounds < panel.min_evidence_rounds:
            return header + (
                f"Only {state.evidence_rounds} evidence round(s) so far; "
                f"{panel.min_evidence_rounds} are required before committing. Order the observations "
                "that best separate the top of the differential.")
        if decision.confidence is None or decision.confidence < panel.confidence_threshold:
            return header + (
                f"Confidence is below {panel.confidence_threshold:.2f}. "
                "Order the observations that would raise or lower it most.")
        missing = (state.ledger.missing_workup(panel.history_check, panel.imaging_list_check)
                   if panel.workup_check else [])
        if missing and state.workup_nudges < panel.max_workup_nudges:
            state.workup_nudges += 1
            return header + (
                "The core acute abdominal pain workup is incomplete: " + "; ".join(missing)
                + ". Order these before committing; a study reported as not recorded counts as done.")
        if panel.challenger_review and not state.challenged:
            state.challenged = True
            return header + (
                "Challenger review before commitment: state the strongest evidence against "
                f"'{decision.leading_diagnosis or 'the leading diagnosis'}' and the observation that could "
                "falsify it. If that observation is recorded but not yet obtained, order it now. If it is "
                "already obtained or not recorded for this patient, weigh only the evidence in hand (an "
                "unrecorded test is evidence neither for nor against) and give an updated DECISION line.")
        return None
    if over_budget:
        return header + ("The budget is exhausted. No further observations; "
                         "give your notes and a diagnose DECISION line.")
    if decision.action == "ask_questions" and ordered == 0:
        return header + ("You chose ask_questions but asked nothing. Ask your questions with the "
                         "ask_question tool now, or take another action.")
    if decision.action == "order_tests" and ordered == 0:
        return header + ("No observation was ordered in the last round. If a recorded observation "
                         "not yet obtained could still change the differential, call the tool for it now; "
                         "otherwise decide on the evidence in hand with a diagnose DECISION line.")
    if decision.action == "missing":
        return header + ("The round did not end with a valid DECISION line. Continue the "
                         "case and end with your notes and the DECISION line in the required form.")
    return header + ("Update the differential with the new findings, then take the next action.")


FINAL_PROMPT = ("[Orchestrator] Time for the final answer. Return only one JSON object with two string "
                'fields: {"diagnosis": "one most likely primary diagnosis", "treatment": "proposed treatment"}. '
                "Do not call tools and do not list differential diagnoses.")
