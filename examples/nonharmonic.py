"""MLX ARX and residual MLP on S01/S02. Only NumPy and MLX needed."""

import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx_abstain import CausalGate

if __package__:
    from .m4_thermal_real import sessions
else:
    from m4_thermal_real import sessions


def array(x):
    return mx.array(x, dtype=mx.float32)


class Predictor(nn.Module):
    """Standardized affine ARX with optional nonlinear residual branch."""

    def __init__(self, x, y, hidden=0):
        super().__init__()
        self.center = array(x.mean(0))
        self.scale = array(np.maximum(x.std(0), 1e-5))
        z = (array(x) - self.center) / self.scale
        target = array(y - y.mean(axis=0))
        self.bias = array(y.mean(axis=0))
        self.linear = mx.linalg.solve(
            z.T @ z + 0.001 * mx.eye(z.shape[1]), z.T @ target, stream=mx.cpu
        )
        self.hidden = hidden
        if hidden:
            k1, k2 = mx.random.split(mx.random.key(701))
            w = mx.random.normal((z.shape[1], hidden), key=k1) * 0.35
            b = mx.zeros((hidden,))
            out = mx.random.normal((hidden,) + y.shape[1:], key=k2) * 0.01
            residual = target - z @ self.linear

            def objective(params):
                w, b, out = params
                err = mx.tanh(z @ w + b) @ out - residual
                return mx.mean(err**2) + 0.001 * (mx.mean(w * w) + mx.mean(out * out))

            step = mx.compile(mx.grad(objective))
            params = (w, b, out)
            first = second = tuple(mx.zeros_like(v) for v in params)
            for i in range(1, 301):
                grad = step(params)
                first = tuple(0.9 * a + 0.1 * d for a, d in zip(first, grad))
                second = tuple(0.999 * a + 0.001 * d * d for a, d in zip(second, grad))
                params = tuple(
                    v
                    - 0.005 * (a / (1 - 0.9**i)) / (mx.sqrt(b / (1 - 0.999**i)) + 1e-7)
                    for v, a, b in zip(params, first, second)
                )
                mx.eval(*params, *first, *second)
            self.w, self.b, self.out = params
        mx.eval(self.parameters())

    def __call__(self, x):
        z = (x - self.center) / self.scale
        pred = z @ self.linear + self.bias
        if self.hidden:
            pred = pred + mx.tanh(z @ self.w + self.b) @ self.out
        return pred


def rows(data, length=64, stride=4):
    origins = np.arange(length, len(data) - 1, stride)
    idx = origins[:, None] + np.arange(-length, 1)
    return array(data[idx]), array(data[idx[:, 1:], 0]), array(data[origins + 1, 0])


def train(data, hidden):
    x, y = data[..., :-1, :].reshape(-1, data.shape[-1]), data[..., 1:, 0].reshape(-1)
    m = Predictor(x, y, hidden)
    rmse = mx.sqrt(mx.mean((m(array(x)) - array(y)) ** 2)).item()
    return m, rmse


def thermal(hidden):
    first, second = sessions()
    m, pool = train(first[:800], hidden)
    g = CausalGate(m).fit(*rows(first[800:]), training_rmse=pool)
    return m, g, rows(second)


if __name__ == "__main__":
    for hidden in (0, 16):
        model, gate, (x, h, y) = thermal(hidden)
        d = gate.batch(x, h)
        print(
            "MLP" if hidden else "ARX",
            gate.predict(x[0], h[0]).reason,
            "coverage",
            mx.mean((mx.abs(y - d["pred"]) <= d["width"]).astype(mx.float32)).item(),
            "accepted",
            mx.sum(d["code"] == 0).item(),
            "/",
            len(y),
        )
