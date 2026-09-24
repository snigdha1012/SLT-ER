#!/usr/bin/env python3
"""Publication figures for descriptive skill mechanisms; no model calls."""
import argparse
import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.lines import Line2D
import numpy as np

COLORS = {"GT": "#177E89", "binary": "#C55A35"}
RUN_LABELS = {"R01": "Learning run 1", "R02": "Learning run 2"}
NAMES = {"GT": "Gold diagnosis", "binary": "Correctness only"}
ARMS = ["R01-GT", "R02-GT", "R01-binary", "R02-binary"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--data", type=Path, default=Path("results/skill-mechanisms-data.json")
    )
    ap.add_argument(
        "--probes", type=Path, default=Path("results/skill-mechanisms-probes.json")
    )
    ap.add_argument("--output-dir", type=Path, default=Path("figures/skill-mechanisms"))
    a = ap.parse_args()
    payload = json.loads(a.data.read_text())
    d = payload["runs"]
    a.output_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "svg.fonttype": "none",
            "svg.hashsalt": "clinical-skill-mechanisms",
        }
    )

    def save(fig, name):
        fig.canvas.draw()
        for ext in ["png", "svg"]:
            destination = a.output_dir / f"{name}.{ext}"
            fig.savefig(
                destination,
                dpi=200,
                bbox_inches="tight",
                pad_inches=0.2,
                **({"metadata": {"Date": None}} if ext == "svg" else {}),
            )
            if ext == "svg":
                destination.write_text(
                    "\n".join(
                        line.rstrip() for line in destination.read_text().splitlines()
                    )
                    + "\n"
                )
        plt.close(fig)

    def style(ax):
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)

    def mean(arm, n, key):
        return (
            sum(d[arm]["evaluations"][f"{n}-{s}"]["summary"][key] for s in [0, 1]) / 2
        )

    fig, axs = plt.subplots(1, 3, figsize=(13.6, 3.7), layout="constrained")
    for arm in ARMS:
        rep, cond = arm.split("-")
        g = d[arm]["growth"]
        x = [0] + [r["training_cases"] for r in g]
        ls = "-" if rep == "R01" else "--"
        kw = {
            "color": COLORS[cond],
            "ls": ls,
            "label": f"{RUN_LABELS[rep]} · {NAMES[cond]}",
            "lw": 2,
        }
        axs[0].step(x, [0] + [r["skill_count"] for r in g], where="post", **kw)
        axs[1].step(x, [0] + [r["skill_bytes"] / 1000 for r in g], where="post", **kw)
        axs[2].step(x, [0] + [r["version_after"] for r in g], where="post", **kw)
    for ax, title, y in zip(
        axs,
        [
            "A  Library size reaches a ceiling",
            "B  Content keeps changing",
            "C  More updates do not imply better learning",
        ],
        [
            "Number of skills",
            "Skill text (thousand UTF-8 bytes)",
            "Published content changes",
        ],
    ):
        ax.set(title=title, xlabel="Training cases", ylabel=y, xlim=(0, 250))
        style(ax)
    axs[0].axhline(12, color="#777777", ls=":", lw=1)
    axs[0].set_ylim(0, 13)
    axs[0].legend(fontsize=8, loc="lower right")
    save(fig, "growth")
    fig, axs = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    ns = [50, 100, 150, 250]
    for ax, arm in zip(axs.flat, ARMS):
        correct = np.array([mean(arm, n, "correct") / 4 for n in ns])
        failed = np.array([mean(arm, n, "failed") / 4 for n in ns])
        wrong = 100 - correct - failed
        xpos = np.arange(4)
        ax.bar(
            xpos, correct, color=COLORS[arm.split("-")[1]], label="Correct (arm color)"
        )
        ax.bar(
            xpos, wrong, bottom=correct, color="#CBD3D8", label="Completed, incorrect"
        )
        ax.bar(
            xpos,
            failed,
            bottom=correct + wrong,
            color="#762A83",
            label="Failed / incomplete",
        )
        ax.axhline(80.75, color="#333333", ls="--", lw=1, label="Empty library: 80.75%")
        for i, c in enumerate(correct):
            ax.text(
                i,
                c - 3.5,
                f"{c:.3f}%",
                ha="center",
                va="top",
                color="white",
                fontweight="bold",
                fontsize=10,
            )
        ax.set(
            title=" · ".join((RUN_LABELS[arm.split("-")[0]], NAMES[arm.split("-")[1]])),
            xticks=xpos,
            xticklabels=ns,
            ylim=(0, 103),
            ylabel="Share of all holdout sessions (%)",
            xlabel="Training cases",
        )
        style(ax)
    handles, labels = axs[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=4, fontsize=9)
    save(fig, "outcomes")
    metrics = [
        ("with_successful_skill_load", "Cases that read at least one skill (%)", 0.25),
        ("mean_skill_loads", "Skill-file reads per case", 1),
        ("with_repeated_load", "Cases reading the same skill repeatedly (%)", 0.25),
        ("mean_steps", "Model turns per case", 1),
        ("mean_input_tokens", "Total input tokens per case (thousands)", 0.001),
        ("with_unknown_tool", "Cases with invalid tool-name calls (%)", 0.25),
    ]
    fig, axs = plt.subplots(2, 3, figsize=(15, 8), layout="constrained")
    for ax, (key, title, factor) in zip(axs.flat, metrics):
        for arm in ARMS:
            rep, cond = arm.split("-")
            ax.plot(
                ns,
                [mean(arm, n, key) * factor for n in ns],
                marker="o" if rep == "R01" else "s",
                ls="-" if rep == "R01" else "--",
                color=COLORS[cond],
                label=f"{RUN_LABELS[rep]} · {NAMES[cond]}",
                lw=2,
                ms=4,
            )
        ax.set(title=title, xlabel="Training cases", xticks=ns)
        style(ax)
    legend = [
        Line2D([], [], color=COLORS["GT"], lw=3, label="Teal: gold diagnosis feedback"),
        Line2D([], [], color=COLORS["binary"], lw=3, label="Orange: correctness-only feedback"),
        Line2D([], [], color="#52616D", lw=2, ls="-", marker="o",
               label="Solid + circles: learning run 1"),
        Line2D([], [], color="#52616D", lw=2, ls="--", marker="s",
               label="Dashed + squares: learning run 2"),
    ]
    fig.legend(handles=legend, loc="outside lower center", ncol=2,
               fontsize=9, handlelength=3.5, columnspacing=3)
    save(fig, "usage")
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    classes = ["appendicitis", "cholecystitis", "diverticulitis", "pancreatitis"]
    sizes = [178, 81, 46, 95]
    for ax, rep in zip(axs, ["R01", "R02"]):
        vals = [
            [
                sum(r["class_correct"][c] for r in payload["baseline"])
                / (2 * size)
                * 100
                for c, size in zip(classes, sizes)
            ]
        ]
        labels = ["Empty library"]
        for cond in ["GT", "binary"]:
            for n in ns:
                vals.append(
                    [
                        sum(
                            d[f"{rep}-{cond}"]["evaluations"][f"{n}-{s}"]["summary"][
                                "class_correct"
                            ][c]
                            for s in [0, 1]
                        )
                        / (2 * size)
                        * 100
                        for c, size in zip(classes, sizes)
                    ]
                )
                labels.append(f"{NAMES[cond]} · {n}")
        im = ax.imshow(vals, vmin=35, vmax=100, cmap="YlGnBu", aspect="auto")
        for i, row in enumerate(vals):
            for j, v in enumerate(row):
                ax.text(
                    j,
                    i,
                    f"{v:.1f}",
                    ha="center",
                    va="center",
                    color="white" if v > 67 else "#162029",
                    fontsize=9,
                )
        ax.set(
            yticks=range(9),
            yticklabels=labels,
            xticks=range(4),
            xticklabels=[
                "Appendicitis\n(n=178)",
                "Cholecystitis\n(n=81)",
                "Diverticulitis\n(n=46)",
                "Pancreatitis\n(n=95)",
            ],
            title=f"{RUN_LABELS[rep]}: class accuracy (%)",
        )
        ax.axhline(0.5, color="white", lw=3)
        ax.axhline(4.5, color="white", lw=3)
        ax.tick_params(axis="x", labelsize=9)
    fig.colorbar(im, ax=axs, shrink=0.8, label="Correct / all patients in class (%)")
    save(fig, "classes")
    fig, ax = plt.subplots(figsize=(7.7, 4.8), layout="constrained")
    points = []
    offsets = [(10, -8), (-5, -35), (-98, 10), (12, 6)]
    for n, offset in zip(ns, offsets):
        summaries = [
            d["R02-binary"]["evaluations"][f"{n}-{s}"]["summary"] for s in [0, 1]
        ]
        true_positive = sum(s["class_correct"]["pancreatitis"] for s in summaries)
        predicted = sum(
            row.get("pancreatitis", 0)
            for s in summaries
            for row in s["prediction_by_true_label"].values()
        )
        recall, precision = true_positive / 190 * 100, true_positive / predicted * 100
        points.append((recall, precision))
        ax.scatter(recall, precision, s=80, color=COLORS["binary"], zorder=3)
        ax.annotate(
            f"{n} cases\nR {recall:.1f}% · P {precision:.1f}%",
            (recall, precision),
            xytext=offset,
            textcoords="offset points",
            fontsize=10,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9},
        )
    for start, end in zip(points, points[1:]):
        ax.annotate(
            "",
            xy=end,
            xytext=start,
            arrowprops={
                "arrowstyle": "->",
                "color": "#8D9AA5",
                "lw": 1.5,
                "shrinkA": 8,
                "shrinkB": 8,
            },
            zorder=1,
        )
    ax.set(
        xlim=(30, 100),
        ylim=(70, 103),
        xlabel="Recall: fraction of true pancreatitis sessions found (%)",
        ylabel="Precision: fraction of pancreatitis predictions correct (%)",
        title="Learning run 2: correctness-only trades precision for recall",
    )
    ax.grid(alpha=0.18)
    save(fig, "precision-recall")
    t = d["R02-binary"]["transitions"]["150-250"]
    matrix = np.array(
        [
            [t.get(a + "->" + b, 0) for b in ["correct", "wrong", "failed"]]
            for a in ["correct", "wrong", "failed"]
        ]
    )
    fig, axs = plt.subplots(
        1,
        2,
        figsize=(10, 4.2),
        layout="constrained",
        gridspec_kw={"width_ratios": [1.15, 1]},
    )
    axs[0].imshow(matrix, cmap="Blues", vmin=0, vmax=max(matrix.flat))
    labs = ["Correct", "Completed, wrong", "Failed"]
    for i in range(3):
        for j in range(3):
            axs[0].text(
                j,
                i,
                str(matrix[i, j]),
                ha="center",
                va="center",
                color="white" if matrix[i, j] > 350 else "#162029",
                fontsize=17,
            )
    axs[0].set(
        xticks=range(3),
        xticklabels=labs,
        yticks=range(3),
        yticklabels=labs,
        xlabel="250-case library (v91)",
        ylabel="150-case library (v55)",
        title="A  Same patient + inference seed\n800 paired sessions, 400 distinct patients",
    )
    vals = [
        -t.get("correct->failed", 0),
        -t.get("correct->wrong", 0),
        t.get("wrong->correct", 0),
        sum(matrix[:, 0]) - sum(matrix[0, :]),
    ]
    axs[1].bar(range(4), vals, color=["#762A83", "#C55A35", "#177E89", "#354A5F"])
    for i, v in enumerate(vals):
        axs[1].text(
            i,
            v + (2 if v >= 0 else -2),
            f"{v:+d}",
            ha="center",
            va="bottom" if v >= 0 else "top",
            fontweight="bold",
        )
    axs[1].axhline(0, color="#777", lw=0.8)
    axs[1].set(
        xticks=range(4),
        xticklabels=[
            "Correct\n→ failed",
            "Correct\n→ wrong",
            "Wrong\n→ correct",
            "Net correct\nchange",
        ],
        ylabel="Change in correct sessions",
        title="B  Execution losses outweigh\nnet changes among completed answers",
        ylim=(-63, 65),
    )
    style(axs[1])
    save(fig, "transitions")

    # Absolute deficits versus empty skills, not changes from the previous checkpoint.
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.8), layout="constrained")
    classes = ["appendicitis", "cholecystitis", "diverticulitis", "pancreatitis"]
    baseline = sum(r["correct"] for r in payload["baseline"])
    for ax, (arm, n) in zip(axs, [("R01-binary", 250), ("R02-binary", 50), ("R02-binary", 100)]):
        summaries = [d[arm]["evaluations"][f"{n}-{s}"]["summary"] for s in [0, 1]]
        correct = sum(s["correct"] for s in summaries)
        failed = sum(s["failed"] for s in summaries)
        delta = [sum(s["class_correct"][c] for s in summaries) -
                 sum(s["class_correct"][c] for s in payload["baseline"]) for c in classes]
        assert sum(delta) == correct - baseline
        ax.barh(range(4), delta, color="#C45A21")
        ax.axvline(0, color="#52616D", lw=1)
        for i, v in enumerate(delta):
            ax.text(v + (1.5 if v >= 0 else -1.5), i, f"{v:+d}",
                    va="center", ha="right" if v < 0 else "left")
        ax.set(yticks=range(4), yticklabels=[c.capitalize() for c in classes],
               xlim=(-65, 48), xlabel="Net correct answers versus empty skills",
               title=f"{RUN_LABELS[arm.split('-')[0]]} · {n} cases\n"
                     f"{correct / 8:.3f}% accuracy; deficit {(correct-baseline)/8:.3f} pp")
        ax.invert_yaxis()
        ax.text(0, -0.32, f"Unfinished: {failed}/800\nIf all were fixed: {(correct+failed)/8:.3f}% < 80.750%",
                transform=ax.transAxes, fontsize=10, color="#354A5F")
    fig.suptitle("Below-baseline correctness-only libraries: losses differ by disease\n"
                 "800 attempts on the same 400 patients · orange bars show signed changes", fontsize=13)
    save(fig, "below-baseline")

    if a.probes.exists():
        groups = [
            g for g in json.loads(a.probes.read_text())["groups"] if "conditions" in g
        ]
        fig, axs = plt.subplots(
            len(groups),
            3,
            figsize=(12.5, 3.8 * len(groups)),
            layout="constrained",
            squeeze=False,
        )
        names = {
            "intact": "Intact",
            "without-procedural-trio": "Remove\nprocedural trio",
            "without-skill-usage-protocol": "Remove\nprotocol only",
            "gt-v44-intact": "Intact",
            "gt-v44-without-lipase-rule": "Remove\nlipase rule",
        }
        for row, g in enumerate(groups):
            cs = g["conditions"]
            binary = cs[0]["condition"] == "intact"
            title = "Learning run 2 · Correctness-only v91" if binary else "Learning run 1 · GT v44"
            color = COLORS["binary" if binary else "GT"]
            labels = [names[c["condition"]] for c in cs]
            for ax, key, factor, label in zip(
                axs[row],
                ["correct", "failed", "mean_input_tokens"],
                [0.25, 1, 0.001],
                [
                    "Accuracy (%)",
                    "Failed / incomplete (of 400)",
                    "Total input tokens per case (thousands)",
                ],
            ):
                vals = [c["summary"][key] * factor for c in cs]
                ax.bar(
                    range(len(cs)),
                    vals,
                    color=["#8D9AA5"] + [color] * (len(cs) - 1),
                    width=0.62,
                )
                for i, v in enumerate(vals):
                    ax.text(
                        i,
                        v + max(vals + [1]) * 0.02,
                        f"{v:.2f}" if key != "failed" else str(int(v)),
                        ha="center",
                        fontsize=11,
                        fontweight="bold",
                    )
                ax.set(
                    xticks=range(len(cs)),
                    xticklabels=labels,
                    ylabel=label,
                    title=f"{title}\n{label}",
                    ylim=(0, 105 if key == "correct" else max(max(vals) * 1.2, 1.2)),
                )
                if key == "failed":
                    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
                style(ax)
        fig.suptitle(
            "Post-hoc frozen-library probes · seed 0 · same reused 400 holdouts per condition",
            fontsize=13,
        )
        save(fig, "probes")


if __name__ == "__main__":
    main()
