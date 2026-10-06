"""Minimal OpenAI-compatible chat call used by the benchmark's Gatekeeper, cost lookup and Judge."""

import json
import re
from importlib.resources import files
from urllib.request import Request, urlopen


def prompt(name: str) -> str:
    return files("clinical_skill_loop.sdbench").joinpath(f"prompts/{name}.md").read_text(encoding="utf-8")


def chat(endpoint: str, model: str, system: str, user: str, max_tokens: int = 400, timeout: float = 120) -> str:
    payload = {"model": model, "temperature": 0, "max_tokens": max_tokens,
               "chat_template_kwargs": {"enable_thinking": False},
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    request = Request(endpoint.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return (json.load(response)["choices"][0]["message"].get("content") or "").strip()


def json_object(text: str) -> dict:
    """The first JSON object in a reply; ValueError when there is none."""
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not match:
        raise ValueError("no JSON object in reply")
    value = json.loads(match.group(0))
    if not isinstance(value, dict):
        raise ValueError("reply is not a JSON object")
    return value
