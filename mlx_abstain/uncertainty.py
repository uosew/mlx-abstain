"""Resampling for real MLX data, with sampling units along the first axis."""

from statistics import NormalDist

import mlx.core as mx


def _validate(x, block_size):
    if (
        not x.ndim
        or not x.size
        or not isinstance(block_size, int)
        or not 1 <= block_size <= x.shape[0]
        or not mx.all(mx.isfinite(x)).item()
    ):
        raise ValueError("Expected finite nonempty observations and valid block size")


def jackknife(x, estimator=None, block_size=1):
    """Return full estimate, elementwise SE and flattened parameter covariance.

    Rows must be independent trajectories, or form equal contiguous blocks
    large relative to the dependence length. The estimator must be vmap-safe.
    Default estimator is the mean over rows, with O(n) replicate construction.
    """
    _validate(x, block_size)
    n = x.shape[0]
    groups, rem = divmod(n, block_size)
    if rem or groups < 2:
        raise ValueError("Need at least two blocks of equal size")
    if estimator is None:
        full = mx.mean(x, axis=0)
        blocks = mx.mean(x.reshape(groups, block_size, *x.shape[1:]), axis=1)
        reps = full + (full - blocks) / (groups - 1)
    else:
        full = estimator(x)
        rows = mx.arange(n - block_size)[None, :]
        skipped = rows >= (mx.arange(groups) * block_size)[:, None]
        reps = mx.vmap(estimator)(x[rows + skipped * block_size])
    delta = (reps - mx.mean(reps, axis=0)).reshape(groups, -1)
    scale = (groups - 1) / groups
    cov = (delta.T @ delta) * scale
    se = mx.sqrt(mx.sum(delta**2, axis=0) * scale).reshape(full.shape)
    return full, se, cov


def moving_block_bootstrap(
    x, block_size, draws=256, seed=0, estimator=None, *, indices=None
):
    """Resample overlapping contiguous blocks, preserving paired features.

    Optional strictly increasing integer timestamps prevent blocks spanning
    gaps. Returns one estimate per draw. Memory scales with draws times n.
    """
    _validate(x, block_size)
    if not isinstance(draws, int) or draws < 1:
        raise ValueError("draws must be a positive integer")
    n = x.shape[0]
    choices = n - block_size + 1
    if indices is not None:
        clock = indices.tolist() if isinstance(indices, mx.array) else list(indices)
        if (
            len(clock) != n
            or not all(isinstance(t, int) for t in clock)
            or any(a >= b for a, b in zip(clock, clock[1:]))
        ):
            raise ValueError("Expected increasing integer timestamps")
        valid = [
            i
            for i in range(choices)
            if clock[i + block_size - 1] - clock[i] == block_size - 1
        ]
        if not valid:
            raise ValueError("No complete blocks")
        choices = len(valid)
    starts = mx.random.randint(
        0, choices, (draws, (n + block_size - 1) // block_size), key=mx.random.key(seed)
    )
    if indices is not None:
        starts = mx.array(valid)[starts]
    rows = (starts[..., None] + mx.arange(block_size)).reshape(draws, -1)[:, :n]
    samples = x[rows]
    return (
        mx.mean(samples, axis=1) if estimator is None else mx.vmap(estimator)(samples)
    )


def conservative_se(local, jack):
    """Elementwise upper envelope of two nonnegative SE estimates."""
    return mx.maximum(local, jack)


def prediction_interval(prediction, epistemic, aleatoric, confidence=0.95):
    """Gaussian central prediction interval for independent SD components."""
    if not 0 < confidence < 1:
        raise ValueError("confidence must lie in (0,1)")
    if not mx.all(
        (mx.array(epistemic) >= 0)
        & (mx.array(aleatoric) >= 0)
        & mx.isfinite(epistemic)
        & mx.isfinite(aleatoric)
    ).item():
        raise ValueError("Expected finite nonnegative standard deviations")
    width = NormalDist().inv_cdf((1 + confidence) / 2) * mx.sqrt(
        epistemic**2 + aleatoric**2
    )
    return prediction - width, prediction + width
