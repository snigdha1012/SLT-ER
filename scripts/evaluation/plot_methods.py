"""Plot all current method curves with matplotlib; run from any directory.

Self-update data: results/skills/checkpoints.json.
Other published scores: results/stronger-editor.md and results/experience.md.
Historical 16K-to-64K runs use a different protocol and are excluded.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]


def main():
    records = json.loads((ROOT / "results/skills/checkpoints.json").read_text())
    series = []
    for name, label, color, marker, linestyle in [
        ("self-update-gold", "Self-update · GT · learning run 1", "#087F8C", "o", "-"),
        ("self-update-gold-r02", "Self-update · GT · learning run 2", "#087F8C", "s", "--"),
        ("self-update-correctness-only", "Self-update · correctness only · learning run 1", "#C45A21", "o", "-"),
        ("self-update-correctness-only-r02", "Self-update · correctness only · learning run 2", "#C45A21", "s", "--"),
    ]:
        rows = sorted((r for r in records if r["experiment"] == name),
                      key=lambda r: r["training_cases"])
        points = []
        for r in rows:
            evaluations = sorted(r["evaluations"], key=lambda e: e["seed"])
            assert [e["seed"] for e in evaluations] == [0, 1]
            assert all(e["cases"] == 400 for e in evaluations)
            points.append((r["training_cases"], [100 * e["correct"] / e["cases"] for e in evaluations]))
        assert [x for x, _ in points] == [50, 100, 150, 250]
        series.append((label, color, marker, linestyle, points))
    # Published counts; every point has both inference seeds.
    qwen = json.loads((ROOT / "results/qwen38-feedback.json").read_text())
    qwen_correctness_run2 = json.loads((ROOT / "results/qwen38-correctness-only-run2.json").read_text())
    assert qwen_correctness_run2["target_reached"] and not qwen_correctness_run2["pending_checkpoints"]
    for row in qwen_correctness_run2["checkpoints"]:
        assert [run["seed"] for run in row["runs"]] == [0, 1]
    series.extend([
        ("Qwen3.8-27B update · GT · learning run 1", "#7755A3", "D", "-",
         [(100, [357 / 4, 365 / 4]), (250, [354 / 4, qwen["gold_250_seed1"]["correct"] / 4])]),
        ("Qwen3.8-27B update · GT · learning run 2", "#7755A3", "s", "--",
         [(r["training_cases"], [e["correct"] / 4 for e in r["evaluations"]])
          for r in qwen["gold_learning_run2"]["checkpoints"]]),
        ("Qwen3.8-27B update · correctness only · run 1", "#9B6528", "v", "-",
         [(r["training_cases"], [e["correct"] / 4 for e in r["evaluations"]])
          for r in qwen["checkpoints"]]),
        ("Qwen3.8-27B update · correctness only · run 2", "#9B6528", "s", "--",
         [(r["training_cases"], [e["summary"]["correct"] / 4 for e in r["runs"]])
          for r in qwen_correctness_run2["checkpoints"]]),
        ("Case retrieval · gold diagnosis", "#2875BA", "^", "-",
         [(100, [364 / 4, 364 / 4]), (200, [363 / 4, 363 / 4])]),
    ])
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "svg.fonttype": "none", "svg.hashsalt": "method-curves"})
    fig, ax = plt.subplots(figsize=(13, 8.5))
    fig.subplots_adjust(left=.09, right=.96, top=.69, bottom=.21)
    fig.text(.09, .945, "Learning curves across methods", fontsize=18, weight="bold")
    fig.text(.09, .895, "Diagnosis model: Qwen3-30B-A3B-Instruct-2507-FP8 · same 400 holdout patients",
             fontsize=11, color="#52616D")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E4E9ED")
    ax.axhline(80.75, color="#667580", linestyle=(0, (5, 4)), linewidth=1.2)
    ax.text(244, 81.03, "Empty skills: 80.75%", color="#52616D", ha="right", fontsize=10)
    for label, color, marker, linestyle, points in series:
        means = [sum(scores) / len(scores) for _, scores in points]
        for i in range(len(points) - 1):
            left, right = points[i], points[i + 1]
            # Dots only mark the segment ending at a single-seed result.
            ax.plot([left[0], right[0]], means[i:i + 2], color=color,
                    linestyle=":" if len(right[1]) == 1 else linestyle, linewidth=2)
        for (x, scores), y in zip(points, means):
            ax.scatter(x, y, marker=marker, s=68, edgecolor=color,
                       facecolor=color if len(scores) == 2 else "white", linewidth=1.8, zorder=4)
        ax.plot([], [], color=color, marker=marker, linestyle=linestyle, label=label, linewidth=2)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(.08, .855),
               ncol=2, frameon=False, fontsize=10.5, handlelength=3.5)
    ax.set(xlim=(30, 275), ylim=(73.5, 94), xticks=[50, 100, 150, 200, 250],
           yticks=[74, 78, 82, 86, 90, 94], xlabel="Training cases seen",
           ylabel="Holdout diagnosis accuracy (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#CBD3DA")
    ax.tick_params(length=0, pad=8)
    fig.text(.09, .13, "Self-update: solid + circles = learning run 1; dashed + squares = learning run 2.", fontsize=10, color="#52616D")
    fig.text(.09, .095, "All markers: two-inference-seed means. Qwen3.8 GT: solid diamonds = run 1; dashed squares = run 2.", fontsize=10, color="#52616D")
    fig.text(.09, .06, "Qwen3.8 correctness-only: brown solid triangles = run 1; brown dashed squares = run 2.", fontsize=10, color="#52616D")
    fig.text(.09, .025, "Lines connect measured endpoints. Learning run 1's 50/150-case checks were retrospective.", fontsize=10, color="#52616D")
    for extension in ("png", "svg"):
        path = ROOT / f"figures/method-learning-curves.{extension}"
        fig.savefig(path, dpi=180, facecolor="white", metadata={"Date": None} if extension == "svg" else None)
        if extension == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    main()
