"""Hidden-history Gatekeeper, after SDBench (Nori et al., 2025).

The agent starts from a short opening of the recorded history of present illness and learns
the rest by asking questions. Answers are sentences copied verbatim from the record: the
Gatekeeper model only chooses which sentence numbers answer a question, so it cannot invent
findings or reveal anything outside the history. Without a model, or when its reply is
unusable, a keyword match chooses the sentences instead.
"""

import json
import re
from urllib.request import Request, urlopen

# A sentence ends at . ! or ? before a capital, digit, "_" (de-identified name) or "(", except after
# titles and common abbreviations (MIMIC histories open with "Mr. ___" / "Ms. ___").
_SPLIT = re.compile(r"(?<=[.!?])(?<!\bMr\.)(?<!\bMs\.)(?<!\bMrs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bvs\.)"
                    r"(?<!\bNo\.)(?<!\be\.g\.)(?<!\bi\.e\.)\s+(?=[A-Z0-9_(])")
OPENING_MIN_WORDS = 12        # the opening grows sentence by sentence until it has this many words,
OPENING_MAX_SENTENCES = 2     # but never more than this many sentences
MAX_ANSWER_SENTENCES = 3
NOT_DOCUMENTED = "Not documented in the recorded history."
_STOPWORDS = {"what", "when", "where", "which", "does", "have", "with", "there", "patient", "about", "were",
              "that", "this", "your", "they", "their", "from", "been", "history", "any", "how", "long", "did"}


def sentences(history: str) -> list[str]:
    return [s.strip() for s in _SPLIT.split(re.sub(r"\s+", " ", history).strip()) if s.strip()]


def opening_count(parts: list[str]) -> int:
    words = taken = 0
    for part in parts[:OPENING_MAX_SENTENCES]:
        taken += 1
        words += len(part.split())
        if words >= OPENING_MIN_WORDS:
            break
    return taken


def case_message(history: str) -> str:
    """The first user message of a case: the opening only, plus how to learn the rest."""
    parts = sentences(history)
    opening = " ".join(parts[:opening_count(parts)]) or "No history was recorded."
    return ("Patient presentation (a brief opening; the rest of the history is hidden):\n" + opening
            + "\n\nUse the ask_question tool to learn more of the recorded history, and the "
              "physical_examination, laboratory_tests, list_imaging and imaging tools for observations.")


class Gatekeeper:
    def __init__(self, history: str, endpoint: str | None = None, model: str | None = None,
                 timeout: float = 60):
        self.parts = sentences(history)
        self.endpoint, self.model, self.timeout = endpoint, model, timeout
        self.calls = []

    def ask(self, question: str) -> dict:
        question = (question or "").strip()
        chosen, method = (self._select_with_model(question), "gatekeeper") if self.endpoint else (None, "")
        if chosen is None:
            chosen, method = self._select_with_keywords(question), "keywords"
        self.calls.append({"question": question, "sentences": chosen, "method": method})
        if not chosen:
            return {"question": question, "answer": NOT_DOCUMENTED}
        return {"question": question, "answer": [self.parts[i] for i in chosen]}

    def _select_with_model(self, question: str) -> list[int] | None:
        numbered = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(self.parts))
        payload = {"model": self.model, "temperature": 0, "max_tokens": 64,
                   "chat_template_kwargs": {"enable_thinking": False},
                   "messages": [
                       {"role": "system", "content": (
                           "You are the gatekeeper of a clinical case. You see the patient's recorded history as "
                           "numbered sentences. Return the numbers of the sentences that directly answer the "
                           f"clinician's question, at most {MAX_ANSWER_SENTENCES}, as JSON "
                           '{"sentences": [numbers]}, or {"sentences": []} if none does. '
                           "Never answer in your own words.")},
                       {"role": "user", "content": f"History:\n{numbered}\n\nQuestion: {question}"}]}
        try:
            request = Request(self.endpoint.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=self.timeout) as response:
                text = json.load(response)["choices"][0]["message"].get("content") or ""
            value = json.loads(re.search(r"\{.*\}", text, re.DOTALL).group(0))
            numbers = value["sentences"]
            if not isinstance(numbers, list):
                return None
            chosen = sorted({int(n) - 1 for n in numbers if isinstance(n, (int, str)) and str(n).strip().isdigit()})
            return [i for i in chosen if 0 <= i < len(self.parts)][:MAX_ANSWER_SENTENCES]
        except Exception:
            return None

    def _select_with_keywords(self, question: str) -> list[int]:
        words = {w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in _STOPWORDS}
        scored = [(len(words & set(re.findall(r"[a-z]{4,}", s.lower()))), i) for i, s in enumerate(self.parts)]
        best = sorted((score, -i) for score, i in scored if score > 0)[::-1][:MAX_ANSWER_SENTENCES]
        return sorted(-i for _, i in best)
