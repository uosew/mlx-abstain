"""Calibration across independent trajectories. Horizons may be dependent."""

import math
from dataclasses import dataclass

import mlx.core as mx


def conformal_quantile(scores, confidence=0.95, simultaneous=False):
    """Finite-sample split conformal rank across exchangeable trajectory rows.

    Use absolute errors (optionally standardized with past-only scales).
    Simultaneous calibration takes each trajectory's maximum across horizons.
    Reject unattainable levels instead of clipping the rank downward.
    """
    if not 0 < confidence < 1 or not scores.ndim or not scores.size:
        raise ValueError("Invalid confidence or score dimensions")
    if not mx.all(mx.isfinite(scores) & (scores >= 0)).item():
        raise ValueError("Scores must be finite and nonnegative")
    n = scores.shape[0]
    k = math.ceil((n + 1) * confidence)
    if k > n:
        raise ValueError("Insufficient independent calibration trajectories")
    if simultaneous:
        scores = mx.max(scores.reshape(n, -1), axis=1)
    return mx.sort(scores, axis=0)[k - 1]


@dataclass(frozen=True)
class SplitCalibration:
    """Immutable calibration. Save with json.dumps(dataclasses.asdict(fit))."""

    confidence: float
    simultaneous: bool
    factors: tuple[float, ...]

    def __post_init__(self):
        object.__setattr__(self, "factors", tuple(self.factors))
        if (
            not 0 < self.confidence < 1
            or not self.factors
            or (self.simultaneous and len(self.factors) != 1)
            or any(not math.isfinite(q) or q < 0 for q in self.factors)
        ):
            raise ValueError("Invalid calibration state")

    @classmethod
    def fit(cls, scores, confidence=0.95, simultaneous=False):
        if scores.ndim not in (1, 2):
            raise ValueError("Expected shape [N] or [N,H]")
        q = conformal_quantile(scores, confidence, simultaneous)
        return cls(confidence, simultaneous, tuple(q.reshape(-1).tolist()))

    def interval(self, prediction, scale=1.0):
        if len(self.factors) > 1 and prediction.shape[-1:] != (len(self.factors),):
            raise ValueError("Prediction horizon mismatch")
        if not mx.all(mx.isfinite(scale) & (mx.array(scale) >= 0)).item():
            raise ValueError("Invalid scale")
        q = self.factors[0] if len(self.factors) == 1 else mx.array(self.factors)
        return prediction - q * scale, prediction + q * scale


def _check(y, low, high):
    if not y.size or not y.ndim or y.shape != low.shape or y.shape != high.shape:
        raise ValueError("Expected equal, nonempty shapes")
    if not mx.all(
        mx.isfinite(y) & mx.isfinite(low) & mx.isfinite(high) & (low <= high)
    ).item():
        raise ValueError("Invalid interval or observation")


def coverage(y, low, high, simultaneous=False):
    """Fraction of entries, or whole rows, inside their closed intervals."""
    _check(y, low, high)
    hits = (low <= y) & (y <= high)
    if simultaneous:
        hits = mx.all(hits.reshape(y.shape[0], -1), axis=1)
    return mx.mean(hits.astype(mx.float32))


def interval_score(y, low, high, confidence=0.95):
    """Mean central interval score. Lower is better."""
    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence")
    _check(y, low, high)
    outside = mx.maximum(low - y, 0) + mx.maximum(y - high, 0)
    return mx.mean(high - low + (2 / (1 - confidence)) * outside)


def continuous_ece(levels, coverages):
    """Normalized trapezoid integral of absolute error over the supplied levels."""
    levels, coverages = mx.array(levels), mx.array(coverages)
    if levels.ndim != 1 or levels.size < 2 or levels.shape != coverages.shape:
        raise ValueError("Expected paired vectors of at least two levels")
    dx = levels[1:] - levels[:-1]
    if not (
        mx.all(dx > 0)
        & mx.all((levels >= 0) & (levels <= 1))
        & mx.all((coverages >= 0) & (coverages <= 1))
    ).item():
        raise ValueError("Expected increasing levels and probabilities in [0,1]")
    err = mx.abs(coverages - levels)
    return mx.sum(dx * (err[:-1] + err[1:])) / (2 * mx.sum(dx))
