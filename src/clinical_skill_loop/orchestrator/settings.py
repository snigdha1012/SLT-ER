"""Panel budgets for the MAI-DxO-style orchestrator, loaded from a small TOML file."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class PanelSettings:
    max_rounds: int = 10              # order_tests rounds before a diagnosis is forced
    min_evidence_rounds: int = 2      # rounds that ordered observations before a diagnosis is accepted
    confidence_threshold: float = 0.85
    max_tests_per_round: int = 3
    challenger_review: bool = True    # one devil's-advocate round before the first accepted diagnosis
    budget_usd: float | None = None   # None = no-budget variant; otherwise Stewardship enforces it
    workup_check: bool = False        # Dr. Checklist blocks a diagnosis until the core workup is done
    max_workup_nudges: int = 2        # how many times the workup gate may send the panel back
    history_check: bool = False       # v3: the gate also requires at least one ask_question
    imaging_list_check: bool = False  # v3: the gate requires list_imaging and reading listed abdominal studies


def render_panel_prompt(template: str, panel: PanelSettings) -> str:
    return (template.replace("{{max_tests}}", str(panel.max_tests_per_round))
            .replace("{{confidence_threshold}}", f"{panel.confidence_threshold:.2f}"))


def load_panel(path: Path) -> PanelSettings:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(raw) != {"panel"}:
        raise ValueError("Orchestrator config must contain only a [panel] table")
    values = dict(raw["panel"])
    unknown = set(values) - {f.name for f in fields(PanelSettings)}
    if unknown:
        raise ValueError(f"Unknown panel settings: {sorted(unknown)}")
    panel = PanelSettings(**values)
    if not 1 <= panel.min_evidence_rounds <= panel.max_rounds:
        raise ValueError("Require 1 <= min_evidence_rounds <= max_rounds")
    if not 0 < panel.confidence_threshold <= 1:
        raise ValueError("confidence_threshold must be in (0, 1]")
    if panel.max_tests_per_round < 1:
        raise ValueError("max_tests_per_round must be positive")
    if (panel.history_check or panel.imaging_list_check) and not panel.workup_check:
        raise ValueError("history_check and imaging_list_check need workup_check")
    if panel.max_workup_nudges < 0:
        raise ValueError("max_workup_nudges must not be negative")
    if panel.budget_usd is not None and panel.budget_usd <= 0:
        raise ValueError("budget_usd must be positive when set")
    return panel
