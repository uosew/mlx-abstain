import json

import mlx.core as mx
import pytest

from mlx_abstain import AbstentionGate, Harmonic
from mlx_abstain.metrics import risk_coverage


def test_invalid_artifact(tmp_path):
    p = tmp_path / "gate.json"
    x = mx.random.normal((100, 64), key=mx.random.key(42))
    g = AbstentionGate().fit(Harmonic(16, 1), x, x[:, :1])
    g.save(p)
    with pytest.raises(ValueError):
        g.batch(Harmonic(16, 8), x)
    with pytest.raises(ValueError):
        g.batch(Harmonic(32, 1), x)
    v = json.loads(p.read_text())
    v["factors"][0][0] = -1
    p.write_text(json.dumps(v))
    with pytest.raises(ValueError):
        AbstentionGate.load(p)


def test_aurc():
    _, r, auc = risk_coverage(mx.array([1.0, 0.0]), mx.array([2.0, 1.0]))
    assert r.tolist() == [0.0, 0.5] and auc.item() == 0.25


@pytest.mark.parametrize("mode", ["fast", "balanced", "robust"])
def test_compiled(mode):
    x = mx.random.normal((100, 64), key=mx.random.key(42))
    m = Harmonic(16, 8)
    g = AbstentionGate(mode=mode).fit(m, x, x[:, :8])
    fn = g.compiled(m)
    for z in [x[:1], x[1:2], x[:32]]:
        batch = g.batch(m, z)
        for a, k in zip(fn(z), ["pred", "width", "joint", "code"]):
            assert mx.allclose(a, batch[k], atol=1e-5).item()
