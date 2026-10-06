"""Prompts from the MAI-DxO paper: verbatim references and the runnable adaptations."""

import unittest
from pathlib import Path

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.orchestrator import load_panel, render_panel_prompt

PAPER = Path("src/clinical_skill_loop/agent/prompts/paper")


class PaperPromptTests(unittest.TestCase):
    def test_runnable_panel_prompt_keeps_every_persona_definition_verbatim(self):
        roles = [line for line in (PAPER / "mai-dxo-personas.txt").read_text().splitlines() if line.startswith("Dr. ")]
        self.assertEqual(len(roles), 5)
        prompt = Path("src/clinical_skill_loop/orchestrator/prompts/panel-mai-dxo.md").read_text()
        for role in roles:
            self.assertIn(role, prompt)
        self.assertIn("at most 5 questions", prompt)
        self.assertIn("at most 3 specific tests", prompt)

    def test_configs_load_and_render(self):
        panel = load_panel(Path("configs/orchestrator/panel-mai-dxo.toml"))
        self.assertEqual((panel.min_evidence_rounds, panel.workup_check, panel.challenger_review), (0, False, False))
        solve = load_config(Path("configs/orchestrator/solve-mai-dxo.toml"))
        rendered = render_prompt(render_panel_prompt(solve.prompt_template, panel), solve.agent)
        self.assertIn("certainty exceeds 0.85", rendered)
        self.assertNotIn("{{", rendered)
        baseline = load_config(Path("configs/sdbench-baseline.toml"))
        self.assertIn("You are a diagnostic assistant.", baseline.prompt_template)
        self.assertIn("ask_question", baseline.prompt_template)

    def test_figure4_reference_is_the_papers_text(self):
        text = (PAPER / "sdbench-baseline-figure4.txt").read_text()
        self.assertTrue(text.startswith("You are a diagnostic assistant. Order tests and ask patient questions"))
        self.assertIn("<diagnosis>Your diagnosis here</diagnosis>", text)


if __name__ == "__main__":
    unittest.main()
