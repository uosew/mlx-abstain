"""One-second-ahead die temperature. No validation-day telemetry required."""

import csv
import json
from pathlib import Path
import numpy as np
import mlx.core as mx
from mlx_abstain.calibration import conformal_quantile
from mlx_abstain.residuals import diagnostics, anomaly_scores

DATA = Path(__file__).with_name("data") / "m4_thermal_sample.csv"
L = 64


def sessions():
    with DATA.open() as f:
        reader = csv.reader(f)
        assert next(reader) == ["time_s", "die_c", "board_c", "power_w"]
        a = np.array(list(reader), float)
    assert np.isfinite(a).all()
    first, second = np.split(a, np.flatnonzero(a[:, 0] == 0)[1:])
    for s in (first, second):
        assert np.array_equal(s[:, 0], np.arange(len(s)))
    return first[:, 1:], second[:, 1:]


def design(x):
    return np.column_stack((np.ones(len(x)), x[:, 0], x[:, 1], x[:, 2]))


def windows(data, beta, pool):
    # At origin t, residual[t-1] uses die[t]. Only scoring accesses die[t+1].
    pred = design(data[:-1]) @ beta
    residual = data[1:, 0] - pred
    t = np.arange(L, len(pred), 4)
    past = t[:, None] + np.arange(-L, 0)
    r = mx.array(residual[past], dtype=mx.float32)
    diag = diagnostics(r)
    scores = anomaly_scores(r)
    sd = mx.sqrt(mx.mean(r**2, axis=1))
    # Shrink unstable short-window variance toward fit-period MSE using HAC ESS.
    ess = diag["ess"]
    scale = mx.sqrt((ess * sd**2 + 32 * pool**2) / (ess + 32))
    return dict(
        time=t,
        prediction=pred[t],
        error=np.abs(residual[t]),
        sigma=np.asarray(sd),
        scale=np.asarray(scale),
        rho=np.asarray(diag["rho"]),
        peak=np.asarray(scores["mad_peak"]),
        spike=np.asarray((scores["mad_peak"] > 8) & (scores["centered_peak"] > 8)),
        ratio=np.asarray(scores["variance_ratio"]),
        power_range=np.ptp(data[past + 1, 2], axis=1),
        roughness=np.median(np.abs(np.diff(np.asarray(r), axis=1)), axis=1),
    )


def evaluate():
    first, second = sessions()
    train = first[:800]
    X = design(train[:-1])
    beta = np.linalg.lstsq(X, train[1:, 0], rcond=None)[0]
    pool = np.sqrt(np.mean((train[1:, 0] - X @ beta) ** 2))
    cal = windows(first[800:], beta, pool)
    q = conformal_quantile(
        mx.array(cal["error"] / cal["scale"], dtype=mx.float32)
    ).item()
    threshold = float(np.quantile(cal["roughness"], 0.75))
    d = windows(second, beta, pool)
    hetero = d["ratio"] > 12 * (1 + 4 * np.maximum(np.abs(d["rho"]) - 0.5, 0))
    noisy = (d["roughness"] > threshold) | d["spike"] | hetero
    transient = (~noisy) & (d["power_range"] >= 2)
    labels = np.where(
        d["spike"], "impulsive_outliers", np.where(hetero, "heteroscedasticity", "none")
    )
    iid = 1.959964 * d["sigma"]
    robust = q * d["scale"]
    e = d["error"]
    summary = []
    for group, mask in [
        ("all", np.ones_like(noisy)),
        ("clean_transient", transient),
        ("noisy", noisy),
        ("quiet", ~(transient | noisy)),
    ]:
        if not mask.any():
            continue
        summary.append(
            dict(
                group=group,
                n=int(mask.sum()),
                rho=float(d["rho"][mask].mean()),
                iid_hits=int((e[mask] <= iid[mask]).sum()),
                protected_hits=int((e[mask] <= robust[mask]).sum()),
                iid_width=float(2 * iid[mask].mean()),
                protected_width=float(2 * robust[mask].mean()),
                spikes=int((mask & d["spike"]).sum()),
                hetero=int((mask & (labels == "heteroscedasticity")).sum()),
            )
        )
    return (
        dict(
            fit_samples=800,
            calibration=len(cal["time"]),
            q=q,
            roughness_threshold=threshold,
            summary=summary,
        ),
        d,
        iid,
        robust,
        labels,
    )


if __name__ == "__main__":
    result, d, iid, robust, labels = evaluate()
    print(json.dumps(result, indent=2))
    if __import__("sys").argv[1:] == ["--save"]:
        out = Path(__file__).resolve().parents[1] / "results"
        out.mkdir(exist_ok=True)
        (out / "thermal.json").write_text(json.dumps(result, indent=2))
        with (out / "thermal_windows.csv").open("w") as f:
            w = csv.writer(f)
            w.writerow([*d, "iid_half", "protected_half", "flag"])
            w.writerows(zip(*d.values(), iid, robust, labels))
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(2, 1, figsize=(11, 6), sharex=True, layout="constrained")
        t = d["time"] + 1
        ax[0].plot(t, sessions()[1][t, 0], label="Observed die", color="#203d62")
        ax[0].fill_between(
            t,
            d["prediction"] - robust,
            d["prediction"] + robust,
            alpha=0.3,
            label="Calibrated 95%",
            color="teal",
        )
        ax[0].set_ylabel("Temperature (°C)")
        ax[1].plot(t, 2 * iid, label="IID", color="darkorange")
        ax[1].plot(t, 2 * robust, label="Protected", color="teal")
        ax[1].set(xlabel="Relative time (s)", ylabel="Interval width (°C)")
        for a in ax:
            a.legend(loc="upper right")
            a.grid(alpha=0.2)
        fig.savefig(out / "thermal.png", dpi=160)
