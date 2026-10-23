"""Minimal loopback OpenAI-compatible chat client with tool calling and reasoning capture."""

import json
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener


def chat(endpoint: str, model: str, messages: list[dict], *, tools: list[dict] | None = None,
         max_tokens: int = 4096, temperature: float = 0.6, thinking: bool = True,
         timeout: float = 900) -> dict:
    """Return the assistant message (content, tool_calls, reasoning) and usage."""
    parsed = urlsplit(endpoint)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Outcome-guided runs require a local inference endpoint")
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens,
               "temperature": temperature, "chat_template_kwargs": {"enable_thinking": thinking}}
    if tools:
        payload["tools"] = tools
    request = Request(endpoint.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(request, timeout=timeout) as response:
        result = json.load(response)
    choice = result["choices"][0]
    message = choice["message"]
    return {"content": message.get("content") or "",
            "reasoning": message.get("reasoning_content") or message.get("reasoning") or "",
            "tool_calls": message.get("tool_calls") or [],
            "finish_reason": choice.get("finish_reason"), "usage": result.get("usage", {})}
