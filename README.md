# mlx-abstain

[![PyPI version](https://img.shields.io/pypi/v/mlx-abstain.svg?color=0071e3)](https://pypi.org/project/mlx-abstain/) [![Python versions](https://img.shields.io/badge/python-3.10%2B-3776ab)](https://pypi.org/project/mlx-abstain/) [![License MIT](https://img.shields.io/badge/license-MIT-238636)](LICENSE)

**Give your MLX time-series model a way to say “I don’t know.”**

Calibrate prediction intervals on Apple Silicon and check incoming signals for drift, sudden spikes and changes in noise. Get an `ACCEPT` decision with a forecast or an `ABSTAIN` decision with a reason.

```sh
pip install mlx-abstain
```

[Quick start](#quick-start) · [Multistep example](examples/multistep.py) · [M4 thermal data](examples/m4_thermal_real.py) · [Benchmark report](REPORT.md)

## How well do 16-step forecasts hold up?

On Apple M4 thermal data, the MLP16 model’s intervals covered **46.25%** of target values under the independent-noise (IID) assumption. With `mlx-abstain`, coverage averaged **94.65%** across the same 16 steps, against a 95% target.

> **Metal overhead on Apple M4 · 1.14×–1.39× baseline latency**
>
> Adding the gate increased median latency by 14–39% across [24 benchmark configurations](results/multistep_latency.csv) with batch sizes 1 and 32 and horizons of 4, 8 and 16 steps.

![Marginal coverage at each of 16 forecast steps for ARX and MLP16 on M4 thermal data and nonlinear simulations. The dashed line marks 95%.](results/horizons.png)

*Each point shows how often the calibrated interval covered the target at that forecast step. The [per-step data](results/horizons.csv) and [IID comparison](results/multistep.csv) are available as CSV.*

## Quick start

On an Apple Silicon Mac with Python 3.10+, calibrate on 100 noisy signals, then forecast the next eight values of a separate signal.

```python
import mlx.core as mx
from mlx_abstain import AbstentionGate, Harmonic
model = Harmonic(period=32, horizon=8)
phase = mx.random.uniform(0, 6.28, (101, 1), key=mx.random.key(10))
clean = mx.sin(mx.arange(136) * (mx.pi / 16) + phase)
observed = clean + 0.02 * mx.random.normal(clean.shape, key=mx.random.key(11))
gate = AbstentionGate().fit(model, observed[:100, :128], clean[:100, 128:])
decision = gate.predict(model, observed[100, :128])
print(decision.status, decision.prediction if decision.accepted else decision.reason)
```

The seeded example prints `ACCEPT` and eight predictions. If the gate abstains, the same code prints `decision.reason`.

### Bring your own model

A model adapter implements `forecast(x) -> Forecast` for float32 arrays shaped (batch, time). Return the fitted history, forecast (batch, horizon), equal-block forecasts (batch, blocks, horizon), iid standard error per unit residual noise and optional block supports. Block estimates should average to the full forecast. Supply a separate calibration set matching your forecasting target. Refit after any model, horizon or distribution change.

Use `predict` for one decision, `batch` for MLX diagnostics and `compiled(model)` for a pure fixed-model graph. Outputs of the compiled path are prediction, marginal and simultaneous half-widths and code (zero means accept). Rebuild compiled graphs after calibration changes. Use `Stream` for rolling updates. Standalone routines live in `uncertainty`, `residuals`, `stability` and `calibration`.

## One-step forecasts without a harmonic basis

A frozen MLX callable takes a two-dimensional array of feature rows and returns one float32 value per row. Encode lags in each row. Feature collection must stop before the target, and inference must be deterministic and independent across rows. The last row is the forecast origin. Earlier rows have known outcomes.

```python
from mlx_abstain import CausalGate
gate = CausalGate(model).fit(cal_x, cal_history, cal_target, training_rmse=fit_rmse)
decision = gate.predict(x[0], history[0])
predict_gpu = gate.metal()
prediction, half_width, code = predict_gpu(x, history)
```

Features have shape (batch, T+1, inputs), history (batch, T) and calibration targets (batch,). Use float32 and T divisible by four, at least 32. Code zero means accept. Refit and rebuild the kernel after changing the model or input distribution. The causal decision has no structural stability estimate. Its stability field is NaN. The standard harmonic interface remains available. Pass `sensitive=True` to an AbstentionGate for the v0.3 weak-anomaly profile. The default retains the previous conservative detector.

## Direct multistep forecasts

Use a frozen, row-independent MLX callable that maps (rows, features) to (rows, H) for H consecutive future steps starting at +1. Supply only features available at each origin. The training RMSE vector must come from training data and have one positive entry per horizon. The calibration target has shape (batch, H). The observed history still has shape (batch, T). Its last sample is known at forecast time.

```python
from mlx_abstain import MultiStepGate
gate = MultiStepGate(model, confidence=0.95)
gate.fit(cal_x, cal_history, cal_target, training_rmse=rmse_by_horizon)
decision = gate.predict(x[0], history[0])
p, marginal, joint, code = gate.metal()(x, history)
```

The two width arrays contain half-widths. The returned Decision defaults to the simultaneous band. Use `simultaneous=False` for marginal intervals. A single decision applies to the full trajectory. Rebuild the Metal callable after each fit.

For the harmonic model choose `AbstentionGate(mode="fast", innovations=True)` to run the new conditional residual check. The legacy sensitive profile is available via `sensitive=True`. CausalGate includes a standardized adjacent-error contrast by default. Pass `contrast=False` to retain the previous behavior.

## Apple M4 measurements

| Direct horizons | Marginal coverage | Simultaneous coverage | Maximum median ratio |
|---|---:|---:|---:|
| M4 identification, 4/8/16 | 93.11–94.80% | 94.28–96.12% | 1.335× |
| Nonlinear simulations, 4/8/16 | 95.10–95.78% | 95.05–95.80% | 1.390× |

On paired correlated-noise windows, 3σ pulse rejection increased from 10.8% to 90.2% and 1σ level shift rejection from 32.8% to 46.2%. Clean rejections increased from 0.8% to 1.7%. Many small impulses in white noise remain undetected.

## Reproduce the benchmarks

Clone this repository or extract the [full project ZIP](https://github.com/uosew/mlx-abstain/releases/download/v0.4.0/mlx-abstain-0.4.0.zip). Both include the examples and an anonymized [thermal sample](examples/data/m4_thermal_sample.csv). The PyPI distributions exclude the sample. Run these commands from the project root.

```sh
python -m pip install -e '.[test,benchmark]'
python -m pytest -q
python examples/multistep.py
python -m benchmarks.run_mlx_demo --phase test
python -m benchmarks.multistep
python -m benchmarks.generalization
python -m benchmarks.weak
python -m benchmarks.matched
python -m benchmarks.fused
```

## Limitations

95% is the nominal calibration level. Exact split-conformal guarantees require exchangeable trajectories. S01 and S02 are previously examined identification sessions with overlapping windows. No blind rollout was accessed. The model must encode its own lags and prevent future information entering the features. Runtime ratios refer to synchronized steady-state medians on tested shapes. See [measurements](REPORT.md), [horizons](results/horizons.png) and [anomaly curves](results/weak.png). The thermal example processes the bundled sample locally.
