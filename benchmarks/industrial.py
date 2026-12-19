"""Exploratory SKAB evaluation. Run: python -m benchmarks.industrial --data PATH

CSV files named normal.csv, valve1_*.csv, valve2_*.csv and other_*.csv.
No anomaly labels used to fit the frozen model or tune thresholds. Commissioning
simulates independent certification from the first 192 samples using labels
only to verify the prefix is healthy; contaminated prefixes are excluded. All reported windows use only earlier measurements.
"""

import argparse
from copy import copy
import json
from pathlib import Path
import numpy as np
import mlx.core as mx
from numpy.lib.stride_tricks import sliding_window_view
from mlx_abstain import MultiSensorGate

COLS = [
    "Accelerometer1RMS",
    "Accelerometer2RMS",
    "Current",
    "Pressure",
    "Temperature",
    "Thermocouple",
    "Voltage",
    "Volume Flow RateRMS",
]
T, L, PREFIX = 64, 4, 192


def evaluate(data):
    import pandas as pd
    from sklearn.linear_model import Ridge
    from sklearn.metrics import confusion_matrix

    normal = pd.read_csv(data / "normal.csv", sep=";")[COLS].to_numpy(dtype=np.float64)
    train, cal, val = np.split(normal, [int(len(normal) * 0.6), int(len(normal) * 0.8)])
    mu, sig = train.mean(0), train.std(0)

    def rows(a):
        z = (a - mu) / sig
        f = (
            sliding_window_view(z, L, axis=0)[:-1]
            .reshape(-1, len(COLS) * L)
            .astype(np.float32)
        )
        y = (a[L:] / sig).astype(np.float32)
        return f, y

    def windows(a):
        f, y = rows(a)
        F = sliding_window_view(f, T + 1, axis=0).transpose(0, 2, 1).copy()
        Y = sliding_window_view(y, T + 1, axis=0).transpose(0, 2, 1).copy()
        return mx.array(F), mx.array(Y[:, :T, :].copy()), mx.array(Y[:, T, :].copy())

    f, y = rows(train)
    reg = Ridge(alpha=1.0).fit(f, y)
    w, b = mx.array(reg.coef_.T.astype(np.float32)), mx.array(
        reg.intercept_.astype(np.float32)
    )
    rmse = np.sqrt(((reg.predict(f) - y) ** 2).mean(0))
    model = lambda x: x @ w + b

    def fit(a):
        return MultiSensorGate(model).fit(*windows(a), training_rmse=rmse)

    def run(g, a):
        x, h, y = windows(a)
        d = g.batch(x, h)
        return (
            np.array(d["alarm"]),
            np.array(d["abstain"]),
            np.array(mx.abs(d["pred"] - y) <= d["width"]),
            np.array(d["valid"]),
            np.array(
                mx.any((d["sensor_codes"] != 0) | (d["sensor_energy"] < 1), axis=1)
            ),
        )

    frozen = fit(cal)
    normal_metrics = {}
    for name, a in [("cal", cal), ("validation", val)]:
        alarm, abstain, cov, valid, legacy = run(frozen, a)
        normal_metrics[name] = dict(
            alarm=float(alarm.mean()),
            abstain=float(abstain.mean()),
            legacy=float(legacy.mean()),
            coverage=float(cov.mean()),
        )
        print(
            name,
            "alarm",
            alarm.mean(),
            "abstain",
            abstain.mean(),
            "coverage",
            cov.mean(),
            flush=True,
        )
    records = []
    all_y = []
    preds = {
        k: [] for k in ("frozen", "commissioned", "no_energy_abstention", "legacy")
    }
    events = {k: [] for k in preds}
    all_yadapt = []
    frozen_matched = []
    all_padapt = []

    def metrics(ys, ps):
        tn, fp, fn, tp = confusion_matrix(ys, ps, labels=[0, 1]).ravel()
        return dict(
            n=int(len(ys)),
            tn=int(tn),
            fp=int(fp),
            fn=int(fn),
            tp=int(tp),
            sensitivity=float(tp / max(tp + fn, 1)),
            far=float(fp / max(fp + tn, 1)),
            precision=float(tp / max(tp + fp, 1)),
            f1=float(2 * tp / max(2 * tp + fn + fp, 1)),
        )

    for path in sorted(list(data.glob("valve*.csv")) + list(data.glob("other*.csv"))):
        d = pd.read_csv(path, sep=";")
        a = d[COLS].to_numpy(dtype=np.float64)
        alarm, abstain, cov, valid, legacy = run(frozen, a)
        y = d.anomaly.to_numpy(dtype=int)[L + T - 1 : -1]
        assert len(y) == len(alarm)
        # Use labels only to simulate an independent healthy commissioning
        # certificate, never to tune the gate thresholds.
        start = PREFIX - (L + T - 1)
        healthy = not d.anomaly.iloc[:PREFIX].any()
        all_y.append(y)
        preds["frozen"].append(alarm)
        preds["no_energy_abstention"].append(abstain)
        preds["legacy"].append(legacy)
        rec = dict(
            file=path.name,
            healthy_prefix=bool(healthy),
            frozen=metrics(y, alarm),
            no_energy_abstention=metrics(y, abstain),
            legacy=metrics(y, legacy),
        )
        for k, p in [
            ("frozen", alarm),
            ("no_energy_abstention", abstain),
            ("legacy", legacy),
        ]:
            events[k].append(bool(np.any(p & (y == 1))))
        if healthy:
            local = copy(frozen)
            local.recalibrate(*windows(a[:PREFIX]), verified_healthy=True)
            local_alarm, _, _, _, _ = run(local, a)
            yy = y[start:]
            pp = local_alarm[start:]
            all_yadapt.append(yy)
            all_padapt.append(pp)
            frozen_matched.append(alarm[start:])
            events["commissioned"].append(bool(np.any(pp & (yy == 1))))
            rec["commissioned"] = metrics(yy, pp)
            rec["matched_frozen"] = metrics(yy, alarm[start:])
        records.append(rec)
        print(
            path.name,
            "frozen",
            round(rec["frozen"]["f1"], 3),
            "commissioned",
            round(rec.get("commissioned", {}).get("f1", -1), 3),
            flush=True,
        )
    all_y = np.concatenate(all_y)
    out = {
        k: metrics(all_y, np.concatenate(preds[k]))
        for k in ["frozen", "no_energy_abstention", "legacy"]
    }
    out["commissioned"] = metrics(
        np.concatenate(all_yadapt), np.concatenate(all_padapt)
    )
    out["matched_frozen"] = metrics(
        np.concatenate(all_yadapt), np.concatenate(frozen_matched)
    )
    for k in events:
        out[k]["events_detected"] = sum(events[k])
        out[k]["events_total"] = len(events[k])
    return dict(
        summary=out,
        experiments=records,
        normal_split=[len(train), len(cal), len(val)],
        prefix=PREFIX,
        normal_metrics=normal_metrics,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("results/industrial.json"))
    args = parser.parse_args()
    result = evaluate(args.data)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))
