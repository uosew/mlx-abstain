import numpy as np
import mlx.core as mx
import pytest
from mlx_abstain import MultiStepGate, AbstentionGate, Harmonic
from mlx_abstain.metal import fused_harmonic
from benchmarks.generators import sample
from examples.multistep import windows


def data(k):
    x = mx.random.normal((128, 65, 3), key=mx.random.key(650))
    h = x[:, :-1, 0] + 0.1 * mx.random.normal((128, 64), key=mx.random.key(651))
    y = x[:, -1, :1] + 0.1 * mx.random.normal((128, k), key=mx.random.key(652))
    model = lambda a: mx.broadcast_to(a[:, :1], (len(a), k))
    gate = MultiStepGate(model).fit(x[:100], h[:100], y[:100], training_rmse=[0.1] * k)
    return gate, x[100:], h[100:], y[100:]


@pytest.mark.parametrize("k", [2, 3, 4, 8, 16, 24])
def test_multistep(k):
    g, x, h, y = data(k)
    d = g.batch(x, h)
    f = g.metal()
    for a, key in zip(f(x, h), ["pred", "width", "joint", "code"]):
        np.testing.assert_allclose(np.asarray(a), np.asarray(d[key]), atol=1e-5)
    assert mx.all(d["joint"] >= d["width"]).item()
    assert d["pred"].shape == y.shape
    decision = g.predict(x[0], h[0])
    assert mx.allclose(decision.ci_high, d["pred"][0] + d["joint"][0]).item()
    assert mx.allclose(
        g.predict(x[0], h[0], simultaneous=False).ci_low, d["pred"][0] - d["width"][0]
    ).item()
    assert mx.all(f(x, h * float("nan"))[-1] == 1).item()


def test_no_future():
    g, _, _, _ = data(8)
    a = np.random.default_rng(42).normal(size=(90, 3))
    b = a.copy()
    b[65:] += 100
    x, h, y = windows(a, 8)
    z, r, u = windows(b, 8)
    assert not mx.all(y[0] == u[0]).item()
    for left, right in zip(g.metal()(x, h), g.metal()(z, r)):
        assert mx.allclose(left[0], right[0]).item()


def test_bad_calls():
    g, x, h, y = data(8)
    with pytest.raises(ValueError):
        g.batch(x, h[:, 1:])
    with pytest.raises(ValueError):
        g.fit(x, h, y, training_rmse=[1] * 7)
    with pytest.raises(ValueError):
        g.fit(x, h, y, training_rmse=[0] * 8)
    with pytest.raises(ValueError):
        g.fit(x, h, y[:, 0], training_rmse=[1])
    with pytest.raises(RuntimeError):
        MultiStepGate(g.model).metal()
    f = g.metal()
    g.fit(x, h, y, training_rmse=[1] * 8)
    with pytest.raises(RuntimeError):
        f(x, h)


@pytest.mark.parametrize("kind", ["white", "ar", "shift", "hetero", "spike", "null_ar"])
def test_innovations(kind):
    m = Harmonic()
    g = AbstentionGate(mode="fast", innovations=True).fit(m, *sample(221003, 200)[:2])
    x = sample(221004, 200, kind)[0]
    assert mx.all(g.batch(m, x)["code"] == fused_harmonic(m, g)(x)[-1]).item()


def test_direct_target_isolation():
    g, x, h, y = data(4)
    out = g.batch(x, h)
    old = g.metal()
    y = mx.full(y.shape, 1e6)
    for k in ("pred", "width", "joint", "code"):
        assert mx.allclose(g.batch(x, h)[k], out[k]).item()
    assert mx.allclose(old(x, h)[0], out["pred"]).item()


def test_wide_bands():
    g, x, h, y = data(4)
    g.fit(x, h, y, training_rmse=[0.1, 0.2, 0.3, 0.4])
    p, w, j, c = g.metal()(x, h)
    assert mx.all(j >= w).item()
    assert mx.all(mx.abs(y - p) <= j + 1e-5).item()
