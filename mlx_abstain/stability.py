"""Agreement over independent fits, perturbations or temporal blocks."""

import mlx.core as mx


def _replicas(samples, axis):
    if not 1 <= axis < samples.ndim or samples.shape[axis] < 2 or not samples.size:
        raise ValueError("expected [batch, replicas, ...] with at least two replicas")
    x = mx.moveaxis(samples.astype(mx.float32), axis, 1)
    return x.reshape(x.shape[0], x.shape[1], -1)


def relative_spread(samples, axis=1, floor=1e-8):
    """Across-fit RMS dispersion divided by RMS consensus, one value per batch."""
    if floor <= 0:
        raise ValueError("floor must be positive")
    x = _replicas(samples, axis)
    scale = mx.maximum(mx.max(mx.abs(x), axis=(1, 2), keepdims=True), floor)
    x = x / scale
    center = mx.mean(x, axis=1, keepdims=True)
    spread = mx.sqrt(mx.mean((x - center) ** 2, axis=(1, 2)))
    rms = mx.sqrt(mx.mean(center**2, axis=(1, 2)))
    return spread / mx.maximum(rms, mx.maximum(floor / scale[:, 0, 0], 1e-30))


def support_stability(samples, threshold=1e-6, axis=1):
    """Fraction of replicas exactly matching majority support. Ties are inactive."""
    if threshold < 0:
        raise ValueError("threshold must be nonnegative")
    x = _replicas(samples, axis)
    active = mx.abs(x) > threshold
    majority = mx.sum(active, axis=1, keepdims=True) > x.shape[1] / 2
    matches = mx.all(active == majority, axis=-1)
    return mx.where(
        mx.all(mx.isfinite(x), axis=(1, 2)),
        mx.mean(matches.astype(mx.float32), axis=1),
        0.0,
    )
