"""Matched single-dispatch control with exactly the same coefficient reductions."""

import mlx.core as mx
import numpy as np
from time import perf_counter_ns
from mlx_abstain import Harmonic, AbstentionGate
from mlx_abstain.metal import _SOURCE, fused_harmonic
from .generators import sample
from .protocol import OUT, verify
from .run_mlx_demo import save


def main():
    verify()
    m = Harmonic()
    f = fused_harmonic(m, AbstentionGate.load(OUT / "fast.json"))
    source = (
        _SOURCE.split("mean /=")[0]
        + """
    for(int h=0;h<8;h++){
        pred[8*i+h]=dot(coeff,float2(future[h],future[8+h]));
    }
    """
    )
    kernel = mx.fast.metal_kernel(
        name="abstain_control",
        input_names=["x", "design", "future"],
        output_names=["pred"],
        source=source,
    )

    def base(x):
        n = x.shape[0]
        return kernel(
            inputs=[x, m.project, m.future],
            grid=(n, 1, 1),
            threadgroup=(min(32, n), 1, 1),
            output_shapes=[(n, 8)],
            output_dtypes=[mx.float32],
        )

    rows = []
    for n, kind in [
        (n, k) for k in ("white", "spike", "hetero", "weak") for n in (1, 32)
    ]:
        x = sample(201012, n, kind)[0]
        if kind == "weak":
            x = x + (0.13 * (mx.arange(256) == 173))[None, :]
        assert mx.allclose(base(x)[0], f(x)[0], atol=2e-6).item()
        ts = [[], []]
        peak = [0, 0]
        for j in range(520):
            for i in (0, 1) if j % 2 == 0 else (1, 0):
                before = mx.get_active_memory()
                mx.reset_peak_memory()
                start = perf_counter_ns()
                mx.eval((base, f)[i](x))
                mx.synchronize()
                ms = (perf_counter_ns() - start) / 1e6
                if j >= 20:
                    ts[i].append(ms)
                    peak[i] = max(peak[i], mx.get_peak_memory() - before)
        for i, v in enumerate(ts):
            p50, p95, p99 = np.percentile(v, [50, 95, 99])
            rows.append(
                dict(
                    batch=n,
                    scenario=kind,
                    mode=("control", "fast")[i],
                    p50=p50,
                    p95=p95,
                    p99=p99,
                    peak_mb=peak[i] / 1e6,
                    overhead=p50 / np.median(ts[0]),
                )
            )
    save("matched", rows)


if __name__ == "__main__":
    main()
