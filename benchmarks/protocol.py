"""Frozen design. No learned population weights, OLS fits each prefix."""

import hashlib
import json
from pathlib import Path

import mlx.core as mx
import numpy as np

from mlx_abstain import AbstentionGate, Harmonic
from mlx_abstain.calibration import conformal_quantile
from mlx_abstain.gate import features

from .generators import sample

OUT = Path("results")
SEEDS = [17001, 27001, 37001, 47001, 57001]
CASES = dict(white=100, ar=100, null_white=10, null_ar=10, shift=10)
LEVELS = [0.5, 0.8, 0.9, 0.95, 0.99]
METHODS = {
    "balanced": ("balanced", None),
    "fast": ("fast", None),
    "robust": ("robust", None),
    **{k: ("balanced", k) for k in ("ar", "hac", "jack", "bootstrap", "iid")},
}
TOL = 0.02


def dump(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2, allow_nan=False))


def prepare():
    model = Harmonic()
    # Development populations determine rejection boundaries before calibration.
    good = [
        features(model, sample(999 + i, 100, k)[0])
        for i, k in enumerate(("white", "ar"))
    ]
    bad = [
        features(model, sample(1002 + i, 100, k)[0])
        for i, k in enumerate(("null_ar", "null_white"))
    ]
    shifts = features(model, sample(1001, 100, "shift")[0])

    def values(rows, key):
        return np.concatenate([np.asarray(d[key]) for d in rows])

    th = dict(
        energy=min(
            1.0,
            float(np.sqrt(values(good, "energy").min() * values(bad, "energy").max())),
        ),
        change=float(
            np.sqrt(
                values(good, "change").max()
                * np.percentile(np.asarray(shifts["change"]), 5)
            )
        ),
        stability=float(3 * values(good, "stability").max()),
        uncertainty=0.15,
        ess=8.0,
        support=0.75,
        impulse=4.25,
        sensitive=True,
        innovations=True,
        variance=3.25,
    )
    x, y, obs = [
        mx.concatenate(parts)
        for parts in zip(sample(3021, 600), sample(3022, 600, "ar"))
    ]
    for name, (mode, method) in METHODS.items():
        gate = AbstentionGate(mode=mode, method=method, **th).fit(model, x, y)
        gate.save(OUT / (name + ".json"))
    d = features(model, x)
    scores = mx.abs(y - d["pred"]) / d["scale"]
    pi = mx.abs(obs - d["pred"]) / mx.sqrt(d["scale"] ** 2 + d["sigma"][:, None] ** 2)
    dump(
        "frozen_config.json",
        dict(
            thresholds=th,
            seeds=SEEDS,
            cases=CASES,
            levels=LEVELS,
            tolerance=TOL,
            calibration=[3021, 3022],
            development=list(range(999, 1004)),
            curve=[conformal_quantile(scores, l).tolist() for l in LEVELS],
            pi=conformal_quantile(pi).tolist(),
        ),
    )
    paths = [OUT / (k + ".json") for k in [*METHODS, "frozen_config"]]
    for folder in ("mlx_abstain", "benchmarks"):
        paths += sorted(Path(folder).glob("*.py"))
    paths += (
        sorted(Path("examples").glob("*.py"))
        + [Path("examples/data/m4_thermal_sample.csv"), Path("pyproject.toml")]
        + sorted(Path("tests").glob("test_*.py"))
    )
    (OUT / "manifest.sha256").write_text(
        "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in paths)
    )


def verify():
    for line in (OUT / "manifest.sha256").read_text().splitlines():
        digest, p = line.split("  ")
        if hashlib.sha256(Path(p).read_bytes()).hexdigest() != digest:
            raise ValueError("changed: " + p)
    return json.loads((OUT / "frozen_config.json").read_text())
