"""Numerical features of completed sensor windows (no labels or future data)."""
import numpy as np


def signal_window_features(windows):
    """Return one feature row per window, accepting [batch, time] data.

    Spectral bands use relative Nyquist frequency; sample rates and sensor
    ordering must remain consistent between reference and evaluation.
    """
    x = np.asarray(windows, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] < 16 or not np.isfinite(x).all():
        raise ValueError("expected finite [batch, time>=16] windows")
    mean = x.mean(axis=1)
    z = x - mean[:, None]
    std = np.sqrt(np.mean(z**2, axis=1))
    scaled = z / np.maximum(std[:, None], 1e-12)
    p = np.abs(np.fft.rfft(z * np.hanning(x.shape[1]), axis=1))**2
    p = p[:, 1:]
    total = p.sum(axis=1)
    parts = [mean, std, np.sqrt(np.mean(x**2, axis=1)),
             np.max(np.abs(z), axis=1), np.mean(scaled**3, axis=1),
             np.mean(scaled**4, axis=1), np.sqrt(np.mean(np.diff(x, axis=1)**2, axis=1))]
    parts.extend(np.quantile(x, [0.05, 0.5, 0.95], axis=1))
    parts.extend(seg.mean(axis=1) for seg in np.array_split(x, 4, axis=1))
    parts.extend(b.sum(axis=1)/np.maximum(total, 1e-24) for b in np.array_split(p, 8, axis=1))
    return np.column_stack(parts)


def persistent_alarm(alarm, valid, *, width=5, required=3):
    """Causal N-of-M filter; invalid rows reset history and never alarm.

    Reset between independent sessions. Adds up to width-1 samples of latency.
    Invalid rows still require independent handling by the caller.
    """
    a = np.asarray(alarm, dtype=bool)
    v = np.asarray(valid, dtype=bool)
    if a.ndim != 1 or a.shape != v.shape or not 1 <= required <= width:
        raise ValueError("invalid persistence input")
    out = np.zeros(len(a), dtype=bool)
    count = 0
    start = 0
    for i, current in enumerate(a):
        if not v[i]:
            start, count = i+1, 0
            continue
        count += int(current)
        if i-width >= start:
            count -= int(a[i-width])
        out[i] = count >= required
    return out
