"""Prefix-only time series diagnostics. Time runs along the final axis."""

import math

import mlx.core as mx


def _normalize(r):
    if r.ndim not in (1, 2) or r.size == 0:
        raise ValueError("expected nonempty [time] or [batch, time]")
    r = r.astype(mx.float32)
    finite = mx.all(mx.isfinite(r), axis=-1)
    r = mx.where(finite[..., None], r, 0.0)
    scale = mx.max(mx.abs(r), axis=-1, keepdims=True)
    r = r / mx.where(scale > 0, scale, 1.0)
    z = r - mx.mean(r, axis=-1, keepdims=True)
    ss = mx.sum(z * z, axis=-1)
    return z, ss, finite & (ss > 1e-12)


def _acf(z, ss, k):
    n = z.shape[-1]
    if not 1 <= k < n:
        raise ValueError("require 1 <= lags < series length")
    # Keep memory bounded for large windows and bandwidths.
    if n * k > 32768:
        size = 1 << (2 * n - 1).bit_length()
        f = mx.fft.rfft(z, n=size)
        raw = mx.fft.irfft(f * mx.conjugate(f), n=size)[..., 1 : k + 1]
    else:
        idx = mx.arange(n)[None, :] - mx.arange(1, k + 1)[:, None]
        delayed = mx.take(z, mx.maximum(idx, 0), axis=-1)
        raw = mx.sum(mx.where(idx >= 0, delayed * z[..., None, :], 0.0), axis=-1)
    return raw / mx.maximum(ss[..., None], 1e-12)


def acf(r, lags=1):
    """Biased sample autocorrelation at lags 1..lags. Invalid rows yield zero."""
    z, ss, valid = _normalize(r)
    return mx.where(valid[..., None], _acf(z, ss, lags), 0.0)


def _stat(a, n):
    k = a.shape[-1]
    return (n * (n + 2.0)) * mx.sum(a * a / (n - mx.arange(1, k + 1)), axis=-1)


