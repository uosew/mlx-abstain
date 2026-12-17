"""Matched weak anomalies on 10 independent seed groups per background."""

import mlx.core as mx
import numpy as np
from mlx_abstain import Harmonic, AbstentionGate
from mlx_abstain.metal import fused_harmonic
from .protocol import OUT, verify
from .generators import sample
from .generalization import save


def main():
    verify()
    m = Harmonic()
    gate = AbstentionGate.load(OUT / "fast.json")
    old = AbstentionGate.load(OUT / "fast.json")
    old.thresholds.update(innovations=False)
    metal = fused_harmonic(m, gate)
    rows = []
    for background in ("white", "ar"):
        for seed in range(104001, 104011):
            rng = np.random.default_rng(seed + 777)
            x = np.array(sample(seed, 100, background)[0])
            clean = np.array(sample(seed, 100, background, noise=0)[0])
            sd = 0.03 * np.sqrt((clean**2).mean(axis=1))
            sign = rng.choice([-1, 1], 100)
            pos = rng.integers(0, 256, 100)
            for name, levels, code in [
                ("clean", [0], 0),
                ("spike", [2, 3, 4, 5, 6, 8], 10),
                ("hetero", [1.25, 1.5, 2, 2.5, 3], 11),
                ("shift", [0.25, 0.5, 1, 1.5, 2], 3),
            ]:
                for size in levels:
                    a = x.copy()
                    if name == "spike":
                        a[np.arange(len(x)), pos] += sd * size * sign
                    if name == "hetero":
                        a[:, 192:] = clean[:, 192:] + size * (
                            x[:, 192:] - clean[:, 192:]
                        )
                    if name == "shift":
                        a[:, 192:] += (sd * size * sign)[:, None]
                    z = mx.array(a)
                    u = old.batch(m, z)["code"]
                    v = gate.batch(m, z)["code"]
                    c = metal(z)[-1]
                    rows.append(
                        dict(
                            background=background,
                            seed=seed,
                            kind=name,
                            size=size,
                            n=len(x),
                            old_reject=int((u != 0).sum().item()),
                            new_reject=int((v != 0).sum().item()),
                            old_reason=int((u == code).sum().item()),
                            new_reason=int((v == code).sum().item()),
                            mismatch=int((c != v).sum().item()),
                        )
                    )
    save("weak_seeds", rows)
    agg = {}
    for row in rows:
        key = tuple(row[k] for k in ("kind", "size", "background"))
        d = agg.setdefault(key, dict(kind=key[0], size=key[1], background=key[2]))
        for k in (
            "n",
            "old_reject",
            "new_reject",
            "old_reason",
            "new_reason",
            "mismatch",
        ):
            d[k] = d.get(k, 0) + row[k]
    save("weak", list(agg.values()))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout="constrained")
    for ax, kind, title in zip(
        axes,
        ("spike", "hetero", "shift"),
        ("Impulse (σ)", "Noise SD multiplier", "Level shift (σ)"),
    ):
        for bg, col in [("white", "#007673"), ("ar", "#ad4b2b")]:
            data = [
                r for r in agg.values() if r["kind"] == kind and r["background"] == bg
            ]
            for ver, field, style in [
                ("0.3", "old_reject", "--"),
                ("0.4", "new_reject", "-"),
            ]:
                ax.plot(
                    [r["size"] for r in data],
                    [100 * r[field] / r["n"] for r in data],
                    style,
                    marker="o",
                    color=col,
                    label=bg + " " + ver,
                )
        ax.set(xlabel=title, ylim=(-2, 102), ylabel="Rejected (%)")
        ax.grid(alpha=0.2)
    axes[0].legend()
    fig.savefig(OUT / "weak.png", dpi=160)


if __name__ == "__main__":
    main()
