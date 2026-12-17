"""Synchronized, closed-loop MLX timings. Run as python -m benchmarks.performance.

cold_ms is the first call for each operation in this process, not a Metal cache
flush. peak_mb subtracts active buffers immediately before the timed loop.
Throughput counts rows/s. Amortization assumes one refit per 200 forecasts.
"""

import csv
from pathlib import Path
from time import perf_counter_ns

import mlx.core as mx
import numpy as np

from mlx_abstain.gate import AbstentionGate
from mlx_abstain.streaming import Stream
from mlx_abstain.uncertainty import moving_block_bootstrap

from .generators import sample
from .models import Harmonic


def _batch(gate, model, x):
    result = gate.batch(model, x)
    mx.eval(*(result[k] for k in ("pred", "code", "width", "joint")))


def run(repeats=250, warmup=20, save=True):
    """Return one dictionary per benchmark. No data generation in timers."""
    if repeats < 1 or warmup < 0:
        raise ValueError("invalid repeat count or warmup")
    rows = []
    baseline = {}
    raw = []

    def measure(mode, operation, batch, fn, fit_ms=0):
        def time_call():
            start = perf_counter_ns()
            fn()
            mx.synchronize()
            return (perf_counter_ns() - start) / 1e6

        mx.synchronize()
        cold = time_call()
        for _ in range(warmup):
            time_call()
        before = mx.get_active_memory()
        mx.reset_peak_memory()
        times = [time_call() for _ in range(repeats)]
        peak = mx.get_peak_memory()
        p50, p95, p99 = map(float, np.percentile(times, [50, 95, 99]))
        mean = float(np.mean(times))
        if operation in ("batch", "compiled") and mode == "base":
            baseline[operation if operation == "compiled" else "batch", batch] = p50
        forecast = operation in ("batch", "compiled", "predict", "stream")
        rows.append(
            dict(
                mode=mode,
                operation=operation,
                batch=batch,
                repeats=repeats,
                cold_ms=cold,
                p50_ms=p50,
                p95_ms=p95,
                p99_ms=p99,
                throughput=1000 * batch / mean,
                peak_mb=max(0, peak - before) / 1e6,
                total_peak_mb=peak / 1e6,
                overhead=p50
                / baseline[operation if operation == "compiled" else "batch", batch]
                if forecast
                else None,
                amortized_ms=mean / batch + fit_ms / 200 if forecast else None,
            )
        )
        raw.extend((mode, operation, batch, i, ms) for i, ms in enumerate(times))
        return mean

    measure("base", "init", 1, Harmonic)
    model = Harmonic()
    cal, target, _ = sample(8844, 200)
    test = sample(8845, 32)[0]
    single = test[:1]
    mx.eval(cal, target, test, single)
    for x in (single, test):
        measure("base", "batch", len(x), lambda: mx.eval(model(x)))
    compiled_base = mx.compile(lambda x: model(x))
    for x in (single, test):
        measure("base", "compiled", len(x), lambda: mx.eval(compiled_base(x)))
    for mode in ("fast", "balanced", "robust"):
        gate = AbstentionGate(mode=mode)
        fit_ms = measure(mode, "fit", len(cal), lambda: gate.fit(model, cal, target))
        for x in (single, test):
            measure(mode, "batch", len(x), lambda: _batch(gate, model, x), fit_ms)
        compiled = gate.compiled(model)
        for x in (single, test):
            measure(mode, "compiled", len(x), lambda: mx.eval(compiled(x)), fit_ms)
        one = single[0]
        mx.eval(one)
        measure(mode, "predict", 1, lambda: gate.predict(model, one), fit_ms)
        # Fill the history outside the timer. Periodically replay the same
        # window to avoid a regime change or an underfilled streaming buffer.
        stream = Stream(model, gate, reset_on_shift=False)
        history = one.tolist()
        for value in history[:-1]:
            stream.update(value)
        from itertools import cycle

        values = cycle(history[-1:] + history[:-1])
        measure(mode, "stream", 1, lambda: stream.update(next(values)), fit_ms)
    measure(
        "robust",
        "bootstrap",
        1,
        lambda: mx.eval(moving_block_bootstrap(one, block_size=32, draws=256)),
    )
    if save:
        dest = Path(__file__).resolve().parents[1] / "results"
        dest.mkdir(exist_ok=True)
        with (dest / "latency.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        with (dest / "latency_samples.csv").open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(("mode", "operation", "batch", "iteration", "ms"))
            writer.writerows(raw)
    return rows


if __name__ == "__main__":
    run()
