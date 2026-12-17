"""Run from the checkout root after installing the package."""

import argparse
import csv
import os
import platform
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "benchmarks"
from statistics import NormalDist
from time import perf_counter

import mlx.core as mx
import numpy as np
from scipy.stats import binomtest

from mlx_abstain import AbstentionGate, Harmonic
from mlx_abstain.calibration import continuous_ece
from mlx_abstain.metrics import risk_coverage

from . import performance, plots
from .ablation import variants
from .generators import sample
from .protocol import CASES, LEVELS, OUT, SEEDS, TOL, dump, prepare, verify


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="") as file:
        w = csv.DictWriter(file, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def rate(hits):
    return float(np.mean(hits)) if hits.size else None


def ci(hits):
    if not hits.size:
        return None
    return list(map(float, binomtest(int(hits.sum()), hits.size).proportion_ci()))


def timed_ablation(m, x, th):
    from mlx_abstain.gate import features, policy

    from .protocol import METHODS

    times = {}
    for name in [
        *METHODS,
        "energy",
        "stability",
        "uncertainty",
        "no_drift",
        "baseline",
    ]:
        g = AbstentionGate.load(
            OUT / ((name if name in METHODS else "balanced") + ".json")
        )
        only = dict(
            energy=[2],
            stability=[4],
            uncertainty=[7],
            no_drift=[2, 4, 5, 6, 7, 9, 10, 11],
        ).get(name)

        def one():
            if name == "baseline":
                mx.eval(m(x))
            else:
                d = features(m, x, g.mode, g.method)
                w = d["scale"] * (1.959964 if g.method else g.factors[0])
                mx.eval(d["pred"], w, policy(d, w, only=only, **th)[0])
            mx.synchronize()

        for _ in range(10):
            one()
        mx.reset_peak_memory()
        t = []
        for _ in range(100):
            start = perf_counter()
            one()
            t.append((perf_counter() - start) * 1000)
        times[name] = dict(ms=float(np.median(t)), peak_mb=mx.get_peak_memory() / 1e6)
    return times


def evaluate(cfg):
    model = Harmonic()
    gate = AbstentionGate.load(OUT / "balanced.json")
    th = cfg["thresholds"]
    results = []
    cal = []
    risks = []
    null = []
    rep = []
    ab = []
    timing = timed_ablation(model, sample(8031, 1)[0], th)
    groups = {}
    for i, (kind, n) in enumerate(CASES.items()):
        x, y, obs = [
            mx.concatenate(parts)
            for parts in zip(
                *(sample(s + (0 if i == 1 else i), n, kind) for s in SEEDS)
            )
        ]
        d = gate.batch(model, x)
        np.testing.assert_allclose(
            np.asarray(model(x)), np.asarray(d["pred"]), atol=2e-6
        )
        a = {k: np.asarray(v) for k, v in d.items()}
        ok = a["code"] == 0
        row = dict(
            scenario=kind,
            n=len(ok),
            accepted=int(ok.sum()),
            accept=rate(ok),
            accept_ci=ci(ok),
        )
        if i < 2:
            err = np.abs(a["pred"] - np.asarray(y))
            # The true historical RMS equals the RMS of a complete clean cycle.
            clean = mx.concatenate(
                [sample(s + (0 if i == 1 else i), n, kind, noise=0)[0] for s in SEEDS]
            )
            norm = np.sqrt(np.mean(np.asarray(clean) ** 2, axis=1))
            loss = np.sqrt((err**2).mean(axis=1)) / norm
            hit = loss <= TOL
            w = a["width"]
            marg = err <= w
            joint = (err <= a["joint"]).all(axis=1)
            raw = err <= 1.959964 * a["local"]
            basejoint = (err <= NormalDist().inv_cdf(1 - 0.025 / 8) * a["local"]).all(
                axis=1
            )
            pi = np.sqrt(a["scale"] ** 2 + a["sigma"][:, None] ** 2) * cfg["pi"]
            curve = []
            for l, q in zip(LEVELS, cfg["curve"]):
                before = rate(err <= NormalDist().inv_cdf((1 + l) / 2) * a["local"])
                after = rate(err <= a["scale"] * q)
                cal.append(dict(scenario=kind, level=l, before=before, after=after))
                curve.append((before, after))
            e0, e1 = [continuous_ece(LEVELS, list(c)).item() for c in zip(*curve)]
            c, r, auc = risk_coverage(mx.array((~hit).astype("float32")), d["rel"])
            risks.extend(
                dict(scenario=kind, coverage=u, risk=v)
                for u, v in zip(c.tolist(), r.tolist())
            )
            row.update(
                baseline=rate(hit),
                precision=rate(hit[ok]),
                precision_ci=ci(hit[ok]),
                risk=rate(~hit[ok]),
                rejected_correct=rate(~ok[hit]),
                wrong_accepted=int((ok & ~hit).sum()),
                aurc=auc.item(),
                mae=rate(err),
                rmse=rate(err**2) ** 0.5,
                nrmse=rate(loss),
                accepted_mae=rate(err[ok]),
                accepted_rmse=float(np.sqrt((err[ok] ** 2).mean()))
                if ok.any()
                else None,
                accepted_nrmse=rate(loss[ok]),
                rho=rate(a["rho"]),
                rho_mae=rate(np.abs(a["rho"] - 0.75 * i)),
                before=rate(raw),
                after=rate(marg),
                conditional=rate(marg[ok]),
                joint_before=rate(basejoint),
                joint_after=rate(joint),
                joint_ci=ci(joint),
                joint_accepted=rate(joint[ok]),
                pi=rate(np.abs(a["pred"] - np.asarray(obs)) <= pi),
                width=rate(2 * w),
                score=rate(2 * w + 40 * np.maximum(err - w, 0)),
                ece0=e0,
                ece=e1,
            )
        else:
            null.append(
                dict(
                    scenario=kind,
                    n=len(ok),
                    accepted=int(ok.sum()),
                    rejected=int((~ok).sum()),
                    upper95=float(
                        binomtest(int(ok.sum()), len(ok), alternative="less")
                        .proportion_ci()
                        .high
                    ),
                    change_detected=int((a["code"] == 3).sum()),
                    null_energy=int((a["code"] == 2).sum()),
                )
            )
        for j, s in enumerate(SEEDS):
            z = slice(j * n, (j + 1) * n)
            rep.append(
                dict(
                    seed=s + (0 if i == 1 else i),
                    scenario=kind,
                    n=n,
                    accepted=int(ok[z].sum()),
                    correct_accepted=int(hit[z][ok[z]].sum()) if i < 2 else None,
                    coverage=rate(marg[z]) if i < 2 else None,
                )
            )
        results.append(row)
        for label, code, width in variants(model, x, d, th):
            mask = np.asarray(code) == 0
            rec = groups.setdefault(
                label,
                dict(
                    n=0,
                    accepted=0,
                    correct=0,
                    fp=0,
                    shift_rejections=0,
                    covered=0,
                    entries=0,
                ),
            )
            if i < 2:
                rec["n"] += len(mask)
                rec["accepted"] += int(mask.sum())
                rec["correct"] += int(hit[mask].sum())
                rec["covered"] += int((err <= np.asarray(width)).sum())
                rec["entries"] += err.size
            elif i < 4:
                rec["fp"] += int(mask.sum())
            else:
                rec["shift_rejections"] = int((~mask).sum())
    for name, v in groups.items():
        precision = v["correct"] / v["accepted"] if v["accepted"] else None
        ab.append(
            dict(
                method=name,
                **v,
                precision=precision,
                risk=1 - precision if precision is not None else None,
                acceptance=v["accepted"] / v["n"],
                coverage=v["covered"] / v["entries"],
                **timing[name],
            )
        )
    stress = []
    for i, rho in enumerate((0, 0.25, 0.5, 0.75, 0.9, 0.95)):
        for j, noise in enumerate((0.01, 0.03, 0.05, 0.1, 0.2)):
            x, y, _ = sample(70000 + 10 * i + j, 100, rho=rho, noise=noise)
            d = gate.batch(model, x)
            stress.append(
                dict(
                    rho=rho,
                    noise=noise,
                    coverage=rate(np.asarray(mx.abs(y - d["pred"]) <= d["width"])),
                    acceptance=rate(np.asarray(d["code"]) == 0),
                )
            )
    extras = []
    for i, k in enumerate(["walk", "hetero", "spike", "missing", "tiny"]):
        d = gate.batch(model, sample(80100 + i, 100, k)[0])
        extras.append(
            dict(
                case=k,
                n=100,
                accepted=int((d["code"] == 0).sum().item()),
                missing_data=int((d["code"] == 1).sum().item()),
                null_energy=int((d["code"] == 2).sum().item()),
                regime_shift=int((d["code"] == 3).sum().item()),
                impulsive_outliers=int((d["code"] == 10).sum().item()),
                heteroscedasticity=int((d["code"] == 11).sum().item()),
            )
        )
    x = sample(85001, 1)[0][0]
    seq = mx.concatenate([x, x[:120] + 0.65])
    windows = mx.stack([seq[t - 256 : t] for t in range(256, len(seq))])
    d = gate.batch(model, windows)
    save(
        "timeline",
        [
            dict(time=t, observed=o, prediction=p, accepted=int(c == 0))
            for t, (o, p, c) in enumerate(
                zip(seq[256:].tolist(), d["pred"][:, 0].tolist(), d["code"].tolist()),
                256,
            )
        ],
    )
    save("stress", stress)
    save("extras", extras)
    save("seed_results", rep)
    save("calibration", cal)
    save("risk_coverage", risks)
    save("null_controls", null)
    save("ablation", ab)
    save("benchmark_results", results)
    return dict(results=results, ablation=ab, null=null, stress=stress, extras=extras)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["prepare", "test", "all"], default="all")
    phase = parser.parse_args().phase
    OUT.mkdir(exist_ok=True)
    if phase != "test":
        prepare()
    if phase == "prepare":
        return
    cfg = verify()
    env = dict(
        hardware=mx.device_info()
        if hasattr(mx, "device_info")
        else mx.metal.device_info(),
        device=str(mx.default_device()),
        os=platform.mac_ver()[0],
        python=platform.python_version(),
        mlx=mx.__version__,
        numpy=np.__version__,
        load=os.getloadavg(),
    )
    data = evaluate(cfg)
    data["latency"] = performance.run()
    env["end_load"] = os.getloadavg()
    dump("environment.json", env)
    dump("benchmark_results.json", data)
    verify()
    plots.run()
    print((OUT / "benchmark_results.csv").read_text())


if __name__ == "__main__":
    main()
