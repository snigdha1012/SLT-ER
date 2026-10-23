"""Expert feedback agent: critiques the student's reasoning against the reference diagnosis."""

import json
import re

from .llm import chat

EXPERT_PROMPT = """You are an expert physician supervising a student AI agent on a retrospective diagnosis task.
You receive the student's full attempt (the information it was given, each reasoning step, each tool call and result,
and its final answer) together with the reference diagnosis, which the student never saw.
Analyse the student's chain of thought. Identify specific errors (wrong inferences, misread findings, premature
closure, anchoring) and omissions (tests or examinations not requested, evidence ignored). Even if the final
diagnosis is correct, note weak or lucky reasoning. Suggest one useful improvement, then turn it into a reusable
instruction for FUTURE patients: general, actionable, one or two sentences, with no patient-specific details and no
mention of this case's identity. Reply with only a JSON object with these keys:
"verdict" ("correct" or "incorrect"), "errors" (list of strings), "omissions" (list of strings),
"suggested_improvement" (string), "reusable_instruction" (string, or "" if nothing generalizable)."""

KEYS = {"verdict", "errors", "omissions", "suggested_improvement", "reusable_instruction"}


def render_attempt(attempt: dict) -> str:
    lines = ["## Information given to the student", attempt["information_received"], "", "## Student trajectory"]
    for step in attempt["steps"]:
        lines.append(f"### Step {step['step']}")
        if step["reasoning"]:
            lines.append("Reasoning: " + step["reasoning"].strip())
        if step["content"]:
            lines.append("Message: " + step["content"].strip())
        for call in step["tool_calls"]:
            lines.append(f"Tool call: {call['name']} {json.dumps(call['arguments'])}")
            lines.append("Tool result: " + (call["result"] if isinstance(call["result"], str) else json.dumps(call["result"])))
    lines += ["", "## Student final answer", attempt["final_response"]]
    return "\n".join(lines)


def parse_feedback(text: str) -> dict:
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            value, _ = decoder.raw_decode(text, match.start())
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and KEYS <= value.keys():
            lists = all(isinstance(value[k], list) for k in ("errors", "omissions"))
            strings = all(isinstance(value[k], str) for k in ("verdict", "suggested_improvement", "reusable_instruction"))
            if lists and strings:
                return {k: value[k] for k in KEYS}
    raise ValueError("Expert did not return valid feedback JSON")


def run_expert(attempt: dict, reference_diagnosis: str, correct: bool, endpoint: str, model: str,
               max_tokens: int = 6144, retries: int = 2) -> dict:
    message = (render_attempt(attempt) + f"\n\n## Reference diagnosis (hidden from the student)\n{reference_diagnosis}\n"
               f"## Outcome\nThe student's final diagnosis was {'CORRECT' if correct else 'INCORRECT'}.")
    messages = [{"role": "system", "content": EXPERT_PROMPT}, {"role": "user", "content": message}]
    last = None
    for _ in range(retries + 1):
        reply = chat(endpoint, model, messages, max_tokens=max_tokens)
        try:
            return {**parse_feedback(reply["content"]), "expert_reasoning": reply["reasoning"]}
        except ValueError as exc:
            last = exc
    raise last
