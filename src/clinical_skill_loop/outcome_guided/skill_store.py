"""One reusable skill document built from expert instructions; the model is never fine-tuned."""

import json
from pathlib import Path

SKILL_NAME = "outcome-guided-diagnosis"
DESCRIPTION = "Reusable diagnostic lessons distilled from expert feedback on earlier abdominal-pain cases."
MAX_RULES = 12


def normalize(rule: str) -> str:
    return " ".join(rule.lower().split())


def load_rules(path: Path) -> list[str]:
    return json.loads(path.read_text()) if path.exists() else []


def add_rule(rules: list[str], instruction: str) -> list[str]:
    """Append a new instruction, dropping exact duplicates; keep the newest MAX_RULES."""
    instruction = " ".join(instruction.split())
    if not instruction or normalize(instruction) in {normalize(r) for r in rules}:
        return rules
    return (rules + [instruction])[-MAX_RULES:]


def render_skill(rules: list[str]) -> str:
    body = "\n".join(f"{i}. {rule}" for i, rule in enumerate(rules, 1))
    return f"---\nname: {SKILL_NAME}\ndescription: {json.dumps(DESCRIPTION)}\n---\n\n{body}\n"


def save(root: Path, rules: list[str]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "rules.json").write_text(json.dumps(rules, indent=2) + "\n")
    skill = root / "skills" / SKILL_NAME / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text(render_skill(rules), encoding="utf-8")
    return skill


def skills_text(rules: list[str]) -> str:
    return "\n".join(f"{i}. {rule}" for i, rule in enumerate(rules, 1))
