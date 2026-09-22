"""Run post-answer reflection through the configured model and DeepSeek Harness."""

import json
import sys
from pathlib import Path

from ..agent.harness import run_session
from ..agent.patch import baseline_patch
from ..agent.settings import HarnessSettings

REFLECTION_TOOLS = {"mcp__feedback__read_case", "mcp__feedback__read_library", "mcp__feedback__list_history",
                    "mcp__feedback__validate_skills", "mcp__feedback__submit_skills"}


def reflection_patch(root, endpoint, settings, prompt):
    patch = baseline_patch(root, endpoint, settings, prompt)
    plugins = patch[-1]["insert"]
    plugins[:] = [plugin for plugin in plugins if plugin["id"] == "llm-local"]
    plugins.append({"id": "feedback-mcp", "name": "@deepseek-ai/dsh-mcp-client", "config": {
        "serverName": "feedback", "transport": "stdio", "command": sys.executable,
        "args": ["-m", "clinical_skill_loop.learning.feedback", str(root / "context.json")],
        "failOnStartupError": True}})
    return patch


def reflect(root: Path, endpoint: str, settings: HarnessSettings, prompt: str,
            cases: list[Path], library: Path) -> dict:
    root.mkdir(parents=True, exist_ok=False)
    context = {"cases": [str(p.resolve()) for p in cases], "library": str(library.resolve())}
    (root / "context.json").write_text(json.dumps(context, indent=2) + "\n")
    prediction = json.loads((cases[-1] / "prediction.json").read_text())
    message = (f"Reflect on completed training case at position {len(cases) - 1}. "
               "First read its full trajectory and the current library using the feedback tools. "
               "Library limits: 12 skills, 32000 UTF-8 bytes total. "
               "Use validate_skills and submit_skills to submit your decision, including no-change decisions. "
               "The score and gold diagnosis follow:\n" + json.dumps(prediction, indent=2))
    return run_session(root, endpoint, settings, prompt, message,
                       patch_factory=reflection_patch, allowed_tools=REFLECTION_TOOLS)
