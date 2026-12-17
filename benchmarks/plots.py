"""Rebuild publication figures from the recorded CSV measurements."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1] / "results"
BLUE, GREEN, ORANGE, GRAY = "#2757AE", "#008370", "#AE480F", "#566379"


def read(name):
    with (ROOT / f"{name}.csv").open(newline="") as src:
        return list(csv.DictReader(src))


def values(rows, key):
    return np.array([float(r[key]) if r[key] else np.nan for r in rows])


def save(fig, name):
    for ax in fig.axes:
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=9)
    fig.savefig(ROOT / f"{name}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def run():
    data = read("calibration")
    fig, panels = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained")
    for ax, scenario, title in zip(
        panels, ("white", "ar"), ("White noise", "Correlated noise")
    ):
        rows = sorted(
            (r for r in data if r["scenario"] == scenario),
            key=lambda r: float(r["level"]),
        )
        x = values(rows, "level")
        ax.plot(x, x, color=GRAY, ls=":", label="Ideal")
        for key, color, marker in (("before", ORANGE, "s"), ("after", GREEN, "o")):
            ax.plot(x, values(rows, key), marker=marker, color=color, label=key.title())
        ax.set(
            title=title,
            xlabel="Nominal coverage",
            ylabel="Empirical coverage",
            xlim=(0.45, 1.02),
            ylim=(0, 1.03),
        )
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    save(fig, "reliability")

    data = read("risk_coverage")
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for name in sorted({r["scenario"] for r in data}):
        rows = sorted(
            (r for r in data if r["scenario"] == name),
            key=lambda r: float(r["coverage"]),
        )
        ax.plot(values(rows, "coverage"), values(rows, "risk"), label=name)
    ax.set(
        title="Selective risk across acceptance rates",
        xlabel="Accepted fraction",
        ylabel="Selective risk",
    )
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    save(fig, "risk_coverage")

    data = read("stress")
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.axhline(0.95, color=GRAY, ls=":", label="Nominal 95%")
    for noise in sorted(set(values(data, "noise"))):
        rows = [r for r in data if float(r["noise"]) == noise]
        rho = sorted(set(values(rows, "rho")))
        y = [
            np.mean([float(r["coverage"]) for r in rows if float(r["rho"]) == x])
            for x in rho
        ]
        ax.plot(rho, y, marker="o", label=f"{noise:.0%} RMS")
    ax.set(
        title="Interval coverage under temporal correlation",
        xlabel="AR(1) coefficient ρ",
        ylabel="Empirical coverage",
        ylim=(0, 1.04),
    )
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    save(fig, "stress")

    data = read("latency_samples")
    fig, panels = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    for ax, batch in zip(panels, ("1", "32")):
        for mode, color in zip(
            ("base", "fast", "balanced", "robust"), (GRAY, BLUE, GREEN, ORANGE)
        ):
            rows = [
                r
                for r in data
                if r["mode"] == mode
                and r["batch"] == batch
                and r["operation"] == "batch"
            ]
            ms = np.sort(values(rows, "ms"))
            ax.step(
                ms,
                np.arange(1, len(ms) + 1) / len(ms),
                where="post",
                label=mode,
                color=color,
            )
        ax.set(
            title=f"Batch size {batch}",
            xlabel="Synchronized latency (ms, log scale)",
            ylabel="Cumulative fraction",
            xscale="log",
        )
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    save(fig, "latency")

    rows = read("timeline")
    t, y, p, a = (
        values(rows, k) for k in ("time", "observed", "prediction", "accepted")
    )
    fig, ax = plt.subplots(figsize=(11, 4.5), layout="constrained")
    ax.plot(t, y, color=GRAY, lw=1.2, label="Observed")
    ax.plot(t, p, color=BLUE, alpha=0.5, lw=1, ls="--", label="Forecast")
    for mask, label, color, marker in (
        (a == 1, "Accept", GREEN, "o"),
        (a == 0, "Abstain", ORANGE, "x"),
    ):
        ax.scatter(t[mask], p[mask], color=color, marker=marker, s=16, label=label)
    ax.set(title="Decisions over time", xlabel="Time step", ylabel="Signal")
    save(fig, "timeline")


if __name__ == "__main__":
    run()
