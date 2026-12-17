import json
from dataclasses import asdict

import mlx.core as mx
import numpy as np
import pytest
from scipy.stats import norm

from mlx_abstain.calibration import (
    SplitCalibration,
    conformal_quantile,
    continuous_ece,
    coverage,
    interval_score,
)
from mlx_abstain.uncertainty import (
    conservative_se,
    jackknife,
    moving_block_bootstrap,
    prediction_interval,
)


@pytest.mark.parametrize("block", [1, 2, 4])
@pytest.mark.parametrize("custom", [True, False])
def test_jackknife_reference(block, custom):
    x = np.random.default_rng(42).normal(size=(16, 3)).astype(np.float32)
    estimator = (lambda a: mx.mean(a**2, axis=0)) if custom else None
    estimate, se, cov = jackknife(mx.array(x), estimator, block)
    data = x**2 if custom else x
    rep = [
        np.delete(data, slice(i, i + block), axis=0).mean(axis=0)
        for i in range(0, 16, block)
    ]
    expected = np.cov(rep, rowvar=False, ddof=0) * (len(rep) - 1)
    np.testing.assert_allclose(np.array(estimate), data.mean(axis=0), atol=1e-6)
    np.testing.assert_allclose(np.array(cov), expected, atol=1e-6)
    np.testing.assert_allclose(np.array(se), np.sqrt(expected.diagonal()), atol=1e-6)


def test_bootstrap_paired_gaps():
    x = mx.arange(6.0)
    kwargs = dict(block_size=3, draws=20, indices=[0, 1, 2, 8, 9, 10], seed=2)
    a = moving_block_bootstrap(x, **kwargs, estimator=lambda a: a)
    b = moving_block_bootstrap(x, **kwargs)
    assert mx.all(mx.mean(a, axis=1) == b).item()
    assert mx.all(a.reshape(-1, 3)[:, 0] % 3 == 0).item()
    assert mx.all(a.reshape(-1, 3)[:, 2] - a.reshape(-1, 3)[:, 0] == 2).item()
    assert not mx.all(b == b[0]).item()


def test_bounds():
    a, b = prediction_interval(mx.array([0.0]), mx.array([3.0]), 4.0)
    assert a.item() == pytest.approx(-5 * norm.ppf(0.975))
    assert b.item() == pytest.approx(-a.item())
    assert conservative_se(mx.array([1.0, 2.0]), mx.array([3.0, 1.0])).tolist() == [
        3.0,
        2.0,
    ]


def test_frozen_calibration():
    x = mx.stack([mx.arange(100.0), mx.arange(99.0, -1.0, -1.0)], axis=1)
    assert conformal_quantile(x).tolist() == [95.0, 95.0]
    assert conformal_quantile(x, simultaneous=True).item() == 97
    fit = SplitCalibration.fit(x)
    restored = SplitCalibration(**json.loads(json.dumps(asdict(fit))))
    low, high = restored.interval(mx.zeros_like(x))
    assert coverage(x, low, high).item() == pytest.approx(0.96)
    assert coverage(x, low, high, True).item() == pytest.approx(0.92)
    assert SplitCalibration.fit(x, simultaneous=True).interval(x)[1].shape == x.shape


def test_scores():
    assert continuous_ece([0.1, 0.3, 0.7], [0.1, 0.5, 0.7]).item() == pytest.approx(0.1)
    assert (
        interval_score(mx.array([2.0]), mx.array([0.0]), mx.array([1.0])).item() == 41
    )


@pytest.mark.parametrize(
    "call",
    [
        lambda: jackknife(mx.arange(5.0), block_size=2),
        lambda: moving_block_bootstrap(mx.arange(3.0), 2, indices=[1, 4, 7]),
        lambda: conformal_quantile(mx.arange(10.0)),
        lambda: conformal_quantile(mx.array([float("nan")] * 100)),
        lambda: continuous_ece([0, 0], [1, 1]),
        lambda: prediction_interval(mx.array([1.0]), -1.0, 2.0),
        lambda: coverage(mx.array([]), mx.array([]), mx.array([])),
    ],
)
def test_invalid(call):
    with pytest.raises(ValueError):
        call()
