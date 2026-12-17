import numpy as np
import pytest
import mlx.core as mx
from mlx_abstain import AbstentionGate, Harmonic
from mlx_abstain.gate import REASONS
from mlx_abstain.metal import fused_harmonic
from benchmarks.generators import sample
from examples.m4_thermal_real import sessions, windows, evaluate


@pytest.mark.parametrize(
    "kind,reason",
    [
        ("spike", "impulsive_outliers"),
        ("hetero", "heteroscedasticity"),
        ("null_white", "null_energy"),
        ("null_ar", "null_energy"),
        ("shift", "regime_shift"),
        ("missing", "missing_data"),
        ("white", "ACCEPT"),
        ("ar", "ACCEPT"),
    ],
)
@pytest.mark.parametrize("mode", ["fast", "balanced"])
def test_reason(kind, reason, mode):
    m = Harmonic()
    g = AbstentionGate(mode=mode, change=0.12).fit(m, *sample(89000, 120)[:2])
    x = sample(89001, 100, kind)[0]
    d = g.batch(m, x)
    expected = REASONS.index(reason)
    assert int(mx.sum(d["code"] == expected).item()) >= (
        90 if kind in ("shift", "spike", "hetero") else 100
    )
    assert g.predict(m, x[0]).reason == REASONS[d["code"][0].item()]
    if kind.startswith("null"):
        assert not mx.any(d["drift_detected"]).item()
    if mode == "fast":
        assert mx.all(fused_harmonic(m, g)(x)[-1] == d["code"]).item()


def test_sensor_sample():
    first, second = sessions()
    assert first.shape == (1982, 3) and second.shape == (1407, 3)
    result, *_ = evaluate()
    assert sum(r["n"] for r in result["summary"][1:]) == result["summary"][0]["n"]
    assert result["calibration"] >= 100


def test_sensor_prefix():
    x = sessions()[1]
    y = x.copy()
    y[65:] += 100
    a, b = [windows(z, np.array([0.0, 0.9, 0.1, 0.2]), 0.5) for z in (x, y)]
    for key in a:
        if key != "error":
            assert a[key][0] == b[key][0]
    assert a["error"][0] != b["error"][0]


def test_intermediate_peaks():
    m = Harmonic()
    g = AbstentionGate(mode="fast").fit(m, *sample(90882, 120)[:2])
    x = sample(90883, 64)[0]
    x = x + mx.arange(64)[:, None] * 0.01 * (mx.arange(256) == 104)[None, :]
    assert mx.all(fused_harmonic(m, g)(x)[-1] == g.batch(m, x)["code"]).item()
