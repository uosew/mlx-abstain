"""Render the README figures from checked-in CSVs. No MLX device needed."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

OUT = Path("results")
INK, GRAY, TEAL, ORANGE, BLUE, GRID = (
    "#112943",
    "#485e73",
    "#007968",
    "#bb481d",
    "#3956b8",
    "#dce5eb",
)
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 12,
        "text.color": INK,
        "axes.edgecolor": GRID,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": GRAY,
        "ytick.color": GRAY,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 9,
        "ytick.major.pad": 8,
        "figure.facecolor": "white",
    }
)


def read(name):
    with (OUT / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def canvas(title, subtitle, height=5):
    fig = plt.figure(figsize=(12, height))
    fig.text(0.045, 0.89, title, fontsize=21, weight="bold")
    fig.text(0.045, 0.81, subtitle, fontsize=12, color=GRAY)
    return fig


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=160)
    plt.close(fig)


def coverage(rows):
    sample = {
        r["method"]: r
        for r in rows
        if (r["dataset"], r["model"], r["horizon"]) == ("M4", "MLP16", "16")
    }
    fig = canvas(
        "How coverage changes over 16 seconds",
        "M4 thermal data   /   MLP16   /   332 forecast origins   /   95% nominal coverage",
        5.2,
    )
    ax = fig.add_axes([0.09, 0.15, 0.61, 0.57])
    ax.set(
        ylim=(0, 105),
        xlim=(0.8, 16.2),
        xticks=[1, 4, 8, 12, 16],
        yticks=[0, 25, 50, 75, 95],
    )
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID)
    ax.axhline(95, color=GRAY, ls="--", lw=1.5)
    ax.set_xlabel("Seconds ahead", color=GRAY, labelpad=8)
    for k, color, y, marker in [
        ("mlx-abstain", TEAL, 0.61, "o"),
        ("IID", ORANGE, 0.32, "s"),
    ]:
        r = sample[k]
        ax.plot(
            range(1, 17),
            [100 * float(r[f"step_{i}"]) for i in range(1, 17)],
            color=color,
            marker=marker,
            lw=3,
        )
        fig.text(
            0.75,
            y + 0.055,
            k if k != "IID" else "IID baseline",
            weight="bold",
            color=color,
        )
        fig.text(
            0.75,
            y - 0.035,
            f"{float(r['coverage']):.2%}",
            fontsize=25,
            weight="bold",
            color=color,
        )
        fig.text(
            0.75,
            y - 0.10,
            f"Mean width   {float(r['width']):.2f} °C",
            fontsize=11,
            color=GRAY,
        )
    save(fig, "thermal_coverage")


def scores(rows):
    fig = canvas(
        "Where adaptive scaling helps",
        "Interval score reduction vs. split conformal   /   Positive values favor mlx-abstain   /   All forecast origins",
        5.4,
    )
    for i, (kind, label) in enumerate(
        [("M4", "M4 thermal data"), ("nonlinear", "Nonlinear simulations")]
    ):
        ax = fig.add_axes([0.16 + i * 0.47, 0.11, 0.325, 0.54])
        values = []
        labels = []
        for model in ["ARX", "MLP16"]:
            for h in ["4", "8", "16"]:
                scores = {
                    r["method"]: float(r["score"])
                    for r in rows
                    if (r["dataset"], r["model"], r["horizon"]) == (kind, model, h)
                }
                values.append(100 * (1 - scores["mlx-abstain"] / scores["Split"]))
                labels.append(f"{model}  ·  {h:>2} steps")
        ax.set(xlim=(-3.7, 12.5), yticks=range(6), yticklabels=labels, xticks=[])
        ax.invert_yaxis()
        ax.spines[["bottom", "left"]].set_visible(False)
        ax.axvline(0, color=GRAY, lw=1)
        ax.set_title(
            f"{label}    {sum(values) / 6:+.2f}%", fontsize=14, weight="bold", pad=10
        )
        for j, v in enumerate(values):
            color = TEAL if v >= 0 else ORANGE
            ax.barh(j, v, height=0.48, color=color)
            ax.text(
                v + 0.24 if v >= 0 else 0.44,
                j,
                f"{v:+.2f}%",
                va="center",
                color=color,
                fontsize=11,
                weight="bold",
            )
    save(fig, "interval_scores")


def latency():
    rows = read("multistep_latency")
    fig = canvas(
        "Metal latency on Apple M4",
        "Median latency with the gate divided by model-only latency   /   24 configurations   /   Lower is faster",
    )
    for i, (kind, label) in enumerate(
        [("M4", "M4 thermal data"), ("nonlinear", "Nonlinear simulations")]
    ):
        ax = fig.add_axes([0.10 + i * 0.48, 0.18, 0.37, 0.45])
        ax.set_title(label, weight="bold", fontsize=14, pad=12)
        ax.set(
            xlim=(0.6, 3.4),
            ylim=(1, 1.42),
            xticks=[1, 2, 3],
            xticklabels=["4 steps", "8 steps", "16 steps"],
        )
        ax.set_yticks(
            [1, 1.1, 1.2, 1.3, 1.4],
            labels=[f"{v:.1f}×" for v in [1, 1.1, 1.2, 1.3, 1.4]],
        )
        ax.grid(axis="y", color=GRID)
        for m, color in [("ARX", BLUE), ("MLP16", TEAL)]:
            for batch, style, marker in [("1", "-", "o"), ("32", "--", "s")]:
                values = {
                    int(r["horizon"]): float(r["ratio"])
                    for r in rows
                    if (r["dataset"], r["model"], r["batch"]) == (kind, m, batch)
                }
                ax.plot(
                    [1, 2, 3],
                    [values[h] for h in [4, 8, 16]],
                    ls=style,
                    lw=2.3,
                    color=color,
                    marker=marker,
                    label=f"{m} · batch {batch}",
                )
    fig.legend(
        *ax.get_legend_handles_labels(),
        loc="lower center",
        ncol=4,
        frameon=False,
        fontsize=11,
    )
    save(fig, "metal_multistep")


if __name__ == "__main__":
    data = read("interval_comparison")
    coverage(data)
    scores(data)
    latency()
