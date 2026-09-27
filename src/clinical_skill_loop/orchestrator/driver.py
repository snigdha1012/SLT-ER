"""Multi-round Harness driver: one session, one panel round per prompt, then a final answer turn."""

import json

from .costs import call_cost
from .panel import FINAL_PROMPT, PanelState, first_prompt, next_prompt, parse_decision
from .settings import PanelSettings


def _result_texts(events) -> dict[str, str]:
    texts = {}
    for event in events:
        if event.get("type") != "tool/result":
            continue
        for block in event.get("data", {}).get("message", {}).get("content", []):
            if isinstance(block, dict) and block.get("type") == "tool-result":
                texts[block.get("toolCallId")] = "".join(
                    part.get("text", "") for part in block.get("content", []) if isinstance(part, dict))
    return texts


def _round_calls(output) -> list[dict]:
    calls = []
    events = getattr(output, "events", None) or []
    results = _result_texts(events)
    for event in events:
        if event.get("type") != "tool/call":
            continue
        data = event.get("data", {})
        try:
            arguments = json.loads(data.get("arguments") or "{}")
        except json.JSONDecodeError:
            arguments = {}
        calls.append({"name": data.get("name"), "arguments": arguments, "result": results.get(data.get("callId")),
                      "cost_usd": call_cost(str(data.get("name")), arguments if isinstance(arguments, dict) else {})})
    return calls


class PanelDriver:
    """Drive run_session through the panel rounds; pass as `driver=` to run_case/run_session."""

    def __init__(self, panel: PanelSettings):
        self.panel = panel

    def __call__(self, harness, message: str, session_id: str, on_notification):
        history = message.removeprefix("Patient history:\n")
        state = PanelState()
        rounds = []
        prompt = first_prompt(history, self.panel)
        stop = "max_rounds"
        while state.round < self.panel.max_rounds:
            output = harness.run(prompt, session_id=session_id, on_notification=on_notification)
            state.round += 1
            calls = _round_calls(output)
            state.spent_usd += sum(c["cost_usd"] for c in calls)
            for call in calls:
                state.ledger.add(str(call["name"]), call["arguments"] if isinstance(call["arguments"], dict) else {},
                                 call["result"])
            if calls:
                state.evidence_rounds += 1
            decision = parse_decision(output.final_response)
            rounds.append({"round": state.round, "action": decision.action, "confidence": decision.confidence,
                           "leading_diagnosis": decision.leading_diagnosis,
                           "calls": [{k: c[k] for k in ("name", "arguments")} for c in calls],
                           "round_cost_usd": sum(c["cost_usd"] for c in calls)})
            if output.finish_reason != "completed":
                stop = f"turn_{output.finish_reason}"
                break
            prompt = next_prompt(decision, len(calls), self.panel, state)
            if prompt is None:
                stop = "accepted"
                break
        final = harness.run(FINAL_PROMPT, session_id=session_id, on_notification=on_notification)
        extra = {"orchestrator": {"rounds": rounds, "round_count": state.round,
                                  "evidence_rounds": state.evidence_rounds, "challenged": state.challenged,
                                  "stop_reason": stop, "estimated_cost_usd": state.spent_usd,
                                  "obtained": state.ledger.obtained, "unavailable": state.ledger.unavailable,
                                  "workup_nudges": state.workup_nudges,
                                  "workup_missing_at_end": state.ledger.missing_workup()}}
        return final, extra