def _chi2sf(q, df):
    # Upper incomplete gamma recurrence starting at shape 1 or 1/2.
    x = q / 2
    if x <= 0:
        return 1.0
    base = 0.5 if df % 2 else 1.0
    tail = math.erfc(math.sqrt(x)) if df % 2 else math.exp(-x)
    for i in range((df - 1) // 2):
        a = base + i
        tail += math.exp(a * math.log(x) - x - math.lgamma(a + 1))
    return min(1.0, tail)


def ljung_box(r, lags=10, dof=0):
    """Return Q, asymptotic p-value (host sync). dof counts fitted ARMA terms.

    Constant or nonfinite rows give NaN p-values. Short records can have
    inaccurate asymptotic p-values. Use diagnostics for GPU-only Q.
    """
    if not isinstance(dof, int) or not 0 <= dof < lags:
        raise ValueError("require integer 0 <= dof < lags")
    z, ss, valid = _normalize(r)
    q = _stat(_acf(z, ss, lags), z.shape[-1])
    p = mx.array([_chi2sf(x, lags - dof) for x in q.reshape(-1).tolist()])
    return q, mx.where(valid, p.reshape(q.shape), float("nan"))


def diagnostics(r, lags=None):
    """Compute one scalar per row and diagnostic on an observed prefix.

    hac is Bartlett long-run variance divided by lag-zero variance. ar1
    approximates the corresponding stationary AR(1) ratio. Both describe
    *sample means*, not arbitrary forecast errors. ess is capped at n.
    drift compares the last quarter mean to the preceding mean in units
    of global SD. hetero is the larger segment variance over the smaller.
    outliers is the fraction beyond 4.5 robust SDs from the median.

    Discard rows with valid=False (nonfinite or nearly constant).
    """
    z, ss, valid = _normalize(r)
    n = z.shape[-1]
    if n < 4:
        raise ValueError("diagnostics requires at least four observations")
    k = min(n - 1, max(1, round(n ** (1 / 3)))) if lags is None else lags
    a = mx.where(valid[..., None], _acf(z, ss, k), 0.0)
    rho = a[..., 0]
    safe = mx.clip(rho, -0.99999, 0.99999)
    ar1 = (1 + safe) / (1 - safe)
    weights = 1.0 - mx.arange(1, k + 1) / (k + 1.0)
    hac = mx.maximum(1e-6, 1.0 + 2.0 * mx.sum(a * weights, axis=-1))
    split = n - n // 4
    left, right = z[..., :split], z[..., split:]
    sd = mx.sqrt(mx.maximum(ss / n, 1e-12))
    drift = mx.abs(mx.mean(left, axis=-1) - mx.mean(right, axis=-1)) / sd
    v, w = mx.var(left, axis=-1), mx.var(right, axis=-1)
    eps = 1e-6 * sd * sd
    hetero = (mx.maximum(v, w) + eps) / (mx.minimum(v, w) + eps)
    dev = mx.abs(z - mx.median(z, axis=-1, keepdims=True))
    cutoff = mx.maximum(4.5 * 1.4826 * mx.median(dev, axis=-1), 1e-6 * sd)
    outliers = mx.mean((dev > cutoff[..., None]).astype(mx.float32), axis=-1)
    return dict(
        valid=valid,
        rho=rho,
        ar1=ar1,
        hac=hac,
        q=_stat(a, n),
        ess=mx.where(valid, n / mx.maximum(hac, 1.0), 0.0),
        drift=drift,
        hetero=hetero,
        outliers=outliers,
    )


def anomaly_scores(r):
    """Rowwise median peak, centered peak and four equal-block variance ratio.

    Drop at most three oldest values for the variance calculation only.
    A centered peak guard distinguishes sparse impulses from broad scale shifts.
    """
    n = r.shape[-1]
    if n < 4:
        raise ValueError("need four residual samples")
    missing = ~mx.all(mx.isfinite(r), axis=-1)
    z = mx.where(missing[..., None], 0.0, r)
    dev = mx.abs(z - mx.median(z, axis=-1, keepdims=True))
    mad = mx.median(dev, axis=-1)
    centered = z - z.mean(axis=-1, keepdims=True)
    var = mx.mean(centered**2, axis=-1)
    peak = mx.max(mx.abs(centered), axis=-1) / mx.sqrt(mx.maximum(var, 1e-20))
    blocks = z[..., n % 4 :].reshape(*z.shape[:-1], 4, n // 4)
    v = mx.mean((blocks - blocks.mean(axis=-1, keepdims=True)) ** 2, axis=-1)
    floor = mx.maximum(var * 1e-6, 1e-20)
    ratio = (mx.max(v, axis=-1) + floor) / (mx.min(v, axis=-1) + floor)
    return dict(
        missing=missing,
        mad_peak=mx.max(dev, axis=-1) / mx.maximum(1.4826 * mad, 1e-10),
        centered_peak=peak,
        variance_ratio=ratio,
    )


def window_scores(r, rho):
    """Studentized extremes and last-quarter level changes. Time is the final axis."""
    n = r.shape[-1]
    if n < 32 or n % 4:
        raise ValueError(
            "weak detection needs four equal blocks of at least eight samples"
        )
    z = r - mx.mean(r, axis=-1, keepdims=True)
    s = mx.maximum(mx.mean(z * z, axis=-1), 1e-20)
    b = z.reshape(*z.shape[:-1], 4, n // 4)
    means = b.mean(axis=-1)
    v = mx.mean((b - means[..., None]) ** 2, axis=-1)
    eps = mx.maximum(s * 1e-6, 1e-20)
    ratio = (v.max(axis=-1) + eps) / (v.min(axis=-1) + eps)
    peak = mx.max(mx.abs(z), axis=-1) / mx.sqrt(s)
    within = mx.maximum(v.mean(axis=-1), 1e-20)
    # Subtract block means before estimating the lag-one inflation for a step.
    local = mx.clip(1 - (1 - rho) * s / within, -0.99, 0.99)
    ar = mx.maximum(1.0, (1 + local) / (1 - local))
    level = mx.abs(means[..., -1]) * mx.sqrt(n / (3 * within * ar))
    # Within-quarter differences remove persistent offsets.
    diff = mx.mean((b[..., 1:] - b[..., :-1]) ** 2, axis=-1)
    jump = (diff[..., -1] + eps) / (diff[..., :3].mean(axis=-1) + eps)
    adjusted = ratio / (1 + 4 * mx.maximum(mx.abs(rho) - 0.35, 0))
    return peak, mx.maximum(adjusted, jump * 1.25), level


def weak_scores(r, rho, peak_limit=4.25, variance_limit=3.25, shift_limit=3.75):
    peak, ratio, level = window_scores(r, rho)
    limit = variance_limit ** ((256 / r.shape[-1]) ** 0.5)
    impulse = (peak > peak_limit) & ((ratio <= limit) | (peak > 8.0))
    return impulse, ratio > limit, level > shift_limit


def innovation_scores(r, rho):
    """Conditional AR(1) residuals on a completed history and a block-centered level test."""
    n = r.shape[-1]
    z = r - r.mean(axis=-1, keepdims=True)
    b = z.reshape(*z.shape[:-1], 4, n // 4)
    within = mx.maximum(mx.var(b, axis=-1).mean(axis=-1), 1e-20)
    s = mx.maximum(mx.mean(z * z, axis=-1), 1e-20)
    a = mx.clip(1 - (1 - rho) * s / within, -0.95, 0.95)
    weight = (a / (1 + a * a))[..., None]
    innovation = z[..., 1:-1] - weight * (z[..., :-2] + z[..., 2:])
    rms = mx.sqrt(mx.maximum(mx.mean(innovation**2, axis=-1), 1e-20))
    peak = mx.max(mx.abs(innovation), axis=-1) / rms
    edge = mx.maximum(
        mx.abs(z[..., 0] - a * z[..., 1]), mx.abs(z[..., -1] - a * z[..., -2])
    )
    peak = mx.maximum(peak, edge / (rms * mx.sqrt(1 + a * a)))
    return peak
