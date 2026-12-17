"""Paired one-step evaluation. Thermal measurements and nonlinear simulated dynamics."""

import csv
from time import perf_counter_ns
import mlx.core as mx
import numpy as np
from mlx_abstain import CausalGate
from examples.nonharmonic import thermal, train, array
from .protocol import OUT, verify


def save(name, rows):
    with (OUT / (name + ".csv")).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def simulate(seed, n):
    rng = np.random.default_rng(seed)
    drive = np.repeat(rng.uniform(-1, 1, (n, 18)), 16, axis=1)[:, :258]
    state = np.zeros_like(drive)
    state[:, 0] = rng.normal(size=n)
    for t in range(257):
        state[:, t + 1] = (
            0.73 * state[:, t]
            + 0.6 * np.tanh(2 * drive[:, t])
            + 0.16 * state[:, t] * drive[:, t]
            + rng.normal(0, 0.075, n)
        )
    return np.stack((state, drive), axis=-1)


def dataset(seed, n):
    a = simulate(seed, n)
    return array(a[:, :-1]), array(a[:, 1:-1, 0]), array(a[:, -1, 0])


def synthetic(hidden):
    data = simulate(93301, 24)
    m, pool = train(data, hidden)
    g = CausalGate(m).fit(*dataset(93302, 600), training_rmse=pool)
    return m, g, dataset(93305, 500)


def latency(name, kind, m, g, x, h):
    result = []
    forward = g.metal()
    for b in (1, 32):
        a, y = x[:b], h[:b]
        current = a[:, -1]
        mx.eval(a, y, current)
        times = [[], []]
        for j in range(520):
            for i in (0, 1) if j % 2 == 0 else (1, 0):
                t = perf_counter_ns()
                if i:
                    mx.eval(forward(a, y))
                else:
                    mx.eval(m(current))
                mx.synchronize()
                if j >= 20:
                    times[i].append((perf_counter_ns() - t) / 1e6)
        result.append(
            dict(
                dataset=kind,
                model=name,
                batch=b,
                base=np.median(times[0]),
                gate=np.median(times[1]),
                p95=np.percentile(times[1], 95),
                p99=np.percentile(times[1], 99),
                ratio=np.median(times[1]) / np.median(times[0]),
            )
        )
    return result


def metrics(kind, name, m, g, x, h, y):
    a = g.batch(x, h)
    pm, wm, cm = g.metal()(x, h)
    np.testing.assert_allclose(
        np.asarray(pm), np.asarray(m(x[:, -1])), atol=2e-5, rtol=1e-5
    )
    np.testing.assert_allclose(
        np.asarray(wm), np.asarray(a["width"]), atol=2e-5, rtol=1e-5
    )
    err = np.asarray(mx.abs(y - a["pred"]))
    iid = 1.959964 * np.asarray(
        mx.sqrt(mx.mean((h - g._outputs(x, h)[:, :-1]) ** 2, axis=1))
    )
    w = np.asarray(a["width"])
    ok = np.asarray(a["code"]) == 0
    return dict(
        dataset=kind,
        model=name,
        n=len(x),
        accepted=ok.sum(),
        mae=err.mean(),
        mae_accepted=err[ok].mean() if ok.any() else None,
        iid=(err <= iid).sum(),
        covered=(err <= w).sum(),
        covered_accepted=(err[ok] <= w[ok]).sum(),
        iid_width=2 * iid.mean(),
        width=2 * w.mean(),
        rho=np.asarray(a["rho"]).mean(),
        mismatch=int(mx.sum(cm != a["code"]).item()),
    )


def main():
    verify()
    rows = []
    times = []
    faults = []
    for kind, source in (("M4", thermal), ("nonlinear", synthetic)):
        for name, hidden in (("ARX", 0), ("MLP16", 16)):
            m, g, (x, h, y) = source(hidden)
            rows.append(metrics(kind, name, m, g, x, h, y))
            import copy

            old = copy.copy(g)
            old.pair_limit = float("inf")
            # Perturb one measured state consistently in both history and model input.
            for location in ("fixed", "random"):
                for size in (0, 2, 3, 4, 6, 8):
                    contaminated = np.array(x)
                    delta = np.sqrt(g.pool) * size
                    if location == "fixed":
                        contaminated[:, -12, 0] += delta
                    else:
                        rng = np.random.default_rng(942010)
                        contaminated[
                            np.arange(len(x)),
                            rng.integers(1, x.shape[1] - 1, len(x)),
                            0,
                        ] += delta * rng.choice([-1, 1], len(x))
                    z = array(contaminated)
                    d = g.batch(z, z[:, 1:, 0])
                    previous = old.batch(z, z[:, 1:, 0])["code"]
                    metal = g.metal()(z, z[:, 1:, 0])[-1]
                    faults.append(
                        dict(
                            dataset=kind,
                            model=name,
                            location=location,
                            sigma=size,
                            n=len(z),
                            old_reject=int((previous != 0).sum().item()),
                            old_impulses=int((previous == 10).sum().item()),
                            abstained=int((d["code"] != 0).sum().item()),
                            impulses=int((d["code"] == 10).sum().item()),
                            mismatch=int((metal != d["code"]).sum().item()),
                        )
                    )
            times.extend(latency(name, kind, m, g, x, h))
            save("generalization", rows)
            save("causal_latency", times)
            save("causal_faults", faults)


if __name__ == "__main__":
    main()
