"""Exploratory grouped SKAB regime benchmark, not a blind external validation.

Each trial is tested once in outer grouped CV. Training, threshold calibration
and testing use disjoint experiments. The first 192 samples of a test trial
may be used only as a certified normal commissioning prefix; suffix labels
are never used to fit that fold. Families may repeat across the folds.
"""

import argparse
import json
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from mlx_abstain import OperatingRegimeGate, RegimeFeatures
from benchmarks.industrial import COLS, PREFIX


def metrics(y, p):
    tp = int(np.sum((y == 1) & p))
    fp = int(np.sum((y == 0) & p))
    tn = int(np.sum((y == 0) & ~p))
    fn = int(np.sum((y == 1) & ~p))
    return dict(
        n=len(y),
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        sensitivity=tp / max(tp + fn, 1),
        far=fp / max(fp + tn, 1),
        precision=tp / max(tp + fp, 1),
        f1=2 * tp / max(2 * tp + fn + fp, 1),
    )


def evaluate(data, *, robust_only=False, group_calibration=False, persistence=False):
    import pandas as pd
    from sklearn.model_selection import StratifiedKFold
    from sklearn.model_selection import train_test_split

    normal = pd.read_csv(data / "normal.csv", sep=";")[COLS].to_numpy(dtype=np.float64)
    ref = normal[: int(0.6 * len(normal))]
    encoders = {
        k: RegimeFeatures(expanded=k == "expanded").fit(ref, verified_healthy=True)
        for k in ("basic", "expanded")
    }
    files = []
    families = []
    labels = []
    features = {k: [] for k in encoders}
    excluded = []
    for path in sorted([*data.glob("valve*.csv"), *data.glob("other*.csv")]):
        d = pd.read_csv(path, sep=";")
        # Simulated certification; cannot be assumed on an unlabelled deployment.
        if d.anomaly.iloc[:PREFIX].any():
            excluded.append(path.name)
            continue
        a = d[COLS].to_numpy(dtype=np.float64)
        h = sliding_window_view(a, 64, axis=0).transpose(0, 2, 1)[PREFIX - 63 : -1]
        y = d.anomaly.to_numpy(dtype=int)[PREFIX:-1]
        assert len(y) == len(h)
        for k, enc in encoders.items():
            context = enc.commission(a[:PREFIX], verified_healthy=True)
            features[k].append(enc.transform(h, context))
        files.append(path.name)
        families.append(path.name.split("_")[0])
        labels.append(y)
    groups = np.arange(len(files))
    folds = list(
        StratifiedKFold(4, shuffle=True, random_state=20261218).split(groups, families)
    )
    grouped = [
        (np.setdiff1d(train, folds[(i + 1) % 4][1]), folds[(i + 1) % 4][1], test)
        for i, (train, test) in enumerate(folds)
    ]
    # Stricter family-held-out challenge: no run of test fault family in
    # either training or calibration. Split other families at run level.
    families = np.asarray(families)
    family_splits = []
    for family in sorted(set(families)):
        test = groups[families == family]
        others = groups[families != family]
        train, cal = train_test_split(
            others, test_size=0.25, random_state=20261218, stratify=families[others]
        )
        family_splits.append((train, cal, test))
    configurations = [
        ("knn", "basic", False, 0.03, 1e4),
        ("knn", "basic", True, 0.02, 1e4),
        ("extra_trees", "basic", False, 0.03, 1e4),
        ("boosted", "expanded", False, 0.03, 1e4),
        ("boosted", "expanded", True, 0.03, 1e4),
        ("boosted", "expanded", True, 0.05, 1e4),
        ("boosted", "expanded", True, 0.03, 5.0),
        ("boosted", "expanded", True, 0.02, 5.0),
    ]
    result = dict(
        protocol="exploratory grouped CV with certified prefix",
        prefix=PREFIX,
        files=files,
        excluded=excluded,
        reference_rows=len(ref),
        group_calibration=group_calibration,
        persistence=persistence,
        evaluations={},
    )
    for protocol, splits in [("grouped", grouped), ("heldout_family", family_splits)]:
        configs = (
            configurations
            if protocol == "grouped"
            else [
                ("knn", "basic", False, 0.03, 1e4),
                ("boosted", "expanded", True, 0.03, 1e4),
                ("boosted", "expanded", True, 0.03, 5.0),
            ]
        )
        if group_calibration or persistence:
            configs = [("boosted", "expanded", True, 0.03, 1e4)]
        elif robust_only:
            configs = [c for c in configs if c[-1] == 5.0]
        for method, profile, local, rate, clip in configs:
            key = f"{protocol}/{method}/{profile}/{'regime' if local else 'pooled'}/{rate:.2f}"
            if clip != 1e4:
                key += f"/clip{clip:g}"
            f = features[profile]
            yy = []
            pp = []
            records = []
            event_hits = 0
            macro = []
            events_60 = 0
            for index, (train, cal, test) in enumerate(splits):
                assert not (
                    set(train) & set(cal)
                    or set(cal) & set(test)
                    or set(train) & set(test)
                )
                X = np.concatenate([f[i][::4] for i in train])
                y = np.concatenate([labels[i][::4] for i in train])
                cx = np.concatenate([f[i] for i in cal])
                cy = np.concatenate([labels[i] for i in cal])
                gate = OperatingRegimeGate(
                    method=method, alarm_rate=rate, per_regime=local, regime_clip=clip
                )
                gate.fit_reference(X, y).calibrate(
                    cx[cy == 0], verified_healthy=True,
                    groups=np.concatenate([np.full(len(labels[i]), i) for i in cal])[cy == 0]
                    if group_calibration else None,
                    allow_small_sample=group_calibration,
                )
                cal_prediction = gate.batch(cx)["alarm"]
                yfold = []
                pfold = []
                trials = []
                for i in test:
                    r = gate.batch(f[i])
                    assert r["valid"].all()
                    p = r["alarm"]
                    if persistence:
                        from mlx_abstain.signal_features import persistent_alarm
                        p = persistent_alarm(p, r["valid"])
                    y = labels[i]
                    m = metrics(y, p)
                    hit = np.flatnonzero(p & (y == 1))
                    onset = np.flatnonzero(y == 1)
                    delay = int(hit[0] - onset[0]) if len(hit) and len(onset) else None
                    event_hits += bool(len(hit))
                    events_60 += delay is not None and delay <= 60
                    macro.append(m["far"])
                    trials.append(
                        dict(file=files[i], first_hit_delay_samples=delay, **m)
                    )
                    yfold.append(y)
                    pfold.append(p)
                yfold = np.concatenate(yfold)
                pfold = np.concatenate(pfold)
                yy.append(yfold)
                pp.append(pfold)
                records.append(
                    dict(
                        index=index,
                        train=[files[i] for i in train],
                        calibration=[files[i] for i in cal],
                        test=[files[i] for i in test],
                        calibration_metrics=metrics(cy, cal_prediction),  # raw, before persistence
                        calibration_regime_counts=gate.regime_counts.tolist(),
                        thresholds=gate.thresholds.tolist(),
                        local_calibration=gate.local_calibration.tolist(),
                        test_metrics=metrics(yfold, pfold),
                        trials=trials,
                    )
                )
            total = metrics(np.concatenate(yy), np.concatenate(pp))
            total.update(
                events_detected=int(event_hits),
                events_within_60_samples=int(events_60),
                events_total=len(files),
                macro_file_far=float(np.mean(macro)),
                folds_far_under_5=sum(r["test_metrics"]["far"] < 0.05 for r in records),
            )
            print(key, total, flush=True)
            result["evaluations"][key] = {"summary": total, "folds": records}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--output", type=Path, default=None)
    p.add_argument(
        "--robust-only",
        action="store_true",
        help="Recompute only clipped regime variants; separate output recommended.",
    )
    p.add_argument("--group-calibration", action="store_true")
    p.add_argument("--persistence", action="store_true")
    args = p.parse_args()
    if args.output is None:
        args.output = Path(
            "results/industrial_regimes_robust.json"
            if args.robust_only
            else "results/industrial_regimes.json"
        )
    args.output.write_text(
        json.dumps(
            evaluate(args.data, robust_only=args.robust_only, group_calibration=args.group_calibration, persistence=args.persistence), separators=(",", ":")
        )
        + "\n"
    )
