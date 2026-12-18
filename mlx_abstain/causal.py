"""One-step forecasts from frozen, row-independent MLX callables."""

import mlx.core as mx
from .calibration import conformal_quantile
from .residuals import window_scores
from .gate import REASONS
from .types import Decision


def reversal(r):
    """Amplitude shared by two adjacent errors in opposite directions."""
    a, b = r[:, :-1], r[:, 1:]
    return mx.max(mx.where(a * b < 0, mx.minimum(mx.abs(a), mx.abs(b)), 0.0), axis=1)


def paired_contrast(r, pool):
    """Opposite-sign residual jumps, standardized with a short variance prior."""
    a, b = r[:, :-1], r[:, 1:]
    jump = mx.max(mx.where(a * b < 0, mx.abs(a - b), 0.0), axis=1)
    local = (mx.sum(r * r, axis=1) + 4 * pool) / (r.shape[1] + 4)
    return jump / mx.sqrt(2 * local)


class CausalGate:
    """Input features [B,T+1,D], observed outcomes [B,T]. The last target is withheld.

    A row contains only inputs available before its target. The callable takes
    [rows,D] and returns one value per row. Encode lags in D. Freeze weights
    before calibration. Refit after changing weights or preprocessing.
    """

    def __init__(self, model, confidence=0.95, *, contrast=True, min_energy=1.0):
        import math

        if min_energy is not None and (not math.isfinite(min_energy) or min_energy < 0):
            raise ValueError("min_energy must be nonnegative or None")
        self.min_energy = 0.0 if min_energy is None else float(min_energy)
        self.contrast = contrast
        if not 0 < confidence < 1:
            raise ValueError("invalid level")
        self.model = model
        self.confidence = confidence
        self.q = None

    def _outputs(self, x, y):
        if (
            x.ndim != 3
            or y.shape != x.shape[:1] + (x.shape[1] - 1,)
            or not x.size
            or y.shape[1] < 32
            or y.shape[1] % 4
        ):
            raise ValueError("expected [B,T+1,D] and [B,T], T >=32 multiple of four")
        if x.dtype != mx.float32 or y.dtype != mx.float32:
            raise TypeError("expected float32")
        if self.q is not None and x.shape[1:] != self.shape:
            raise ValueError("calibration shape mismatch")
        b, t, d = x.shape
        pred = self.model(x.reshape(b * t, d))
        if pred.shape not in ((b * t,), (b * t, 1)) or pred.dtype != mx.float32:
            raise ValueError("one float32 prediction per row required")
        return pred.reshape(b, t)

    def _stats(self, p, y):
        r = y - p[:, :-1]
        z = r - r.mean(axis=1, keepdims=True)
        rho = (z[:, 1:] * z[:, :-1]).sum(axis=1) / mx.maximum(
            (z * z).sum(axis=1), 1e-20
        )
        ess = r.shape[1] / mx.maximum(1.0, (1 + rho) / mx.maximum(1 - rho, 0.01))
        mse = (r * r).mean(axis=1)
        scale = mx.sqrt((ess * mse + 32 * self.pool) / (ess + 32))
        energy = (p[:, :-1] ** 2).mean(axis=1) / mx.maximum(mse, 1e-20)
        return r, rho, ess, scale, energy

    def fit(self, x, history, target, *, training_rmse):
        import math

        if (
            not math.isfinite(training_rmse)
            or training_rmse <= 0
            or target.shape != (len(x),)
        ):
            raise ValueError(
                "positive training RMSE and one calibration outcome per row required"
            )
        if not mx.all(mx.isfinite(x)).item():
            raise ValueError("nonfinite calibration inputs")
        candidate = CausalGate(self.model, self.confidence)
        candidate.pool = float(training_rmse) ** 2
        p = candidate._outputs(x, history)
        r, rho, _, scale, _ = candidate._stats(p, history)
        scores = window_scores(r, rho)
        # Raise, never lower, the analytic floors for misspecified models.
        floors = (4.25, 3.25 ** ((256 / history.shape[1]) ** 0.5), 3.75)
        rank = math.ceil(0.995 * len(x)) - 1
        limits = tuple(
            max(floor, mx.sort(score)[rank].item())
            for score, floor in zip(scores, floors)
        )
        q = conformal_quantile(mx.abs(target - p[:, -1]) / scale, self.confidence)
        mx.eval(q)
        self.reversal_limit = max(
            3.0 * training_rmse, mx.sort(reversal(r))[rank].item()
        )
        self.pair_limit = (
            max(3.75, mx.sort(paired_contrast(r, candidate.pool))[rank].item())
            if self.contrast
            else float("inf")
        )
        self.limits = limits
        self.pool, self.shape, self.q = candidate.pool, x.shape[1:], q
        self._generation = getattr(self, "_generation", 0) + 1
        return self

    def batch(self, x, history):
        if self.q is None:
            raise RuntimeError("fit first")
        p = self._outputs(x, history)
        return self._decision(x, history, p)

    def _decision(self, x, history, p):
        r, rho, ess, scale, energy = self._stats(p, history)
        peak, ratio, level = window_scores(r, rho)
        hetero = ratio > self.limits[1]
        impulse = (peak > self.limits[0]) & ((~hetero) | (peak > 8))
        impulse = impulse | (reversal(r) > self.reversal_limit)
        impulse = impulse | (paired_contrast(r, self.pool) > self.pair_limit)
        step = level > self.limits[2]
        code = mx.where(step, 3, 0)
        code = mx.where(hetero, 11, code)
        code = mx.where(impulse, 10, code)
        code = mx.where(energy < self.min_energy, 2, code)
        code = mx.where(~mx.isfinite(scale + energy + rho), 12, code)
        code = mx.where(
            ~mx.all(mx.isfinite(p), axis=1)
            | ~mx.all(mx.isfinite(history), axis=1)
            | ~mx.all(mx.isfinite(x), axis=(1, 2)),
            1,
            code,
        )
        return dict(
            pred=p[:, -1],
            width=scale * self.q,
            scale=scale,
            code=code,
            rho=rho,
            energy=energy,
            ess=ess,
        )

    def predict(self, x, history):
        d = self.batch(x[None, ...], history[None, ...])
        p, w = d["pred"], d["width"]
        i = d["code"].item()
        return Decision(
            "ABSTAIN" if i else "ACCEPT",
            p,
            p - w,
            p + w,
            d["rho"].item(),
            w.item(),
            float("nan"),
            d["energy"].item(),
            d["ess"].item(),
            REASONS[i],
            (),
        )

    def metal(self):
        """Return a fixed-shape function. Rebuild after calibration or model changes."""
        if self.q is None:
            raise RuntimeError("fit first")
        n = self.shape[0] - 1
        config = mx.array(
            [
                self.pool,
                self.q.item(),
                *self.limits,
                self.reversal_limit,
                self.pair_limit,
                self.min_energy,
            ],
            dtype=mx.float32,
        )
        kernel = mx.fast.metal_kernel(
            name="causal_abstain",
            input_names=["p", "y", "inputs", "config"],
            output_names=["prediction", "width", "code"],
            source=_SOURCE,
        )
        shape = self.shape
        generation = self._generation

        def forward(x, history):
            if self._generation != generation:
                raise RuntimeError("rebuild Metal callable after refit")
            if x.shape[1:] != shape:
                raise ValueError("shape mismatch")
            p = self._outputs(x, history)
            b = len(x)
            return kernel(
                inputs=[p, history, x, config],
                template=[("N", n), ("D", shape[1]), ("H", 1)],
                grid=(b, 1, 1),
                threadgroup=(min(32, b), 1, 1),
                output_shapes=[(b,)] * 3,
                output_dtypes=[mx.float32, mx.float32, mx.int32],
            )

        return forward


