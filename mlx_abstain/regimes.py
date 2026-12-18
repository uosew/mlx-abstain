"""Experimental, CPU-based operating-regime alarm calibration.

Forecast abstention and equipment alarms are distinct. These classes never
learn from an unverified online stream. The optional industrial extra
provides scikit-learn. No fault detector is a safety certification.
"""

from dataclasses import dataclass
import math
import numpy as np


def _matrix(values, name):
    a = np.asarray(values, dtype=np.float64)
    if a.ndim != 2 or not a.size or not np.isfinite(a).all():
        raise ValueError(f"{name} must be a nonempty finite 2D array")
    return a


@dataclass(frozen=True)
class RegimeContext:
    """Immutable session anchor in globally scaled coordinates."""

    center: tuple
    scale: tuple


class RegimeFeatures:
    """Causal features from 64 completed samples; no future targets.

    Fit global sensor scaling on verified healthy reference data. A session
    anchor is optional only at the application level: this feature profile
    requires a verified healthy commissioning prefix. Do not recenter on
    unverified operation or an ongoing fault.
    """

    window = 64

    def __init__(self, *, expanded=True):
        self.expanded = expanded
        self.center = None

    def fit(self, reference, *, verified_healthy=False):
        if verified_healthy is not True:
            raise ValueError("healthy reference certification required")
        a = _matrix(reference, "reference")
        if len(a) < self.window:
            raise ValueError("at least 64 healthy reference samples required")
        self.center = np.median(a, axis=0)
        self.scale = np.maximum(np.std(a, axis=0), 1e-8)
        return self

    def commission(self, prefix, *, verified_healthy=False):
        if self.center is None:
            raise RuntimeError("fit reference first")
        if verified_healthy is not True:
            raise ValueError("healthy commissioning certification required")
        a = _matrix(prefix, "prefix")
        if len(a) < self.window or a.shape[1] != len(self.center):
            raise ValueError("invalid commissioning sensor shape")
        z = (a - self.center) / self.scale
        return RegimeContext(
            tuple(np.median(z, axis=0)), tuple(np.maximum(z.std(0), 0.05))
        )

    def transform(self, history, context):
        if self.center is None:
            raise RuntimeError("fit reference first")
        h = np.asarray(history, dtype=np.float64)
        if h.ndim != 3 or h.shape[1:] != (self.window, len(self.center)):
            raise ValueError("expected [batch,64,sensors]")
        m0, s0 = np.asarray(context.center), np.asarray(context.scale)
        if (
            m0.shape != self.center.shape
            or s0.shape != self.scale.shape
            or not np.isfinite(m0).all()
            or not np.isfinite(s0).all()
            or np.any(s0 <= 0)
        ):
            raise ValueError("invalid context")
        w = ((h - self.center) / self.scale).transpose(0, 2, 1)
        short = w[:, :, -16:]
        level = short.mean(2)
        std = np.log1p(short.std(2))
        rms = np.log1p(np.sqrt(np.mean(np.diff(short, axis=2) ** 2, axis=2)))
        prev = w[:, :, :-16].mean(2)
        long = w.mean(2)
        parts = [
            level,
            (level - m0) / s0,
            std,
            rms,
            (level - prev) / s0,
            (long - m0) / s0,
        ]
        if self.expanded:
            for k in (4, 32, 64):
                seg = w[:, :, -k:]
                parts.extend(
                    [
                        (seg.mean(2) - m0) / s0,
                        np.log1p(seg.std(2) / s0),
                        (seg[:, :, -1] - seg[:, :, 0]) / s0,
                    ]
                )
        return np.concatenate(parts, axis=1)


