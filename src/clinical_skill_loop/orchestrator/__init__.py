"""MAI-DxO-style diagnostic orchestrator (Nori et al., 2025, arXiv:2506.22405).

A virtual panel (Hypothesis, Test-Chooser, Challenger, Stewardship, Checklist)
works the case in rounds inside one Harness session. Each round orders
observations or proposes a diagnosis; the orchestrator accepts a diagnosis only
after enough evidence rounds, above a confidence threshold, and after one
Challenger review. Use with the baseline runner via --orchestrator.
"""

from .driver import PanelDriver
from .settings import PanelSettings, load_panel, render_panel_prompt

__all__ = ["PanelDriver", "PanelSettings", "load_panel", "render_panel_prompt"]
