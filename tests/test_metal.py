import mlx.core as mx
import pytest
from mlx_abstain import Harmonic, AbstentionGate
from mlx_abstain.metal import fused_harmonic


def test_fused():
    m = Harmonic()
    t = mx.arange(264) * mx.pi / 16
    y = mx.sin(t + mx.arange(128)[:, None])
    x = y[:, :256] + 0.03 * mx.random.normal((128, 256), key=mx.random.key(812))
    g = AbstentionGate(mode="fast").fit(m, x, y[:, 256:])
    f = fused_harmonic(m, g)
    for a in [
        x[:1],
        x,
        x * 10,
        x[:, ::-1],
        mx.zeros_like(x),
        mx.random.normal(x.shape, key=mx.random.key(78)),
    ]:
        for u, v in zip(f(a), g.compiled(m)(a)):
            assert mx.allclose(u, v, atol=2e-5).item()
    assert f(x[:1] * float("nan"))[-1].item() == 1
    with pytest.raises(ValueError):
        f(x[:, :64])
    with pytest.raises(ValueError):
        fused_harmonic(Harmonic(16, 8), g)
