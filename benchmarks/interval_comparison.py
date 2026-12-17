"""Post-release comparison on the original v0.4.0 splits. Run from repo root."""

import csv
import math
from pathlib import Path

import numpy as np

from examples.multistep import sessions, thermal, windows

from .multistep import dataset, synthetic
from .protocol import verify

OUT = Path("results")
METHODS = ("IID", "Gaussian", "Split", "mlx-abstain")


def metrics(errors, half):
    width = np.broadcast_to(half, errors.shape) * 2
    loss = width + 40 * np.maximum(errors - half, 0)
    return {
        "coverage": (errors <= half).mean(),
        "width": width.mean(),
        "score": loss.mean(),
    }


def compare(kind, hidden, h):
    if kind == "M4":
        model, gate, test = thermal(h, hidden)
        calibration = windows(sessions()[0][800:], h)
    else:
        model, gate, test = synthetic(h, hidden)
        calibration = dataset(41502, 2000, h)
    a, _, target = calibration
    residual = np.abs(np.asarray(model(a[:, -1]) - target))
    x, history, y = test
    p, w, _, code = map(np.asarray, gate.metal()(x, history))
    np.testing.assert_allclose(p, np.asarray(model(x[:, -1])), atol=2e-5, rtol=2e-5)
    errors = np.abs(p - np.asarray(y))
    scale = gate.base._stats(gate._outputs(x, history, h)[:, :, 0], history)[3]
    rank = math.ceil((len(a) + 1) * 0.95)
    widths = (
        1.959964 * np.asarray(scale)[:, None],
        1.959964 * np.sqrt((residual**2).mean(axis=0)),
        np.sort(residual, axis=0)[rank - 1],
        w,
    )
    common = {
        "dataset": kind,
        "model": "MLP16" if hidden else "ARX",
        "horizon": h,
        "calibration": len(a),
        "origins": len(x),
    }
    for method, half in zip(METHODS, widths):
        half = np.broadcast_to(half, errors.shape)
        yield dict(
            **common,
            method=method,
            **metrics(errors, half),
            accepted=int((code == 0).sum()) if method == METHODS[-1] else "",
            **{f"step_{i + 1}": v for i, v in enumerate((errors <= half).mean(axis=0))},
        )


def main():
    verify()
    rows = [
        r
        for kind in ("M4", "nonlinear")
        for hidden in (0, 16)
        for h in (4, 8, 16)
        for r in compare(kind, hidden, h)
    ]
    with (OUT / "multistep.csv").open() as f:
        reference = list(csv.DictReader(f))
    assert len(reference) == 12
    for old in reference:
        group = [
            r
            for r in rows
            if all(str(r[k]) == old[k] for k in ("dataset", "model", "horizon"))
        ]
        iid, _, split, gate = group
        np.testing.assert_allclose(
            [iid["coverage"], gate["coverage"], gate["width"]],
            [float(old[k]) for k in ("iid", "marginal", "mean_width")],
            atol=1e-5,
            rtol=1e-5,
        )
        assert gate["accepted"] == int(old["accepted"])
        print(
            old["dataset"],
            old["model"],
            old["horizon"],
            f"{100 * (1 - gate['score'] / split['score']):+.2f}%",
        )
    with (OUT / "interval_comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[-1]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
