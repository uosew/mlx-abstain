"""Direct forecasts at consecutive horizons, with origin-level abstention."""

import mlx.core as mx
from .causal import CausalGate, _SOURCE
from .calibration import conformal_quantile
from .types import Decision
from .gate import REASONS


class MultiStepGate:
    """model([rows,D]) -> [rows,H]. History contains T realized one-step outcomes.

    Only the first horizon of historical predictions participates in diagnostics.
    No unobserved multi-step outcomes enter the prediction window.
    """

    def __init__(self, model, confidence=0.95, *, min_energy=1.0):
        if not 0 < confidence < 1:
            raise ValueError("invalid level")
        self.min_energy = min_energy
        self.model = model
        self.confidence = confidence
        self.base = None

    def _outputs(self, x, history, h):
        if x.ndim != 3 or not x.size or history.shape != (x.shape[0], x.shape[1] - 1):
            raise ValueError("expected [B,T+1,D] and [B,T]")
        if x.dtype != mx.float32 or history.dtype != mx.float32:
            raise TypeError("expected float32")
        b, t, d = x.shape
        y = self.model(x.reshape(b * t, d))
        if y.shape != (b * t, h) or y.dtype != mx.float32:
            raise ValueError("expected float32 [rows,H]")
        return y.reshape(b, t, h)

    def fit(self, x, history, target, *, training_rmse):
        if target.ndim != 2 or len(target) != len(x) or target.shape[1] < 2:
            raise ValueError("expected [B,H], H>=2")
        h = target.shape[1]
        scales = mx.array(training_rmse, dtype=mx.float32)
        if (
            scales.shape != (h,)
            or not mx.all(mx.isfinite(scales) & (scales > 0)).item()
        ):
            raise ValueError("one positive training RMSE per horizon required")
        p = self._outputs(x, history, h)
        base = CausalGate(
            lambda rows: self.model(rows)[:, 0],
            self.confidence,
            min_energy=self.min_energy,
        )
        base.fit(x, history, target[:, 0], training_rmse=scales[0].item())
        scale = base._stats(p[:, :, 0], history)[3][:, None]
        scores = mx.abs(target - p[:, -1, :]) / scale
        q = conformal_quantile(scores, self.confidence)
        relative = scales / scales[0]
        joint = (
            conformal_quantile(scores / relative, self.confidence, simultaneous=True)
            * relative
        )
        joint = mx.maximum(joint, q)
        mx.eval(q, joint)
        self.base, self.h, self.q, self.joint = base, h, q, joint
        return self

    def _check(self, x):
        if self.base is None:
            raise RuntimeError("fit first")
        if x.shape[1:] != self.base.shape:
            raise ValueError("window mismatch")

    def batch(self, x, history):
        self._check(x)
        p = self._outputs(x, history, self.h)
        d = self.base._decision(x, history, p[:, :, 0])
        scale = d["scale"][:, None]
        d.update(
            pred=p[:, -1],
            width=scale * self.q,
            joint=scale * self.joint,
            code=mx.where(mx.all(mx.isfinite(p[:, -1]), axis=1), d["code"], 1),
        )
        return d

    def predict(self, x, history, *, simultaneous=True):
        d = self.batch(x[None], history[None])
        i = d["code"].item()
        w = d["joint" if simultaneous else "width"][0]
        p = d["pred"][0]
        return Decision(
            "ABSTAIN" if i else "ACCEPT",
            p,
            p - w,
            p + w,
            d["rho"].item(),
            w.max().item(),
            float("nan"),
            d["energy"].item(),
            d["ess"].item(),
            REASONS[i],
            (),
        )

    def metal(self):
        """Returns (prediction, marginal half-width, joint half-width, reason code)."""
        if self.base is None:
            raise RuntimeError("fit first")
        base, h = self.base, self.h
        t, d = base.shape
        cfg = mx.concatenate(
            [
                mx.array(
                    [
                        base.pool,
                        0.0,
                        *base.limits,
                        base.reversal_limit,
                        base.pair_limit,
                        base.min_energy,
                    ]
                ),
                self.q,
                self.joint,
            ]
        )
        mx.eval(cfg)
        kernel = mx.fast.metal_kernel(
            name="multi_abstain",
            input_names=["p", "y", "inputs", "config"],
            output_names=["prediction", "width", "code"],
            source=_SOURCE,
        )

        def forward(x, history):
            if self.base is not base:
                raise RuntimeError("rebuild Metal callable after refit")
            self._check(x)
            p = self._outputs(x, history, h)
            b = len(x)
            pred, w, c = kernel(
                inputs=[p, history, x, cfg],
                template=[("N", t - 1), ("D", d), ("H", h)],
                grid=(b, 1, 1),
                threadgroup=(min(32, b), 1, 1),
                output_shapes=[(b, h), (b, 2, h), (b,)],
                output_dtypes=[mx.float32, mx.float32, mx.int32],
            )
            return pred, w[:, 0], w[:, 1], c

        return forward
