import numpy as np
import mlx.core as mx
import pytest
from mlx_abstain import CausalGate, MultiSensorGate, MultiStepGate


def example():
    rng = np.random.default_rng(42)
    x = mx.array(rng.normal(size=(240, 33, 3)).astype(np.float32))
    y = x[:, :, :2] + mx.array(rng.normal(0, 0.1, (240, 33, 2)).astype(np.float32))
    return x, y[:, :32], y[:, 32]


def test_energy_optional():
    x, h, y = example()
    zero = lambda r: mx.zeros((len(r),), dtype=mx.float32)
    old = CausalGate(zero).fit(x, h[:, :, 0], y[:, 0], training_rmse=1.0)
    new = CausalGate(zero, min_energy=None).fit(
        x, h[:, :, 0], y[:, 0], training_rmse=1.0
    )
    assert mx.all(old.batch(x, h[:, :, 0])["code"] == 2).item()
    assert mx.all(new.batch(x, h[:, :, 0])["code"] != 2).item()
    with pytest.raises(ValueError):
        CausalGate(zero, min_energy=-1)


def test_multistep_energy_optional():
    x, h, y = example()
    zero = lambda r: mx.zeros((len(r), 2), dtype=mx.float32)
    g = MultiStepGate(zero, min_energy=None).fit(
        x, h[:, :, 0], y, training_rmse=[1.0, 1.0]
    )
    assert mx.all(g.batch(x, h[:, :, 0])["code"] != 2).item()


def test_joint_alarm_and_isolation():
    x, h, y = example()
    g = MultiSensorGate(lambda r: r[:, :2]).fit(
        x[:160], h[:160], y[:160], training_rmse=[0.1, 0.1]
    )
    d = g.batch(x[160:], h[160:])
    assert d["pred"].shape == (80, 2)
    assert d["alarm"].shape == (80,)
    assert mx.mean(d["alarm"].astype(mx.float32)).item() < 0.3
    changed = g.batch(x[160:], h[160:] + 10)
    assert mx.all(changed["alarm"]).item()
    assert mx.array_equal(d["pred"], changed["pred"]).item()
    bad = g.batch(x[160:], h[160:] * float("nan"))
    assert not mx.any(bad["valid"]).item()
    assert mx.all(bad["abstain"]).item()
    assert not mx.any(bad["alarm"]).item()


def test_verified_recalibration():
    x, h, y = example()
    g = MultiSensorGate(lambda r: r[:, :2]).fit(
        x[:160], h[:160], y[:160], training_rmse=[0.1, 0.1]
    )
    before = g.batch(x[160:], h[160:] + 10)
    with pytest.raises(ValueError):
        g.recalibrate(x[:160], h[:160] + 10, y[:160] + 10)
    g.recalibrate(x[:160], h[:160] + 10, y[:160] + 10, verified_healthy=True)
    after = g.batch(x[160:], h[160:] + 10)
    assert mx.all(before["alarm"]).item()
    assert mx.mean(after["alarm"].astype(mx.float32)).item() < 0.3


@pytest.mark.skipif(not mx.metal.is_available(), reason="Metal needed")
def test_energy_optional_metal():
    x, h, y = example()
    zero = lambda r: mx.zeros((len(r),), dtype=mx.float32)
    for energy in [None, 1.0, 2.0]:
        g = CausalGate(zero, min_energy=energy).fit(
            x, h[:, :, 0], y[:, 0], training_rmse=1.0
        )
        assert mx.array_equal(
            g.batch(x, h[:, :, 0])["code"], g.metal()(x, h[:, :, 0])[-1]
        ).item()


def test_no_future_feature_effect_on_alarm():
    x, h, y = example()
    g = MultiSensorGate(lambda r: r[:, :2]).fit(
        x[:160], h[:160], y[:160], training_rmse=[0.1, 0.1]
    )
    d = g.batch(x[160:], h[160:])
    z = mx.concatenate([x[160:, :-1], x[160:, -1:] + 100], axis=1)
    e = g.batch(z, h[160:])
    assert mx.array_equal(d["score"], e["score"]).item()
    assert mx.array_equal(d["alarm"], e["alarm"]).item()
    assert not mx.array_equal(d["pred"], e["pred"]).item()


@pytest.mark.skipif(not mx.metal.is_available(), reason="Metal needed")
def test_multistep_energy_optional_metal():
    x, h, y = example()
    zero = lambda r: mx.zeros((len(r), 2), dtype=mx.float32)
    for energy in [None, 1.0, 2.0]:
        g = MultiStepGate(zero, min_energy=energy).fit(
            x, h[:, :, 0], y, training_rmse=[1.0, 1.0]
        )
        out = g.batch(x, h[:, :, 0])
        for a, k in zip(g.metal()(x, h[:, :, 0]), ["pred", "width", "joint", "code"]):
            assert mx.allclose(a, out[k], atol=1e-5).item()
