"""Direct, consecutive forecasts. Thermal inputs stop at the current second."""

import numpy as np
from mlx_abstain import MultiStepGate

if __package__:
    from .nonharmonic import Predictor, array, sessions
else:
    from nonharmonic import Predictor, array, sessions


def fit_direct(data, horizon, hidden):
    x = data[..., :-horizon, :].reshape(-1, data.shape[-1])
    y = np.lib.stride_tricks.sliding_window_view(
        data[..., 1:, 0], horizon, axis=-1
    ).reshape(-1, horizon)
    model = Predictor(x, y, hidden)
    residual = np.asarray(model(array(x))) - y
    return model, np.sqrt(np.mean(residual**2, axis=0)).astype("float32")


def windows(data, horizon, length=64, stride=4):
    origins = np.arange(length, len(data) - horizon, stride)
    idx = origins[:, None] + np.arange(-length, 1)
    return (
        array(data[idx]),
        array(data[idx[:, 1:], 0]),
        array(data[origins[:, None] + np.arange(1, horizon + 1), 0]),
    )


def thermal(horizon=8, hidden=0):
    first, second = sessions()
    model, rmse = fit_direct(first[:800], horizon, hidden)
    gate = MultiStepGate(model).fit(*windows(first[800:], horizon), training_rmse=rmse)
    return model, gate, windows(second, horizon)


if __name__ == "__main__":
    for hidden in (0, 16):
        model, gate, (x, h, y) = thermal(8, hidden)
        decision = gate.predict(x[0], h[0])
        print("MLP" if hidden else "ARX", decision.status, decision.prediction)
        p, w, j, c = gate.metal()(x, h)
        print(
            "Joint coverage",
            np.mean(np.all(np.abs(np.asarray(p - y)) <= np.asarray(j), axis=1)),
        )
