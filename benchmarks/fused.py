"""Fresh holdout and interleaved timing of the optional single-dispatch implementation."""

from time import perf_counter_ns
import mlx.core as mx
import numpy as np
from mlx_abstain import AbstentionGate, Harmonic
from mlx_abstain.metal import fused_harmonic
from .protocol import CASES, SEEDS, OUT, verify, dump
from .generators import sample
from .run_mlx_demo import save


def main():
    verify()
    m = Harmonic()
    g = AbstentionGate.load(OUT / "fast.json")
    fused = fused_harmonic(m, g)
    base = mx.compile(lambda x: m(x))
    holdout = []
    for i, (k, n) in enumerate(CASES.items()):
        x, y, _ = [
            mx.concatenate(parts)
            for parts in zip(
                *(sample(100000 + s + (0 if i == 1 else i), n, k) for s in SEEDS)
            )
        ]
        p, w, j, c = fused(x)
        ref = g.batch(m, x)
        delta = max(
            float(mx.max(mx.abs(u - ref[key])).item())
            for u, key in zip((p, w, j), ("pred", "width", "joint"))
        )
        mismatch = int(mx.sum(c != ref["code"]).item())
        holdout.append(
            dict(
                case=k,
                n=len(x),
                accepted=int((c == 0).sum().item()),
                mismatch=mismatch,
                max_error=delta,
                coverage=float(mx.mean((mx.abs(y - p) <= w).astype(mx.float32)).item())
                if i < 2
                else None,
                simultaneous=float(
                    mx.mean(
                        mx.all(mx.abs(y - p) <= j, axis=1).astype(mx.float32)
                    ).item()
                )
                if i < 2
                else None,
            )
        )
    save("metal_holdout", holdout)
    stress = []
    jobs = [
        (f"ar_{rho}_{noise}", sample(70000 + 10 * i + j, 100, rho=rho, noise=noise)[0])
        for i, rho in enumerate((0, 0.25, 0.5, 0.75, 0.9, 0.95))
        for j, noise in enumerate((0.01, 0.03, 0.05, 0.1, 0.2))
    ]
    jobs += [
        (k, sample(80100 + i, 100, k)[0])
        for i, k in enumerate(["walk", "hetero", "spike", "missing", "tiny"])
    ]
    for name, x in jobs:
        ref = g.batch(m, x)["code"]
        metal = fused(x)[-1]
        stress.append(
            dict(
                case=name,
                n=len(x),
                mismatch=int(mx.sum(ref != metal).item()),
                accepted=int(mx.sum(ref == 0).item()),
            )
        )
    save("metal_stress", stress)
    rows = []
    raw = []
    for n in (1, 32):
        x = sample(200011, n)[0]
        mx.eval(x)

        def timed(f):
            t = perf_counter_ns()
            mx.eval(f(x))
            mx.synchronize()
            return (perf_counter_ns() - t) / 1e6

        times = [[], []]
        peaks = [0, 0]
        for j in range(520):
            for i in (0, 1) if j % 2 == 0 else (1, 0):
                before = mx.get_active_memory()
                mx.reset_peak_memory()
                duration = timed((base, fused)[i])
                if j >= 20:
                    peaks[i] = max(peaks[i], mx.get_peak_memory() - before)
                    times[i].append(duration)
                    raw.append(
                        dict(
                            batch=n,
                            mode=("base", "metal")[i],
                            iteration=j - 20,
                            ms=duration,
                        )
                    )
        for i, values in enumerate(times):
            p50, p95, p99 = map(float, np.percentile(values, [50, 95, 99]))
            rows.append(
                dict(
                    batch=n,
                    mode=("base", "metal")[i],
                    p50=p50,
                    p95=p95,
                    p99=p99,
                    peak_mb=peaks[i] / 1e6,
                    throughput=1000 * n / float(np.mean(values)),
                    overhead=p50 / float(np.median(times[0])),
                )
            )
    save("metal_samples", raw)
    save("metal_latency", rows)
    dump("metal.json", dict(holdout=holdout, latency=rows))
    print(rows, holdout)


if __name__ == "__main__":
    main()
