import mlx.core as mx
import numpy as np


def sample(seed, n, kind="white", rho=None, noise=0.03):
    """Steady response of tau*y' + y = A*sin(w*t + phase), unit sample time."""
    rng = np.random.default_rng(seed)
    t = np.arange(264)
    w = 2 * np.pi / 32
    tau = rng.uniform(1, 10, (n, 1))
    phase = rng.uniform(-np.pi, np.pi, (n, 1))
    amp = rng.uniform(0.5, 2, (n, 1)) / np.hypot(1, w * tau)
    z = amp * np.sin(w * t + phase - np.arctan(w * tau))
    r = (0.75 if kind in ("ar", "null_ar") else 0.0) if rho is None else rho
    e = rng.normal(size=z.shape)
    for j in range(1, len(t)):
        e[:, j] = r * e[:, j - 1] + np.sqrt(1 - r * r) * e[:, j]
    observed = z + noise * amp / np.sqrt(2) * e
    if kind.startswith("null"):
        observed = e
    if kind == "shift":
        start = rng.integers(184, 225, (n, 1))
        sign = rng.choice([-1, 1], (n, 1))
        z = z + sign * amp * np.where(
            np.arange(n)[:, None] % 2 == 0, (t >= start), np.maximum(t - start, 0) / 48
        )
        observed = z + noise * amp / np.sqrt(2) * e
    if kind == "walk":
        observed = e.cumsum(axis=1)
    if kind == "spike":
        observed[:, 220] += amp[:, 0] * 3
    if kind == "hetero":
        observed[:, 192:] = z[:, 192:] + noise * amp * 6 * e[:, 192:]
    if kind == "missing":
        observed[:, 100] = np.nan
    if kind == "tiny":
        observed *= 1e-13
    return tuple(
        mx.array(a.astype("float32"))
        for a in (observed[:, :256], z[:, 256:], observed[:, 256:])
    )
