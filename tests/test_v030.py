import numpy as np
import mlx.core as mx
import pytest
from mlx_abstain import CausalGate, AbstentionGate, Harmonic
from mlx_abstain.metal import fused_harmonic
from benchmarks.generators import sample
from examples.nonharmonic import thermal


def data(n=64):
    x = mx.random.normal((128, n + 1, 3), key=mx.random.key(672))
    y = mx.tanh(x[:, :, 1]) + 0.07 * mx.random.normal(
        (128, n + 1), key=mx.random.key(673)
    )
    g = CausalGate(lambda a: mx.tanh(a[:, 1])).fit(
        x[:100], y[:100, :-1], y[:100, -1], training_rmse=0.07
    )
    return g, x[100:], y[100:]


@pytest.mark.parametrize("n", [32, 64, 128, 256])
def test_generic_causal(n):
    g, x, y = data(n)
    h = y[:, :-1]
    d = g.batch(x, h)
    p, w, c = g.metal()(x, h)
    assert mx.allclose(p, d["pred"], atol=2e-6).item()
    assert mx.allclose(w, d["width"], atol=2e-6).item()
    assert mx.all(c == d["code"]).item()
    assert mx.allclose(p, mx.tanh(x[:, -1, 1])).item()
    assert g.predict(x[0], h[0]).prediction.item() == pytest.approx(p[0].item())


def test_history_isolation():
    g, x, y = data()
    before = g.batch(x, y[:, :-1])
    y = mx.where(mx.arange(y.shape[1]) == y.shape[1] - 1, 1e6, y)
    after = g.batch(x[:1], y[:1, :-1])
    for key in before:
        assert mx.allclose(before[key][:1], after[key]).item()


def test_bad_calls():
    g, x, y = data()
    with pytest.raises(ValueError):
        g.batch(x, y)
    with pytest.raises(ValueError):
        g.batch(x[:, :33], y[:, :32])
    with pytest.raises(ValueError):
        g.fit(x, y[:, :-1], y[:, -1], training_rmse=0)
    with pytest.raises(RuntimeError):
        CausalGate(lambda z: z[:, 0]).metal()
    with pytest.raises(ValueError):
        CausalGate(lambda z: z).fit(x, y[:, :-1], y[:, -1], training_rmse=1.0)
    assert g.predict(x[0], y[0, :-1] * float("nan")).reason == "missing_data"


@pytest.mark.parametrize("hidden", [0, 16])
def test_real_model(hidden):
    m, g, (x, h, y) = thermal(hidden)
    p, w, c = g.metal()(x, h)
    assert mx.allclose(p, m(x[:, -1]), atol=2e-5).item()
    assert mx.all(c == g.batch(x, h)["code"]).item()
    assert mx.all(mx.isfinite(w) & (w > 0)).item()
    assert len(y) == 336


@pytest.mark.parametrize("kind", ["white", "ar", "spike", "hetero", "shift", "null_ar"])
def test_sensitive(kind):
    m = Harmonic()
    g = AbstentionGate(mode="fast", sensitive=True).fit(m, *sample(440002, 100)[:2])
    x = sample(440003, 100, kind)[0]
    assert mx.all(g.batch(m, x)["code"] == fused_harmonic(m, g)(x)[-1]).item()


def test_reversal():
    g, x, y = data()
    h = y[:, :-1] + mx.where(
        mx.arange(64) == 23, 1.0, mx.where(mx.arange(64) == 24, -1.0, 0.0)
    )
    assert mx.all(g.batch(x, h)["code"] == 10).item()
    assert mx.all(g.metal()(x, h)[-1] == 10).item()