class OperatingRegimeGate:
    """Calibrate equipment alarm thresholds on independently verified normals.

    method="knn" learns only normal operating modes; method="boosted" or
    "extra_trees" additionally needs labeled faults from other experiments.
    Regimes are KMeans clusters of robust-scaled, clipped healthy features.
    The clipping affects only assignment, never the anomaly scorer. Independent
    calibration can estimate a threshold per cluster, with pooled fallback
    when there are too few healthy calibration rows. A nearest cluster is
    an assignment, not proof the regime is known or healthy.

    Call fit_reference and calibrate on separate sessions. fit_reference
    clears previous thresholds; calibrate never changes the trained scorer.
    """

    def __init__(
        self,
        *,
        method="knn",
        alarm_rate=0.03,
        n_regimes=5,
        min_regime_rows=200,
        neighbors=5,
        per_regime=True,
        regime_clip=5.0,
        seed=42,
    ):
        if method not in ("knn", "boosted", "extra_trees"):
            raise ValueError("unknown scoring method")
        if not 0 < alarm_rate < 1:
            raise ValueError("invalid alarm rate")
        if any(
            not isinstance(v, int) or v < 1
            for v in (n_regimes, min_regime_rows, neighbors)
        ):
            raise ValueError("expected positive integer configuration")
        if not math.isfinite(regime_clip) or regime_clip <= 0:
            raise ValueError("regime_clip must be finite and positive")
        self.regime_clip = float(regime_clip)
        self.method, self.alarm_rate = method, alarm_rate
        self.n_regimes, self.min_regime_rows = n_regimes, min_regime_rows
        self.neighbors, self.per_regime, self.seed = neighbors, per_regime, seed
        self.scorer = None
        self.thresholds = None

    def _transform(self, a):
        return np.clip(self.scaler.transform(a), -1e4, 1e4)

    def fit_reference(self, features, labels=None, *, verified_healthy=False):
        from sklearn.cluster import KMeans
        from sklearn.preprocessing import RobustScaler
        from sklearn.neighbors import NearestNeighbors
        from sklearn.ensemble import (
            ExtraTreesClassifier,
            HistGradientBoostingClassifier,
        )

        a = _matrix(features, "features")
        if labels is None:
            if verified_healthy is not True:
                raise ValueError("unlabeled reference must be verified healthy")
            y = np.zeros(len(a), dtype=int)
        else:
            y = np.asarray(labels)
            if y.shape != (len(a),) or not np.isin(y, [0, 1]).all():
                raise ValueError("expected binary labels 0=healthy, 1=anomaly")
        normal = a[y == 0]
        if len(normal) < max(self.n_regimes, self.neighbors):
            raise ValueError("too few healthy reference samples")
        if self.method != "knn" and not (y == 1).any():
            raise ValueError("supervised scorer requires labeled faults")
        scaler = RobustScaler(quantile_range=(10, 90)).fit(normal)
        z = np.clip(scaler.transform(normal), -1e4, 1e4)
        cluster = KMeans(
            n_clusters=self.n_regimes, n_init=10, random_state=self.seed
        ).fit(np.clip(z, -self.regime_clip, self.regime_clip))
        if self.method == "knn":
            scorer = NearestNeighbors(n_neighbors=self.neighbors).fit(z)
        else:
            x = np.clip(scaler.transform(a), -1e4, 1e4)
            if self.method == "boosted":
                scorer = HistGradientBoostingClassifier(
                    max_iter=150,
                    max_leaf_nodes=15,
                    min_samples_leaf=15,
                    learning_rate=0.08,
                    random_state=self.seed,
                    class_weight="balanced",
                ).fit(x, y)
            else:
                scorer = ExtraTreesClassifier(
                    n_estimators=130,
                    min_samples_leaf=5,
                    n_jobs=2,
                    random_state=self.seed,
                    class_weight="balanced",
                ).fit(x, y)
        self.scaler, self.cluster, self.scorer = scaler, cluster, scorer
        self.n_features = a.shape[1]
        self.thresholds = None
        return self

    def _scores(self, a):
        z = self._transform(a)
        r = self.cluster.predict(np.clip(z, -self.regime_clip, self.regime_clip))
        if self.method == "knn":
            s = self.scorer.kneighbors(z)[0][:, -1]
        else:
            s = self.scorer.predict_proba(z)[:, 1]
        return s, r

    @staticmethod
    def _quantile(a, rate):
        # Finite-sample upper rank. Correlated time windows do not give
        # exact conformal guarantees.
        k = math.ceil((len(a) + 1) * (1 - rate))
        if k > len(a):
            raise ValueError("insufficient healthy calibration rows at selected rate")
        return float(np.sort(a)[k - 1])

    def calibrate(self, healthy_features, *, verified_healthy=False, groups=None,
                  allow_small_sample=False, margin=0.0):
        """Set thresholds using verified healthy calibration only.

        groups optionally imposes the worst session-specific upper quantile
        as a floor. Small groups raise unless allow_small_sample is explicit;
        that fallback uses their maximum and flags unresolved rank. margin
        adds a nonnegative multiple of the upper-tail spread. None of these
        heuristics guarantees future false-alarm rates under distribution shift.
        """
        if self.scorer is None:
            raise RuntimeError("fit reference first")
        if not math.isfinite(margin) or margin < 0:
            raise ValueError("margin must be finite and nonnegative")
        if verified_healthy is not True:
            raise ValueError("healthy calibration certification required")
        a = _matrix(healthy_features, "calibration")
        if a.shape[1] != self.n_features:
            raise ValueError("feature shape mismatch")
        s, r = self._scores(a)
        # Small calibration sets cannot resolve the requested upper rank.
        # Explicit opt-in provides an empirical maximum, NOT a valid bound.
        def threshold(scores):
            try:
                return self._quantile(scores, self.alarm_rate)
            except ValueError:
                if not allow_small_sample:
                    raise
                return float(np.max(scores))

        pooled = threshold(s)
        group_thresholds = {}
        if groups is not None:
            g = np.asarray(groups)
            if g.shape != (len(a),):
                raise ValueError("expected one calibration group per row")
            for group in np.unique(g):
                values = s[g == group]
                group_thresholds[str(group)] = threshold(values)
            pooled = max(pooled, max(group_thresholds.values()))
        counts = np.bincount(r, minlength=self.n_regimes)
        thresholds = np.full(self.n_regimes, pooled)
        local = np.zeros(self.n_regimes, dtype=bool)
        for k in range(self.n_regimes):
            if self.per_regime and counts[k] >= max(
                self.min_regime_rows, math.ceil(1 / self.alarm_rate)
            ):
                thresholds[k] = self._quantile(s[r == k], self.alarm_rate)
                if groups is not None:
                    thresholds[k] = max(thresholds[k], pooled)
                local[k] = True
        # Optional additive guard band in units of the upper-tail spread.
        # It is a conservative heuristic, not a distribution-shift guarantee.
        thresholds += margin * np.maximum(thresholds - np.median(s), 0.0)
        self.thresholds, self.regime_counts, self.local_calibration = (
            thresholds,
            counts,
            local,
        )
        self.group_thresholds = group_thresholds
        self.calibration_rank_resolved = len(a) >= math.ceil(1 / self.alarm_rate) - 1
        if groups is not None:
            self.calibration_rank_resolved &= all(
                np.sum(g == group) >= math.ceil(1 / self.alarm_rate) - 1
                for group in np.unique(g)
            )
        self.pooled_threshold = pooled
        return self

    def batch(self, features):
        if self.thresholds is None:
            raise RuntimeError("calibrate first")
        a = np.asarray(features, dtype=np.float64)
        if a.ndim != 2 or a.shape[1] != self.n_features:
            raise ValueError("feature shape mismatch")
        valid = np.isfinite(a).all(axis=1)
        score = np.full(len(a), np.nan)
        threshold = np.full(len(a), np.nan)
        regime = np.full(len(a), -1, dtype=int)
        local = np.zeros(len(a), dtype=bool)
        alarm = np.zeros(len(a), dtype=bool)
        if valid.any():
            s, r = self._scores(a[valid])
            score[valid] = s
            regime[valid] = r
            threshold[valid] = self.thresholds[r]
            local[valid] = self.local_calibration[r]
            alarm[valid] = s > threshold[valid]
        return dict(
            score=score,
            alarm=alarm,
            valid=valid,
            regime=regime,
            threshold=threshold,
            local_calibration=local,
        )
