"""Public integration tests using independent synthetic calibration trajectories."""

from dataclasses import FrozenInstanceError

import mlx.core as mx
import numpy as np
import pytest

from mlx_abstain import AbstentionGate, Harmonic, Stream


@pytest.fixture(scope="module")
def data():
    rng = np.random.default_rng(202612)
    clean = np.sin(np.arange(132) * np.pi / 8 + rng.uniform(0, 6, (105, 1)))
    x = clean + rng.normal(0, 0.02, clean.shape)
    return mx.array(x, dtype=mx.float32), mx.array(clean, dtype=mx.float32)


@pytest.fixture(scope="module")
def model():
    return Harmonic(16, 4)


@pytest.fixture(scope="module", params=["fast", "balanced", "robust"])
def gate(request, data, model):
    x, y = data
    return AbstentionGate(mode=request.param).fit(model, x[:100, :64], y[:100, 64:68])


def test_harmonic_reference(model, data):
    windows = data[0][:6, :64]
    phase = np.arange(68) * np.pi / 8
    design = np.stack([np.sin(phase), np.cos(phase)], axis=1)
    coef = np.linalg.lstsq(design[:64], np.array(windows).T, rcond=None)[0]
    expected = coef.T @ design.T
    f = model.forecast(windows)
    np.testing.assert_allclose(np.array(f.fitted), expected[:, :64], atol=2e-6)
    for result in (model(windows), f.prediction, mx.mean(f.blocks, axis=1)):
        np.testing.assert_allclose(np.array(result), expected[:, 64:], atol=2e-6)


def test_save_load_batch(gate, data, model, tmp_path):
    path = tmp_path / "calibration.json"
    gate.save(path)
    restored = AbstentionGate.load(path)
    x = data[0][100:, :64]
    one = gate.predict(model, x[0])
    assert one.accepted and one.status == "ACCEPT"
    with pytest.raises(FrozenInstanceError):
        one.status = "ABSTAIN"
    batch = restored.batch(model, x)
    np.testing.assert_allclose(
        np.array(batch["pred"][0]), np.array(one.prediction), atol=1e-6
    )
    assert batch["code"][0].item() == 0
    assert mx.all(batch["joint"] >= batch["width"]).item()
    other = restored.predict(model, x[:1])
    assert other.diagnostics == one.diagnostics
    assert mx.all(other.ci_high == one.ci_high).item()


def test_no_future_or_peer_leakage(gate, data, model):
    x = data[0][100:]
    # Vary all future observations and every other trajectory in the batch.
    altered = mx.concatenate([x[:1, :64], mx.full((1, 68), 1e5)], axis=1)
    y = mx.concatenate([altered, -1e4 * x[1:]], axis=0)
    a, b = [gate.batch(model, z[:, :64]) for z in (x, y)]
    for key in ("pred", "rho", "width", "joint", "code", "change", "stability"):
        assert mx.all(a[key][0] == b[key][0]).item()


@pytest.mark.parametrize("value", [0.0, 1.0, 1e-30, 1e30, float("nan"), float("inf")])
def test_degenerate(gate, model, value):
    assert not gate.predict(model, mx.full((64,), value)).accepted


def test_short_and_invalid(gate, model):
    for n in (0, 1, 63):
        assert gate.predict(model, mx.zeros((n,))).reason == "INSUFFICIENT_DATA"
    with pytest.raises(ValueError):
        gate.predict(model, mx.zeros((65,)))
    with pytest.raises(RuntimeError):
        AbstentionGate().predict(model, mx.zeros((64,)))
    with pytest.raises(ValueError):
        gate.fit(model, mx.zeros((100, 64)), mx.zeros((100, 1)))


def test_stream_causal_residuals(gate, data, model):
    stream = Stream(model, gate)
    x = data[0][-1]
    for v in x[:63].tolist():
        assert stream.update(v) is None
    first = stream.update(x[63].item())
    assert first.accepted and not stream.errors
    stream.update(x[64].item())
    assert stream.errors[0] == pytest.approx(x[64].item() - first.prediction[0].item())
    for v in x[65:].tolist():
        last = stream.update(v)
    offline = gate.predict(model, x[-64:])
    assert offline.rho_hat == pytest.approx(last.rho_hat)
    assert len(stream.history) == len(stream.errors) == 64
    assert stream.sse == pytest.approx(sum(e**2 for e in stream.errors))
    stream.reset()
    assert not stream.history and not stream.errors and stream.pending is None


def test_stream_resets_on_shift(gate, data, model):
    stream = Stream(model, gate)
    x = data[0][-1, :64].tolist()
    for v in x[:48] + [v * 1.5 for v in x[48:]]:
        decision = stream.update(v)
    assert decision.reason == "regime_shift"
    assert not stream.history and stream.pending is None
