import mlx.core as mx
import numpy as np
import pytest
from scipy.stats import chi2

from mlx_abstain.residuals import acf, diagnostics, ljung_box
from mlx_abstain.stability import relative_spread, support_stability


@pytest.mark.parametrize("n,k", [(100, 8), (1025, 35), (70, 1)])
def test_reference(n, k):
    x = np.random.default_rng(42).standard_normal((4, n))
    x -= x.mean(axis=-1, keepdims=True)
    ref = np.stack(
        [(x[:, lag:] * x[:, :-lag]).sum(1) / (x * x).sum(1) for lag in range(1, k + 1)],
        axis=1,
    )
    lags = np.arange(1, k + 1)
    q = n * (n + 2) * np.sum(ref**2 / (n - lags), axis=1)
    values = mx.array(x.astype(np.float32))
    np.testing.assert_allclose(acf(values, k), ref, atol=1e-6)
    d = diagnostics(values, k)
    np.testing.assert_allclose(d["q"], q, rtol=2e-5, atol=1e-6)
    nw = 1 + 2 * np.sum(ref * (1 - lags / (k + 1)), axis=1)
    np.testing.assert_allclose(d["hac"], nw, atol=2e-6)
    for dof in range(min(2, k)):
        stat, p = ljung_box(values, k, dof)
        np.testing.assert_allclose(stat, q, rtol=2e-5, atol=1e-6)
        np.testing.assert_allclose(p, chi2.sf(q, k - dof), atol=3e-6)


def test_invalid():
    r = mx.array([[1.0, 1.0, 1.0, 1.0], [1.0, 4.0, float("nan"), 0.0]])
    d = diagnostics(r)
    assert not mx.any(d["valid"]).item()
    assert mx.all(d["ess"] == 0).item()
    assert mx.all(mx.isnan(ljung_box(r, 2)[1])).item()
    for x in [mx.array([]), mx.arange(3)]:
        with pytest.raises(ValueError):
            diagnostics(x)
    with pytest.raises(ValueError):
        ljung_box(r, 2, 2)


def test_change_detection_and_prefix():
    x = np.random.default_rng(9).normal(size=128)
    x[96:] += 8
    original = diagnostics(mx.array(x[:96]))
    d = diagnostics(mx.array(x))
    assert d["drift"].item() > 2
    x[96:] *= 10000
    assert diagnostics(mx.array(x))["hetero"].item() > 10
    for name, value in diagnostics(mx.array(x)[:96]).items():
        assert value.item() == original[name].item()
    x[96:] = 0
    x[-1] = 100
    assert diagnostics(mx.array(x))["outliers"].item() >= 1 / 128


def test_negative_dependence():
    d = diagnostics(mx.array([1.0, -1.0] * 100))
    assert d["rho"].item() < -0.99
    assert d["ess"].item() == 200
    assert d["ar1"].item() < 1


def test_stability():
    x = mx.array([[[1.0, 0.0], [1.0, 0.0], [1.0, 1.0]], [[0.0, 0.0]] * 3])
    np.testing.assert_allclose(support_stability(x), [2 / 3, 1])
    np.testing.assert_allclose(relative_spread(x), [np.sqrt(0.2), 0], atol=1e-6)
    np.testing.assert_allclose(relative_spread(x * 1e22), [np.sqrt(0.2), 0], atol=1e-6)
    with pytest.raises(ValueError):
        relative_spread(x[:, :1])
