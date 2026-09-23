"""Plot published feedback checkpoints: python scripts/evaluation/plot_feedback.py.

Requires matplotlib (tested with 3.10.1). Reads the public checkpoint records;
no clinical data, local runs, or GPU is needed. Outputs PNG and SVG in figures/.
"""

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
CHECKPOINTS = [50, 100, 150, 250]
BASELINE = 80.75  # Matched empty-skill repeat; see results/baselines.md.
CONDITIONS = [
    ("self-update-gold", "Gold diagnosis feedback", "#087F8C"),
    ("self-update-correctness-only", "Correctness-only", "#C45A21"),
]


def main():
    records = json.loads((ROOT / "results/skills/checkpoints.json").read_text())
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "svg.fonttype": "none", "svg.hashsalt": "feedback-curve"})
    fig, ax = plt.subplots(figsize=(11, 6.8))
    fig.subplots_adjust(left=.09, right=.96, top=.76, bottom=.24)
    fig.text(.09, .945, "Feedback and skill-learning performance",
             fontsize=17, weight="bold", color="#182B3A")
    fig.text(.09, .898, "Self-updated skills · Qwen3-30B-A3B-Instruct-2507-FP8 · fixed model weights",
             fontsize=11, color="#52616D")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E4E9ED", linewidth=.8)
    ax.axhline(BASELINE, color="#667580", linestyle=(0, (5, 4)), linewidth=1.3)
    ax.text(244, BASELINE + .22, "Empty skills: 80.75%", ha="right", color="#52616D", fontsize=10)
    legend = []
    for experiment, label, color in CONDITIONS:
        rows = {r["training_cases"]: r for r in records if r["experiment"] == experiment}
        means = []
        for x in CHECKPOINTS:
            evaluations = rows.get(x, {}).get("evaluations", [])
            complete = len(evaluations) == 2 and {e["seed"] for e in evaluations} == {0, 1}
            means.append(sum(e["correct"] / e["cases"] * 100 for e in evaluations) / 2
                         if complete else float("nan"))
            for e in evaluations:
                assert e["cases"] == 400
                assert abs(e["accuracy"] - e["correct"] / e["cases"]) < 1e-9
                ax.scatter(x, e["accuracy"] * 100, marker="_" if e["seed"] == 0 else "x",
                           s=70 if e["seed"] == 0 else 25, color=color, alpha=.7, zorder=4)
            if complete:
                y = means[-1]
                ax.scatter(x, y, s=72, marker="o", facecolor="white" if x in (50, 150) else color,
                           edgecolor=color, linewidth=2, zorder=5)
                offset = -25 if experiment == "self-update-gold" and x == 100 else 15
                ax.annotate(f"{y:.3f}%", (x, y), xytext=(0, offset), textcoords="offset points",
                            ha="center", color=color, weight="bold", fontsize=10)
        # Connect measured means; dashed segments span unreported checkpoints.
        measured = [i for i, mean in enumerate(means) if math.isfinite(mean)]
        for left, right in zip(measured, measured[1:]):
            ax.plot([CHECKPOINTS[left], CHECKPOINTS[right]], [means[left], means[right]],
                    color=color, linewidth=2.1, zorder=3,
                    linestyle="--" if right > left + 1 else "-")
        legend.append(Line2D([], [], color=color, marker="o", label=label, linewidth=2))
    legend.extend([
        Line2D([], [], color="#52616D", marker="_", linestyle="none", markersize=10, label="Seed 0"),
        Line2D([], [], color="#52616D", marker="x", linestyle="none", label="Seed 1"),
    ])
    fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(.08, .866), frameon=False, ncol=4)
    ax.set(xlim=(30, 270), ylim=(77.5, 94), xticks=CHECKPOINTS,
           yticks=[78, 82, 86, 90, 94], ylabel="Holdout diagnosis accuracy (%)",
           xlabel="Training cases seen before freezing the skill library")
    ax.set_xticklabels(["50*", "100", "150*", "250"])
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#CBD3DA")
    ax.tick_params(length=0, pad=9)
    fig.text(.09, .125, "Circles: two-seed means. Small marks: individual seeds, not confidence intervals.",
             fontsize=10, color="#52616D")
    fig.text(.09, .085, "* Open circles: retrospective checkpoints. Dashed connector: no intermediate measurement.",
             fontsize=10, color="#52616D")
    fig.text(.09, .045, "Same 400 holdout patients at every point; one learning trajectory per condition.",
             fontsize=10, color="#52616D")
    output = ROOT / "figures"
    output.mkdir(exist_ok=True)
    fig.savefig(output / "feedback-learning-curve.png", dpi=180, facecolor="white")
    fig.savefig(output / "feedback-learning-curve.svg", facecolor="white", metadata={"Date": None})
    svg = output / "feedback-learning-curve.svg"
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    main()
