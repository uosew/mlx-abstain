"""Multivariate forecasting with separate equipment anomaly alarms.

Only completed history enters alarm statistics. Recalibrate exclusively
on independently verified healthy data; never automatically learn from alarms.
"""

import mlx.core as mx
from .causal import CausalGate
from .calibration import conformal_quantile


class MultiSensorGate:
    """Frozen model [rows,D] -> [rows,S]; history [B,T,S]; target [B,S].

    Joint sensor alarm combines calibrated multivariate level, residual and
    variation features from the last recent known samples. Forecast
    abstention is a separate decision and is not a diagnosis.
    """

    def __init__(
        self,
        model,
        confidence=0.95,
        *,
        alarm_rate=0.05,
        recent=16,
        shrinkage=0.25,
        min_energy=None,
    ):
        if not (0 < confidence < 1 and 0 < alarm_rate < 1):
            raise ValueError("invalid confidence or alarm rate")
        if not isinstance(recent, int) or recent < 2 or not 0 < shrinkage <= 1:
            raise ValueError("invalid recent or shrinkage")
        self.model, self.confidence = model, confidence
        self.alarm_rate, self.recent = alarm_rate, recent
        self.shrinkage, self.min_energy = shrinkage, min_energy
        self.gates = None

    def _outputs(self, x, history):
        if (
            x.ndim != 3
            or history.ndim != 3
            or x.shape[:2] != (history.shape[0], history.shape[1] + 1)
            or not x.size
            or not history.size
            or history.shape[1] < max(32, self.recent)
            or history.shape[1] % 4
            or x.dtype != mx.float32
            or history.dtype != mx.float32
        ):
            raise ValueError("expected float32 [B,T+1,D], [B,T,S]; T multiple of four")
        if self.gates is not None and (x.shape[1:], history.shape[1:]) != self.shape:
            raise ValueError("calibration shape mismatch")
        b, t, d = x.shape
        p = self.model(x.reshape(b * t, d))
        if p.shape != (b * t, history.shape[2]) or p.dtype != mx.float32:
            raise ValueError("model must return float32 [rows,S]")
        return p.reshape(b, t, -1)

    def _features(self, p, h):
        z = h[:, -self.recent :, :]
        r = z - p[:, -self.recent - 1 : -1, :]
        delta = z[:, 1:, :] - z[:, :-1, :]
        return mx.concatenate(
            [
                z.mean(1),
                r.mean(1),
                mx.sqrt((r * r).mean(1)),
                mx.sqrt((delta * delta).mean(1)),
            ],
            axis=1,
        )

    def _score(self, f):
        z = (f - self.center) / self.scale
        return mx.sqrt(mx.maximum(mx.sum((z @ self.precision) * z, axis=1), 0.0))

    def fit(self, x, history, target, *, training_rmse):
        import numpy as np

        p = self._outputs(x, history)
        s = history.shape[-1]
        scales = mx.array(training_rmse, dtype=mx.float32)
        if (
            target.shape != (len(x), s)
            or target.dtype != mx.float32
            or scales.shape != (s,)
            or not mx.all(mx.isfinite(scales) & (scales > 0)).item()
            or not all(mx.all(mx.isfinite(a)).item() for a in (x, history, target, p))
        ):
            raise ValueError(
                "invalid calibration targets, histories or training scales"
            )
        if len(x) // 2 < 2:
            raise ValueError("insufficient calibration rows")
        gates = []
        for j in range(s):
            g = CausalGate(
                lambda rows, j=j: self.model(rows)[:, j],
                self.confidence,
                min_energy=self.min_energy,
            )
            g.fit(x, history[:, :, j], target[:, j], training_rmse=scales[j].item())
            gates.append(g)
        f = self._features(p, history)
        cut = len(f) // 2
        a = np.asarray(f[:cut], dtype=np.float64)
        center = np.median(a, axis=0)
        scale = np.maximum(
            1.4826 * np.median(np.abs(a - center), axis=0),
            np.maximum(0.1 * a.std(axis=0), 1e-6),
        )
        z = np.clip((a - center) / scale, -10, 10)
        cov = z.T @ z / max(len(z), 1)
        cov = (1 - self.shrinkage) * cov + self.shrinkage * np.eye(cov.shape[0])
        precision = np.linalg.inv(cov)
        center, scale, precision = [
            mx.array(a, dtype=mx.float32) for a in (center, scale, precision)
        ]
        z = (f[cut:] - center) / scale
        q = conformal_quantile(
            mx.sqrt(mx.maximum(mx.sum((z @ precision) * z, axis=1), 0.0)),
            1 - self.alarm_rate,
        )
        self.center, self.scale, self.precision, self.threshold = (
            center,
            scale,
            precision,
            q,
        )
        self.gates, self.shape, self.training_rmse = (
            gates,
            (x.shape[1:], history.shape[1:]),
            scales,
        )
        return self

    def recalibrate(self, x, history, target, *, verified_healthy=False):
        """Explicit trusted recalibration; caller must verify health."""
        if self.gates is None:
            raise RuntimeError("fit first")
        if verified_healthy is not True:
            raise ValueError("recalibration requires verified healthy observations")
        return self.fit(x, history, target, training_rmse=self.training_rmse)

    def batch(self, x, history):
        if self.gates is None:
            raise RuntimeError("fit first")
        p = self._outputs(x, history)
        diagnostics = [
            g._decision(x, history[:, :, j], p[:, :, j])
            for j, g in enumerate(self.gates)
        ]
        codes = mx.stack([d["code"] for d in diagnostics], axis=1)
        width = mx.stack([d["width"] for d in diagnostics], axis=1)
        energy = mx.stack([d["energy"] for d in diagnostics], axis=1)
        score = self._score(self._features(p, history))
        valid = (
            mx.all(mx.isfinite(x), axis=(1, 2))
            & mx.all(mx.isfinite(history), axis=(1, 2))
            & mx.all(mx.isfinite(p), axis=(1, 2))
            & mx.isfinite(score)
        )
        return dict(
            pred=p[:, -1, :],
            width=width,
            sensor_codes=codes,
            sensor_energy=energy,
            abstain=mx.any(codes != 0, axis=1) | ~valid,
            alarm=(score > self.threshold) & valid,
            valid=valid,
            score=score,
            threshold=self.threshold,
        )
