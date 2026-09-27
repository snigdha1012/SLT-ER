"""Round protocol of the virtual panel: parse each round's decision and choose the next prompt.

Pure functions only, so the gate can be tested without a model or the Harness.
"""

import json
import re
from dataclasses import dataclass, field

from .settings import PanelSettings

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
        if action not in {"order_tests", "diagnose"}:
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
    """Dr. Checklist's record of what was obtained and what is not recorded for this patient."""
    obtained: list[str] = field(default_factory=list)
    unavailable: list[str] = field(default_factory=list)

    def add(self, name: str, arguments: dict, result_text: str | None) -> None:
        name = name.removeprefix("mcp__clinical__")
        if name == "physical_examination":
            self._note(self.obtained, "physical examination")
        elif name == "imaging":
            label = f"imaging {arguments.get('region', '?')} {arguments.get('modality', '?')}"
            self._note(self.unavailable if "No further report" in (result_text or "") else self.obtained, label)
        elif name == "laboratory_tests":
            try:
                rows = json.loads(result_text or "{}").get("tests", [])
            except (json.JSONDecodeError, AttributeError):
                rows = []
            for row in rows if isinstance(rows, list) else []:
                if isinstance(row, dict) and row.get("requested"):
                    self._note(self.obtained if row.get("results") else self.unavailable, str(row["requested"]))

    @staticmethod
    def _note(items: list[str], label: str) -> None:
        if label.lower() not in {x.lower() for x in items}:
            items.append(label)

    def text(self) -> str:
        if not (self.obtained or self.unavailable):
            return ""
        return (f"Dr. Checklist ledger. Already obtained (do not repeat): {', '.join(self.obtained) or 'none'}. "
                f"Not recorded for this patient (do not re-request under other names): "
                f"{', '.join(self.unavailable) or 'none'}.\n")


@dataclass
class PanelState:
    round: int = 0
    evidence_rounds: int = 0      # rounds in which at least one observation was requested
    challenged: bool = False
    spent_usd: float = 0.0
    ledger: Ledger = field(default_factory=Ledger)


def first_prompt(history: str, panel: PanelSettings) -> str:
    return (f"Patient history:\n{history}\n\n"
            + round_header(1, panel, PanelState())
            + "Convene the panel. Order the first observations, then end with the panel notes and DECISION line.")


def round_header(number: int, panel: PanelSettings, state: PanelState) -> str:
    budget = (f" Estimated spend so far: ${state.spent_usd:,.0f} of ${panel.budget_usd:,.0f}."
              if panel.budget_usd is not None else f" Estimated spend so far: ${state.spent_usd:,.0f}.")
    return (f"[Orchestrator] Round {number} of at most {panel.max_rounds}. "
            f"Evidence rounds so far: {state.evidence_rounds}.{budget}\n" + state.ledger.text())


def next_prompt(decision: Decision, ordered: int, panel: PanelSettings, state: PanelState) -> str | None:
    """Return the next round's prompt, or None when the panel's diagnosis is accepted."""
    header = round_header(state.round + 1, panel, state)
    over_budget = panel.budget_usd is not None and state.spent_usd >= panel.budget_usd
    if decision.action == "diagnose":
        if over_budget:
            return None
        if state.evidence_rounds < panel.min_evidence_rounds:
            return header + (
                f"Dr. Checklist: only {state.evidence_rounds} evidence round(s) so far; the panel requires "
                f"{panel.min_evidence_rounds} before committing. Dr. Test-Chooser, order the observations "
                "that best separate the top of the differential.")
        if decision.confidence is None or decision.confidence < panel.confidence_threshold:
            return header + (
                f"Dr. Hypothesis reports confidence below {panel.confidence_threshold:.2f}. "
                "Order the observations that would raise or lower it most.")
        if panel.challenger_review and not state.challenged:
            state.challenged = True
            return header + (
                "Dr. Challenger review before commitment: state the strongest evidence against "
                f"'{decision.leading_diagnosis or 'the leading diagnosis'}' and the observation that could "
                "falsify it. If that observation is recorded but not yet obtained, order it now. If it is "
                "already obtained or not recorded for this patient, weigh only the evidence in hand (an "
                "unrecorded test is evidence neither for nor against) and give an updated DECISION line.")
        return None
    if over_budget:
        return header + ("Dr. Stewardship: the budget is exhausted. No further observations; "
                         "give the panel notes and a diagnose DECISION line.")
    if decision.action == "order_tests" and ordered == 0:
        return header + ("Dr. Checklist: no observation was ordered in the last round. If a recorded observation "
                         "not yet obtained could still change the differential, call the tool for it now; "
                         "otherwise the panel should decide on the evidence in hand with a diagnose DECISION line.")
    if decision.action == "missing":
        return header + ("Dr. Checklist: the round did not end with a valid DECISION line. Continue the "
                         "case and end with the panel notes and the DECISION line in the required form.")
    return header + ("Update the differential with the new findings, then take the next action.")


FINAL_PROMPT = ("[Orchestrator] The panel has concluded. Return only one JSON object with two string "
                'fields: {"diagnosis": "one most likely primary diagnosis", "treatment": "proposed treatment"}. '
                "Do not call tools and do not list differential diagnoses.")
