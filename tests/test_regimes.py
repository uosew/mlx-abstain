import numpy as np
import pytest

pytest.importorskip("sklearn")
from mlx_abstain import OperatingRegimeGate, RegimeFeatures


def test_causal_features_and_commissioning():
    rng = np.random.default_rng(42)
    a = rng.normal(size=(256, 3))
    enc = RegimeFeatures()
    with pytest.raises(ValueError):
        enc.fit(a)
    enc.fit(a, verified_healthy=True)
    with pytest.raises(ValueError):
        enc.commission(a[:128])
    context = enc.commission(a[:128], verified_healthy=True)
    hist = np.stack([a[128:192], a[160:224]])
    f = enc.transform(hist, context)
    assert f.shape == (2, 45)
    a[224:] += 1e6
    np.testing.assert_array_equal(f, enc.transform(hist, context))
    assert ctx_unchanged(enc, context, a[:128])


def ctx_unchanged(enc, context, prefix):
    return context == enc.commission(prefix, verified_healthy=True)


def test_separate_multiregime_calibration():
    rng = np.random.default_rng(42)

    def data(n):
        return np.concatenate([rng.normal(-8, 1, (n, 3)), rng.normal(8, 1, (n, 3))])

    train = data(300)
    cal = data(250)
    test = data(500)
    g = OperatingRegimeGate(n_regimes=2, alarm_rate=0.05, min_regime_rows=100)
    with pytest.raises(ValueError):
        g.fit_reference(train)
    g.fit_reference(train, verified_healthy=True)
    with pytest.raises(RuntimeError):
        g.batch(test)
    with pytest.raises(ValueError):
        g.calibrate(cal)
    g.calibrate(cal, verified_healthy=True)
    out = g.batch(test)
    assert out["valid"].all()
    assert out["local_calibration"].all()
    assert out["alarm"].mean() < 0.10
    assert g.batch(np.full((20, 3), 30.0))["alarm"].all()
    invalid = g.batch(np.full((2, 3), np.nan))
    assert not invalid["valid"].any()
    assert not invalid["alarm"].any()
    assert np.all(invalid["regime"] == -1)
    g.fit_reference(train, verified_healthy=True)
    with pytest.raises(RuntimeError):
        g.batch(test)


def test_pooled_fallback_and_insufficient_rank():
    rng = np.random.default_rng(8)
    train = np.concatenate(
        [rng.normal(-5, 0.1, (300, 2)), rng.normal(5, 0.1, (300, 2))]
    )
    cal = rng.normal(-5, 0.1, (100, 2))
    g = OperatingRegimeGate(
        n_regimes=2, min_regime_rows=50, alarm_rate=0.05
    ).fit_reference(train, verified_healthy=True)
    with pytest.raises(ValueError):
        g.calibrate(cal[:5], verified_healthy=True)
    g.calibrate(cal, verified_healthy=True)
    out = g.batch(np.array([[5.0, 5.0], [-5.0, -5.0]]))
    assert out["local_calibration"].tolist() == [False, True]


@pytest.mark.parametrize("method", ["extra_trees", "boosted"])
def test_supervised_optional(method):
    rng = np.random.default_rng(3)
    train = np.concatenate([rng.normal(0, 1, (400, 3)), rng.normal(8, 1, (200, 3))])
    labels = np.r_[np.zeros(400), np.ones(200)]
    g = OperatingRegimeGate(
        method=method, n_regimes=2, alarm_rate=0.05, min_regime_rows=100
    )
    with pytest.raises(ValueError):
        g.fit_reference(train, verified_healthy=True)
    g.fit_reference(train, labels)
    g.calibrate(rng.normal(0, 1, (500, 3)), verified_healthy=True)
    test = g.batch(
        np.concatenate([rng.normal(0, 1, (200, 3)), rng.normal(8, 1, (200, 3))])
    )
    assert test["alarm"][:200].mean() < 0.10
    assert test["alarm"][200:].mean() > 0.95


def test_group_calibration_and_margin():
    import numpy as np
    from mlx_abstain.regimes import OperatingRegimeGate
    rng = np.random.default_rng(42)
    ref = rng.normal(size=(100, 2))
    cal = np.r_[rng.normal(size=(50, 2)), rng.normal(3, 1, (50, 2))]
    groups = np.repeat([0, 1], 50)
    gate = OperatingRegimeGate(n_regimes=1).fit_reference(ref, verified_healthy=True)
    gate.calibrate(cal, verified_healthy=True)
    base = gate.thresholds.copy()
    gate.calibrate(cal, verified_healthy=True, groups=groups)
    assert np.all(gate.thresholds >= base)
    group = gate.thresholds.copy()
    assert gate.calibration_rank_resolved
    gate.calibrate(cal, verified_healthy=True, groups=groups, margin=1)
    assert np.all(gate.thresholds >= group)


def test_small_calibration_explicit():
    import numpy as np
    import pytest
    from mlx_abstain.regimes import OperatingRegimeGate
    gate = OperatingRegimeGate(n_regimes=1).fit_reference(np.arange(20).reshape(-1, 1), verified_healthy=True)
    with pytest.raises(ValueError):
        gate.calibrate([[0], [1]], verified_healthy=True)
    gate.calibrate([[0], [1]], verified_healthy=True, allow_small_sample=True)
    assert not gate.calibration_rank_resolved
