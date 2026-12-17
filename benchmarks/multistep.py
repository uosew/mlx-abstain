"""Compare consecutive horizons on independent nonlinear paths and S02."""

import numpy as np
from mlx_abstain import MultiStepGate
from examples.multistep import thermal, fit_direct, array
from .generalization import latency, save
from .protocol import verify, OUT


def simulate(seed, n):
    rng = np.random.default_rng(seed)
    u = rng.uniform(-1, 1, (n, 145))
    switch = rng.random(u.shape) < 0.08
    z = np.zeros_like(u)
    z[:, 0] = rng.normal(size=n)
    for t in range(144):
        z[:, t + 1] = (
            0.73 * z[:, t]
            + 0.6 * np.tanh(2 * u[:, t])
            + 0.16 * z[:, t] * u[:, t]
            + rng.normal(0, 0.075, n)
        )
        u[:, t + 1] = np.where(switch[:, t + 1], u[:, t + 1], u[:, t])
    return np.stack((z, u), axis=-1)


def dataset(seed, n, h):
    a = simulate(seed, n)
    return array(a[:, :129]), array(a[:, 1:129, 0]), array(a[:, 129 : 129 + h, 0])


def synthetic(h, hidden):
    model, rmse = fit_direct(simulate(41501, 48), h, hidden)
    gate = MultiStepGate(model).fit(*dataset(41502, 2000, h), training_rmse=rmse)
    return model, gate, dataset(41503, 2000, h)


def main():
    verify()
    rows = []
    times = []
    detail = []
    for kind, source in (("M4", thermal), ("nonlinear", synthetic)):
        for name, hidden in (("ARX", 0), ("MLP16", 16)):
            for horizon in (4, 8, 16):
                m, g, (x, r, y) = source(horizon, hidden)
                d = g.batch(x, r)
                p, w, j, c = map(np.asarray, g.metal()(x, r))
                for u, v in [
                    (p, d["pred"]),
                    (w, d["width"]),
                    (j, d["joint"]),
                    (p, m(x[:, -1])),
                ]:
                    np.testing.assert_allclose(u, np.asarray(v), rtol=2e-5, atol=2e-5)
                mismatch = int((c != np.asarray(d["code"])).sum())
                err = np.abs(p - np.asarray(y))
                ok = c == 0
                marginal = err <= w
                joint = (err <= j).all(axis=1)
                iid = (
                    1.959964
                    * np.asarray(
                        g.base._stats(g._outputs(x, r, horizon)[:, :, 0], r)[3]
                    )[:, None]
                )
                fields = dict(dataset=kind, model=name, horizon=horizon)
                rows.append(
                    dict(
                        **fields,
                        n=len(c),
                        accepted=ok.sum(),
                        mae=err.mean(),
                        mae_last=err[:, -1].mean(),
                        iid=(err <= iid).mean(),
                        marginal=marginal.mean(),
                        joint=joint.mean(),
                        joint_hits=joint.sum(),
                        conditional_marginal=marginal[ok].mean(),
                        conditional_joint=joint[ok].mean(),
                        mean_width=2 * w.mean(),
                        joint_width=2 * j.mean(),
                        mismatch=mismatch,
                    )
                )
                for k in range(horizon):
                    detail.append(
                        dict(
                            **fields,
                            step=k + 1,
                            coverage=marginal[:, k].mean(),
                            width=w[:, k].mean() * 2,
                            mae=err[:, k].mean(),
                        )
                    )
                times.extend(
                    dict(**t, horizon=horizon) for t in latency(name, kind, m, g, x, r)
                )
                save("multistep", rows)
                save("multistep_latency", times)
                save("horizons", detail)
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for ax, kind in zip(axes, ("M4", "nonlinear")):
        for name in ("ARX", "MLP16"):
            points = [
                r
                for r in detail
                if r["dataset"] == kind and r["model"] == name and r["horizon"] == 16
            ]
            ax.plot(
                range(1, 17),
                [100 * r["coverage"] for r in points],
                marker="o",
                label=name,
            )
        ax.axhline(95, color="gray", linestyle="--")
        ax.set(xlabel="Forecast step", ylabel="Marginal coverage (%)", title=kind)
        ax.legend()
    fig.savefig(OUT / "horizons.png", dpi=160)


if __name__ == "__main__":
    main()
