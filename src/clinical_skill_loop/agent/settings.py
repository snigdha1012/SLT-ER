"""Agent budgets and prompt rendering, independent of the Harness runtime."""

from dataclasses import dataclass
from importlib.resources import files


@dataclass(frozen=True)
class HarnessSettings:
    model: str = "Qwen/Qwen3.8-27B-FP8"
    reasoning_effort: str | None = "low"
    max_tokens: int = 4096
    context_window: int = 16384
    max_steps: int = 20
    timeout_seconds: float = 900


def render_prompt(template: str | None, settings: HarnessSettings) -> str:
    if template is None:
        template = files("clinical_skill_loop.agent").joinpath("prompts/system.md").read_text(encoding="utf-8")
    if not template.strip():
        raise ValueError("System prompt must not be empty")
    return template.replace("{{max_steps}}", str(settings.max_steps))
