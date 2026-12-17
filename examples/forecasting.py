"""One-step streaming forecasts of noisy observations, with a regime shift."""

import math
import mlx.core as mx
from mlx_abstain import AbstentionGate, Harmonic, Stream

model = Harmonic(period=16, horizon=1)
phase = mx.random.uniform(0, 2 * math.pi, (101, 1), key=mx.random.key(12))
signal = mx.sin(mx.arange(160) * (math.pi / 8) + phase)
observed = signal + 0.015 * mx.random.normal(signal.shape, key=mx.random.key(13))
gate = AbstentionGate(mode="fast").fit(
    model, observed[:100, :64], observed[:100, 64:65]
)
stream = Stream(model, gate)
for t, value in enumerate(observed[100].tolist()):
    decision = stream.update(value if t < 80 else -value)
    if decision is not None:
        print(
            t + 1,
            decision.status,
            decision.prediction.item() if decision.accepted else decision.reason,
        )
