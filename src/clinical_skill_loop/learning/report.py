"""Generate a local, linked experiment index from saved artifacts."""

import difflib
import json
from pathlib import Path


def write_index(root: Path, steps: list[dict]) -> None:
    lines = ["# Sequential skill-learning run", "",
             "[Manifest](manifest.json) · [Solve prompt](solve-prompt.md) · "
             "[Reflection prompt](reflection-prompt.md) · [Step records](steps.json)", "",
             "Each row is one completed training case. Versions change only when skill content changes.", "",
             "| Case | Correct | Skills before → after | Update | Solve | Reflection | Changes |",
             "| ---: | :---: | --- | --- | --- | --- | --- |"]
    for row in steps:
        position = row["position"]
        prefix = f"steps/{position:04d}"
        before, after = row["version_before"], row["version_after"]
        lines.append(f"| {position + 1} | {row['correct']} | [v{before}](skills/v{before}/skills/) → "
                     f"[v{after}](skills/v{after}/skills/) | {row['update_status']} | "
                     f"[prompt]({prefix}/solve/prompt.md), [tools]({prefix}/solve/tools.json), "
                     f"[trace]({prefix}/solve/trajectory.json), [score]({prefix}/solve/prediction.json) | "
                     f"[prompt]({prefix}/reflection/prompt.md), [tools]({prefix}/reflection/tools.json), "
                     f"[trace]({prefix}/reflection/events.jsonl), [decision]({prefix}/reflection/result.json), "
                     f"[attempts]({prefix}/reflection/attempts/) | "
                     f"[diff]({prefix}/skills.diff) |")
    lines.extend(["", "## Checkpoints", "", "[Evaluation plan](checkpoints.json)", "",
                  "Empty libraries reuse the existing baseline; duplicate library hashes share one holdout evaluation.", ""])
    (root / "index.md").write_text("\n".join(lines), encoding="utf-8")


def write_diff(before: Path, after: Path, output: Path) -> None:
    paths = {p.relative_to(before) for p in before.rglob("SKILL.md")} | {
        p.relative_to(after) for p in after.rglob("SKILL.md")}
    lines = []
    for relative in sorted(paths):
        a, b = before / relative, after / relative
        lines.extend(difflib.unified_diff(a.read_text().splitlines(True) if a.exists() else [],
                                         b.read_text().splitlines(True) if b.exists() else [],
                                         fromfile=f"before/{relative}", tofile=f"after/{relative}"))
    output.write_text("".join(lines) or "No skill changes.\n", encoding="utf-8")
