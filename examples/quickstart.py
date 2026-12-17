import mlx.core as mx
from mlx_abstain import AbstentionGate, Harmonic

model = Harmonic(period=32, horizon=8)
phase = mx.random.uniform(0, 6.28, (101, 1), key=mx.random.key(10))
clean = mx.sin(mx.arange(136) * (mx.pi / 16) + phase)
observed = clean + 0.02 * mx.random.normal(clean.shape, key=mx.random.key(11))
gate = AbstentionGate().fit(model, observed[:100, :128], clean[:100, 128:])
decision = gate.predict(model, observed[100, :128])
print(decision.status, decision.prediction if decision.accepted else decision.reason)
