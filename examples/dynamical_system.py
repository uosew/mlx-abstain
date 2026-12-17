"""Predict a harmonic oscillator's latent displacement from noisy measurements."""

import math
import mlx.core as mx
from mlx_abstain import AbstentionGate, Harmonic

# Exact solution of x'' + omega^2 x = 0 for random initial states.
omega = 2 * math.pi / 32
t = mx.arange(264)
x0, v0 = mx.random.normal((2, 201, 1), key=mx.random.key(31))
latent = x0 * mx.cos(omega * t) + v0 / omega * mx.sin(omega * t)
x = latent[:, :256] + 0.05 * mx.random.normal((201, 256), key=mx.random.key(32))
model = Harmonic(period=32, horizon=8)
gate = AbstentionGate(mode="robust").fit(model, x[:-1], latent[:-1, 256:])
result = gate.batch(model, x[-1:])
print("Decision code", result["code"].item())
if result["code"].item() == 0:
    print("Latent displacement", result["pred"])
    print("Simultaneous 95% half-width", result["joint"])
