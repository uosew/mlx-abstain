"""Rebuild the browser replay from the bundled identification sessions on a Mac."""

import csv
import json
from pathlib import Path

import numpy as np

from examples.multistep import sessions, thermal, windows
from mlx_abstain.gate import REASONS


def main():
    model, gate, (x, history, y) = thermal(16, 16)
    pred, adaptive, _, codes = map(np.asarray, gate.metal()(x, history))
    scale = gate.base._stats(gate._outputs(x, history, 16)[:, :, 0], history)[3]
    cal_x, _, cal_y = windows(sessions()[0][800:], 16)
    errors = abs(np.asarray(model(cal_x[:, -1]) - cal_y))
    split = np.sort(errors, axis=0)[int(np.ceil((len(errors) + 1) * 0.95)) - 1]
    widths = {
        "IID": 1.959964 * np.asarray(scale)[:, None],
        "Split": split,
        "mlx-abstain": adaptive,
    }
    # Count hits before rounding coordinates for the browser.
    with Path("results/interval_comparison.csv").open() as f:
        reference = {
            r["method"]: r
            for r in csv.DictReader(f)
            if (r["dataset"], r["model"], r["horizon"]) == ("M4", "MLP16", "16")
        }
    hits = {}
    for method, width in widths.items():
        hit = abs(pred - np.asarray(y)) <= width
        hits[method] = hit.astype(int)
        row = reference[method]
        np.testing.assert_allclose(
            [hit.mean(), 2 * width.mean(), *hit.mean(axis=0)],
            [
                float(row[k])
                for k in ("coverage", "width", *(f"step_{i + 1}" for i in range(16)))
            ],
            atol=1e-5,
        )
    assert (codes == 0).sum() == int(reference["mlx-abstain"]["accepted"])
    assert len(pred) == 332
    data = {
        "actual": sessions()[1][:, 0],
        "forecast": pred,
        "reason": [REASONS[int(c)] if c else "" for c in codes],
        "width": widths,
        "hits": hits,
    }

    def encode(array):
        if array.dtype.kind == "f":
            return array.astype(float).round(5).tolist()
        return array.tolist()

    payload = json.dumps(data, default=encode, allow_nan=False, separators=(",", ":"))
    Path("docs/replay.js").write_text("const replay = " + payload + ";\n")


if __name__ == "__main__":
    main()