_SOURCE = r"""
uint i=thread_position_in_grid.x;
uint a=i*(N+1), b=i*N;
float paired=0, old=0, contrast=0; float mean=0, ss=0, energy=0, mse=0, peak=0, prev=0, lag=0;
float4 increments=0.f; float4 means=0.f, m2=0.f;
bool valid=true;
for(int t=0;t<(N+1)*D;t++){
    valid &= ((as_type<uint>(inputs[a*D+t])&0x7f800000u)!=0x7f800000u);
}
for(int t=0;t<N;t++){
    float r=y[b+t]-p[(a+t)*H];
    valid &= ((as_type<uint>(r)&0x7f800000u)!=0x7f800000u);
    if(r*old<0){paired=max(paired,min(abs(r),abs(old)));contrast=max(contrast,abs(r-old));} old=r;
    mean+=r; mse+=r*r; energy+=p[(a+t)*H]*p[(a+t)*H];
}
mean/=float(N);
for(int t=0;t<N;t++){
    float z=y[b+t]-p[(a+t)*H]-mean;
    if(t%(N/4))increments[t/(N/4)]+=(z-prev)*(z-prev);
    lag+=z*prev; prev=z; ss+=z*z; peak=max(peak,abs(z));
    int k=t/(N/4);
    float diff=z-means[k];
    means[k]+=diff/float(1+t%(N/4));
    m2[k]+=diff*(z-means[k]);
}
float rho=lag/max(ss,1e-20f);
float ar=max(1.f,(1.f+rho)/max(1.f-rho,.01f));
float ess=float(N)/ar;
float s=max(ss/float(N),1e-20f);
float floorV=max(s*1e-6f,1e-20f);
float4 v=m2/float(N/4);
float ratio=(max(max(v.x,v.y),max(v.z,v.w))+floorV)/(min(min(v.x,v.y),min(v.z,v.w))+floorV);
float count=float(N/4-1);
float jump=(increments.w/count+floorV)/((increments.x+increments.y+increments.z)/(3.f*count)+floorV);
bool hetero=max(ratio/(1.f+4.f*max(abs(rho)-.35f,0.f)),jump*1.25f)>config[3];
float zmax=peak/sqrt(s);
bool spike=(zmax>config[2] && (!hetero || zmax>8.f)) || paired>config[5] || contrast>config[6]*sqrt(2.f*(mse+4.f*config[0])/float(N+4));
float within=max((v.x+v.y+v.z+v.w)*.25f,1e-20f);
float localR=clamp(1.f-(1.f-rho)*s/within,-.99f,.99f);
float inflate=max(1.f,(1.f+localR)/(1.f-localR));
bool shift=abs(means.w)*sqrt(float(N)/(3.f*within*inflate))>config[4];
float scale=sqrt((ess*mse/float(N)+32.f*config[0])/(ess+32.f));
for(int j=0;j<H;j++){
    float value=p[(a+N)*H+j];
    prediction[i*H+j]=value;
    width[(H==1?i:2*i)*H+j]=scale*config[H==1?1:8+j];
    if constexpr(H>1) width[(i*2+1)*H+j]=scale*config[8+H+j];
    valid &= ((as_type<uint>(value)&0x7f800000u)!=0x7f800000u);
}
float power=energy/max(mse,1e-20f*float(N));
bool bad=(as_type<uint>(scale+power+rho)&0x7f800000u)==0x7f800000u;
code[i]=!valid?1:bad?12:power<config[7]?2:spike?10:hetero?11:shift?3:0;
"""
