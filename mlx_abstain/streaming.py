from collections import deque

import mlx.core as mx


class Stream:
    """One-step residual moments for consecutive observations. Gate uses a rolling window."""

    def __init__(self, model, gate, reset_on_shift=True):
        self.model, self.gate, self.reset_on_shift = model, gate, reset_on_shift
        self.reset()

    def reset(self):
        self.history = deque(maxlen=self.gate.length)
        self.errors = deque(maxlen=self.gate.length)
        self.pending = None
        self.sse = 0.0

    def update(self, value):
        value = float(value)
        if self.pending is not None:
            e = value - self.pending
            if len(self.errors) == self.errors.maxlen:
                self.sse -= self.errors[0] ** 2
            self.errors.append(e)
            self.sse += e**2
        self.history.append(value)
        if len(self.history) < self.gate.length:
            return None
        result = self.gate.predict(self.model, mx.array(list(self.history)))
        self.pending = result.prediction[0].item()
        if self.reset_on_shift and result.reason in (
            "regime_shift",
            "NUMERICAL_FAILURE",
            "missing_data",
        ):
            self.reset()
        return result
