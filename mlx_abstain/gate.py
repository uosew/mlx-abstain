"""Split calibration on independent trajectories. Input axes are (batch,time)."""

import json
from pathlib import Path

import mlx.core as mx

from .calibration import conformal_quantile
from .residuals import (
    diagnostics,
    anomaly_scores,
    weak_scores,
    innovation_scores,
    window_scores,
)
from .types import Decision


def rms(x):
    return mx.sqrt(mx.mean(mx.square(x), axis=-1))


def features(model, x, mode="balanced", method=None):
    if x.ndim != 2 or x.shape[1] < 8:
        raise ValueError("expected [batch,time>=8]")
    f = model.forecast(x)
    b = f.blocks
    k = b.shape[1]
    if k < 2:
        raise ValueError("at least two block estimates required")
    r = x - f.fitted
    sigma = mx.maximum(rms(r), 1e-10)
    signal = rms(f.fitted)
    denom = mx.maximum(signal, 1e-10)
    local = sigma[:, None] * f.leverage
    spread = mx.sqrt(mx.mean((b - f.prediction[:, None, :]) ** 2, axis=1))
    jack = spread / (k - 1) ** 0.5
    drift = rms(b[:, -1] - b[:, :-1].mean(axis=1)) / denom
    if mode == "fast" and method != "hac":
        z = r - r.mean(axis=1, keepdims=True)
        ss = mx.sum(z * z, axis=1)
        rho = mx.sum(z[:, 1:] * z[:, :-1], axis=1) / mx.maximum(ss, 1e-20)
        factor = mx.maximum(1, (1 + rho) / mx.maximum(1 - rho, 0.01))
        d = dict(
            rho=rho,
            ess=mx.where(ss > 0, x.shape[1] / factor, 0.0),
            hac=factor,
            ar1=factor,
            drift=mx.abs(r[:, -x.shape[1] // 4 :].mean(axis=1)) / sigma,
        )
    else:
        d = diagnostics(r)
    ar = local * mx.sqrt(mx.maximum(d["ar1"], 1))[:, None]
    hac = local * mx.sqrt(mx.maximum(d["hac"], 1))[:, None]
    se = mx.maximum(ar if mode == "fast" else hac, jack)
    if mode == "robust" or method == "bootstrap":
        idx = mx.random.randint(0, k, (128, k), key=mx.random.key(42))
        boot = mx.std(b[:, idx, :].mean(axis=2), axis=1) * (k / (k - 1)) ** 0.5
        se = boot if method == "bootstrap" else mx.maximum(se, boot)
    se = dict(ar=ar, hac=hac, jack=jack, iid=local).get(method, se)
    support = (
        mx.ones_like(signal)
        if f.support is None
        else mx.mean(
            mx.all(f.support == f.support[:, :1], axis=-1).astype(mx.float32), axis=1
        )
    )
    return dict(
        pred=f.prediction,
        scale=mx.maximum(se, 1e-10),
        local=local,
        sigma=sigma,
        signal=signal,
        energy=(signal / sigma) ** 2,
        stability=rms(spread) / denom,
        change=mx.maximum(drift, d["drift"] * sigma / denom),
        support=support,
        **d,
        **anomaly_scores(r),
        residual=r,
    )


REASONS = (
    "ACCEPT",
    "missing_data",
    "null_energy",
    "regime_shift",
    "UNSTABLE_PREDICTION",
    "UNSTABLE_STRUCTURE",
    "INSUFFICIENT_DATA",
    "HIGH_UNCERTAINTY",
    "OUT_OF_DISTRIBUTION",
    "CORRELATED_RESIDUALS",
    "impulsive_outliers",
    "heteroscedasticity",
    "NUMERICAL_FAILURE",
)


def policy(
    d,
    width,
    energy=1.0,
    stability=0.22,
    change=0.25,
    uncertainty=0.15,
    ess=8.0,
    support=0.75,
    impulse=8.0,
    variance=12.0,
    sensitive=False,
    innovations=False,
    only=None,
):
    rel = mx.max(width, axis=1) / mx.maximum(d["signal"], 1e-10)
    # Explicit priority, independent of the public integer code.
    rho = mx.abs(d["rho"])
    weak = (d["energy"] < energy) | (d["signal"] < 1e-8)
    invalid = ~mx.isfinite(
        rel
        + d["energy"]
        + rho
        + d["stability"]
        + d["change"]
        + d["ess"]
        + d["variance_ratio"]
        + d["mad_peak"]
    ) | ~mx.all(mx.isfinite(d["pred"]), axis=1)
    shift = (~weak) & (~invalid) & (~d["missing"]) & (d["change"] > change)
    spike = (d["mad_peak"] > impulse) & (d["centered_peak"] > 8.0)
    hetero = d["variance_ratio"] > variance * (1 + 4 * mx.maximum(rho - 0.5, 0))
    if sensitive:
        spike, hetero, step = weak_scores(
            d["residual"], d["rho"], impulse, variance, 3.27 if innovations else 3.75
        )
        if innovations:
            peak = innovation_scores(d["residual"], d["rho"])
            spike = ((peak > 4.10) & (~hetero)) | (d["centered_peak"] > 8)
        shift = shift | ((~weak) & (~invalid) & (~d["missing"]) & step)
    tests = [
        (1, d["missing"]),
        (12, invalid),
        (2, weak),
        (10, spike),
        (3, shift & (rho > 0.65)),
        (11, hetero),
        (3, shift & (d["change"] <= 1.5)),
        (4, d["stability"] > stability),
        (5, d["support"] < support),
        (6, (d["ess"] < ess) & (rho <= 0.7)),
        (7, rel > uncertainty),
        (8, shift & (d["change"] > 1.5)),
        (9, (d["ess"] < ess) & (rho > 0.7)),
    ]
    code = mx.zeros_like(rel, dtype=mx.int32)
    for i, flag in reversed(tests):
        if only is None or i in (1, 12) or i in only:
            code = mx.where(flag, i, code)
    return code, rel


class AbstentionGate:
    def __init__(self, confidence=0.95, mode="balanced", method=None, **thresholds):
        if mode not in ("fast", "balanced", "robust") or not 0 < confidence < 1:
            raise ValueError("invalid mode or confidence")
        if method not in (None, "ar", "hac", "jack", "iid", "bootstrap"):
            raise ValueError("unknown scale")
        if thresholds.get("innovations"):
            thresholds["sensitive"] = True
        if thresholds.get("sensitive"):
            thresholds.setdefault("impulse", 4.25)
            thresholds.setdefault("variance", 3.25)
        self.confidence, self.mode, self.method, self.thresholds = (
            confidence,
            mode,
            method,
            thresholds,
        )
        self.factors = None

    def fit(self, model, x, y):
        d = features(model, x, self.mode, self.method)
        if y.shape != d["pred"].shape:
            raise ValueError("target shape mismatch")
        scores = mx.abs(y - d["pred"]) / d["scale"]
        if not mx.all(mx.isfinite(scores)).item():
            raise ValueError("invalid calibration")
        self.factors = (
            conformal_quantile(scores, self.confidence),
            conformal_quantile(scores, self.confidence, simultaneous=True),
        )
        mx.eval(*self.factors)
        self.length = x.shape[1]
        self.period = getattr(model, "period", None)
        return self

    def batch(self, model, x):
        if self.factors is None:
            raise RuntimeError("fit the gate first")
        if x.ndim != 2 or x.shape[1] != self.length:
            raise ValueError("calibration window mismatch")
        d = features(model, x, self.mode, self.method)
        if (
            d["pred"].shape[1:] != self.factors[0].shape
            or getattr(model, "period", None) != self.period
        ):
            raise ValueError("model mismatch")
        w = d["scale"] * self.factors[0]
        code, rel = policy(d, w, **self.thresholds)
        return dict(
            **d,
            drift_detected=code == 3,
            width=w,
            joint=d["scale"] * self.factors[1],
            code=code,
            rel=rel,
        )

    def compiled(self, model):
        """Freeze a pure inference graph. Rebuild after refitting or changing model parameters."""

        @mx.compile
        def forward(x):
            d = self.batch(model, x)
            return d["pred"], d["width"], d["joint"], d["code"]

        return forward

    def predict(self, model, x):
        if self.factors is None:
            raise RuntimeError("fit the gate first")
        if x.ndim == 2 and x.shape[0] == 1:
            x = x[0]
        if x.ndim != 1:
            raise ValueError("use batch for multiple windows")
        if x.size != self.length:
            if x.size > self.length:
                raise ValueError("window longer than calibration")
            empty = mx.array([])
            return Decision(
                "ABSTAIN",
                empty,
                empty,
                empty,
                0.0,
                float("inf"),
                0.0,
                0.0,
                0.0,
                "INSUFFICIENT_DATA",
                (),
            )
        d = self.batch(model, x[None, :])
        p, w = d["pred"][0], d["width"][0]
        lo, hi = p - w, p + w
        keys = [
            "rho",
            "rel",
            "stability",
            "energy",
            "ess",
            "change",
            "support",
            "mad_peak",
            "variance_ratio",
        ]
        stats = mx.stack([d[key][0] for key in keys])
        mx.eval(lo, hi, stats, d["code"])
        code = d["code"].item()
        values = stats.tolist()
        return Decision(
            "ABSTAIN" if code else "ACCEPT",
            p,
            lo,
            hi,
            *values[:5],
            REASONS[code],
            tuple(zip(keys, values)),
        )

    def save(self, path):
        if self.factors is None:
            raise RuntimeError("fit first")
        Path(path).write_text(
            json.dumps(
                dict(
                    confidence=self.confidence,
                    mode=self.mode,
                    method=self.method,
                    thresholds=self.thresholds,
                    period=self.period,
                    length=self.length,
                    factors=[v.tolist() for v in self.factors],
                ),
                allow_nan=False,
            )
        )

    @classmethod
    def load(cls, path):
        obj = json.loads(Path(path).read_text())
        gate = cls(obj["confidence"], obj["mode"], obj["method"], **obj["thresholds"])
        gate.factors = tuple(mx.array(v) for v in obj["factors"])
        gate.length = obj["length"]
        gate.period = obj["period"]
        a, b = gate.factors
        if (
            gate.length < 8
            or a.ndim != 1
            or not a.size
            or b.ndim != 0
            or not mx.all((a >= 0) & mx.isfinite(a) & (b >= 0) & mx.isfinite(b)).item()
        ):
            raise ValueError("invalid calibration")
        return gate
