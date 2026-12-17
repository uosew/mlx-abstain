"""Fixed-design MLX least squares for a known forcing period."""

import math

import mlx.core as mx

from .types import Forecast


class Harmonic:
    def __init__(self, period=32, horizon=8):
        if period < 4 or horizon < 1:
            raise ValueError("invalid design")
        self.period = period
        t = mx.arange(period + horizon) * (2 * math.pi / period)
        design = mx.stack([mx.sin(t), mx.cos(t)], axis=1)
        self.project = design[:period] * (2 / period)
        self.history = design[:period].T
        self.future = design[period:].T
        mx.eval(self.project, self.history, self.future)

    def __call__(self, x):
        blocks = x.reshape(x.shape[0], -1, self.period) @ self.project
        return blocks.mean(axis=1) @ self.future

    def forecast(self, x):
        n = x.shape[1]
        blocks = x.reshape(x.shape[0], -1, self.period) @ self.project
        c = blocks.mean(axis=1)
        fitted = mx.tile(c @ self.history, (1, n // self.period))
        return Forecast(
            fitted, c @ self.future, blocks @ self.future, mx.array(math.sqrt(2 / n))
        )
