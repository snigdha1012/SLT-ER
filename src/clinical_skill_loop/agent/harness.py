"""A fresh, restricted DeepSeek Harness runtime for every baseline case."""

import json
import sys
import time
import uuid
from collections import Counter
from pathlib import Path

from .tools import Observations
from .skills import snapshot
from .settings import HarnessSettings, render_prompt
from .patch import ALLOWED_TOOLS, baseline_patch


class StepBudgetExceeded(RuntimeError):
    pass


def run_case(observations: Observations, root: Path, endpoint: str,
             settings: HarnessSettings = HarnessSettings(),
             system_prompt: str | None = None) -> dict:
    from deepseek_harness import DeepSeekHarness

    root = root.resolve()
    root.mkdir(parents=True, exist_ok=False)
    (root / "workspace").mkdir()
    (root / "working-skills").mkdir()
    (root / "observations.json").write_text(json.dumps(observations.to_dict()))
    patch_path = root / "patch.yml"
    patch_path.write_text(json.dumps(baseline_patch(root, endpoint, settings, system_prompt), indent=2))
    (root / "prompt.md").write_text(render_prompt(system_prompt, settings), encoding="utf-8")
    before = snapshot(root / "working-skills", root / "skills-before")
    session_id = "case-" + uuid.uuid4().hex
    started = time.monotonic()
    events = []
    result = {"session_id": session_id, "endpoint": endpoint, "status": "error",
              "final_response": "", "finish_reason": None}
    with (root / "events.jsonl").open("w") as trace:
        def record(notification):
            event = notification.payload.get("event")
            if notification.method != "session.event" or not isinstance(event, dict):
                return
            events.append(event)
            trace.write(json.dumps(event) + "\n")
            trace.flush()
            if event["type"] == "request/header" and "tools" in event["data"]["header"]:
                visible = {t["name"] for t in event["data"]["header"]["tools"]}
                if visible != ALLOWED_TOOLS:
                    raise RuntimeError(f"Unexpected model tool catalog: {sorted(visible)}")
            if event["type"] == "step/start" and event["data"]["step"] > settings.max_steps:
                raise StepBudgetExceeded("Model step budget exhausted")
            if time.monotonic() - started > settings.timeout_seconds:
                raise TimeoutError("Case wall-time budget exhausted")

        try:
            with DeepSeekHarness(
                dsh_home=str(root / "home"), cwd=str(root / "workspace"), profile="sdk-minimal",
                patches=(str(patch_path),), provider="local-qwen", model=settings.model,
                reasoning_effort=settings.reasoning_effort, max_tokens=settings.max_tokens,
                env={"LOCAL_LLM_API_KEY": "local", "DSH_AGENTS_HOME": str(root / "empty-agents")},
                initialize_timeout_seconds=60, request_timeout_seconds=settings.timeout_seconds,
            ) as harness:
                output = harness.run("Patient history:\n" + observations.history,
                                     session_id=session_id, on_notification=record)
            result.update(final_response=output.final_response, finish_reason=output.finish_reason,
                          status="completed" if output.finish_reason == "completed" else "incomplete")
        except Exception as exc:
            result.update(error_type=type(exc).__name__, error=str(exc))
    after = snapshot(root / "working-skills", root / "skills-after")
    result.update(elapsed_seconds=round(time.monotonic() - started, 3),
                  skill_hash_before=before["tree_sha256"], skill_hash_after=after["tree_sha256"],
                  steps=sum(e["type"] == "step/start" for e in events),
                  tool_calls=dict(Counter(e["data"]["name"] for e in events if e["type"] == "tool/call")),
                  usage={key: sum(e["data"].get("usage", {}).get(key, 0) for e in events
                                  if e["type"] == "assistant/message")
                         for key in ("inputTokens", "outputTokens", "totalTokens")})
    if before != after:
        result.update(status="error", error="Baseline skills changed")
    (root / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
