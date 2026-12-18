# Forecast abstention: model-paired evaluation (2026-12-18)

This is the original mission of mlx-abstain: reject unreliable predictions,
not classify machine faults. The new opt-in CPU ForecastRiskGate predicts the
risk that a frozen model's absolute one-step forecast error exceeds a defined
tolerance. It uses only past realized residuals, observations, forecast changes,
and optional origin-available context. The learned_residual variant omits
absolute levels and current raw context. The original CausalGate, interval
calibration, Metal API and experimental industrial code are retained, unchanged.

## Acceptance criterion and method

A configuration meets the empirical goal only when test conditional accuracy
is at least 95% AND test acceptance/coverage at least 70%. All-abstention fails
the useful-coverage requirement; accuracy is undefined when nothing is accepted.
An incorrect prediction means absolute point error exceeds a source-specific
tolerance fixed from base-training persistence's 80th error percentile.
The tolerance is a reproducible illustrative operating specification, not a
validated engineering or clinical limit. Accuracy within tolerance is distinct
from marginal prediction-interval coverage, error capture, and precision.

Models: genuine MLX affine ARX and 32-unit residual neural MLP, scikit-learn
histogram gradient boosting, plus non-AI persistence control. The original
CausalGate and risk gate see identical frozen forecasts, with no test retraining.
The delta and invariant variants are exploratory follow-ups after the initial
benchmark; the invariant variant uses lag differences and a training-tail
shrinkage toward persistence. Never compare gated result to another point model
as if it were the same baseline.

Four disjoint sets: base model training, supervised error-risk fit, threshold
calibration, test. The empirical conservative policy calibrates at 3% risk.
A second nominal 5% policy is reported for invariant models, explicitly
exploratory. A coverage-budget policy uses the 70th percentile of calibration
scores, without target labels for threshold selection; its test coverage can
differ substantially. It is not a calibrated error-rate guarantee. Report all
configurations, not a retrospectively chosen single best model. On all real
datasets rows are serially dependent; no binomial confidence claim is made.

## Data

* M4 thermal sample bundled with repo: chronological split within S01 and
  complete S02 test. Forecast die temperature one sample ahead.
* SKAB: complete experimental sessions separated across all four stages, split
  files recorded in results. Forecast flow rate one sample ahead, no anomaly
  labels used. Normal recording used at base-model training only.
* UCI Hydraulic: original archive hash in EXTERNAL_BENCHMARK_REPORT.md.
  Forecast mean pump power for next fully unobserved cycle; use completed
  cycles only. Chronological blocks; true unseen operating regime can cause
  severe forecast shift. No component state labels used.
* UCI Air Quality (https://archive.ics.uci.edu/dataset/360/air+quality),
  newly acquired archive SHA-256
  d4a64013fb385288a8a48d9d193ca7079b2e1bbddf6f8d458feb8c08ab2b8a2a.
  Hourly ambient temperature forecast, chronological 40/20/20/20 split,
  missing -200 rows discarded without interpolation and contiguous runs
  kept separately. First delta evaluation on this source after initial
  policy development; subsequent invariant variants exploratory.
* Nonlinear synthetic sequences: separate seeds and complete paths; latent
  noise switches. Ordinary windows correlated within trajectories.
* Independent synthetic validation: one final forecast per independent
  trajectory, 1,500 risk-fit, 2,500 calibration, 3,000 test, disjoint
  generator seeds. 52 thresholds fixed from risk-fit data and a simultaneous
  95% one-sided Clopper-Pearson bound corrected by Bonferroni. Under IID
  sampling, conditional on fitted scorer, this bounds risk for the selected
  threshold with the specified confidence; not guaranteed under drift.

## Run

```bash
pip install -e '.[selective,industrial,test]'
python -m benchmarks.selective_forecast --skab /path/skab --hydraulic /path/hydraulic --output results/selective_forecasts.json
python -m benchmarks.selective_forecast --skab /path/skab --hydraulic /path/hydraulic --delta --output results/selective_forecasts_delta.json
python -m benchmarks.selective_forecast --skab /path/skab --hydraulic /path/hydraulic --airquality /path/airquality --only airquality --delta --output results/selective_forecasts_airquality.json
python -m benchmarks.selective_forecast --skab /path/skab --hydraulic /path/hydraulic --airquality /path/airquality --invariant --output results/selective_forecasts_invariant.json
python -m benchmarks.selective_independent --output results/selective_independent.json
```

Linux CPU, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, sklearn 1.8.0.
No Apple Silicon performance measurement or changes to Metal implementation.
18 focused tests pass; full suite 99 pass, 2 skip, 38 unavailable Metal failures.

## Results (selected readable comparisons; all policies in JSON)

| Source / frozen model | No gate: accuracy | Original: accuracy / coverage | New: accuracy / coverage | New policy |
|---|---:|---:|---:|---|
| SKAB / MLX-ARX-invariant | 94.32% | 94.51% / 98.66% | 96.11% / 80.45% | residual nominal 5% |
| SKAB / MLX-MLP32-delta | 93.96% | 94.18% / 99.19% | 96.36% / 71.36% | learned coverage budget |
| SKAB / GradientBoosting | 91.72% | 91.81% / 96.11% | 97.75% / 75.48% | learned coverage budget |
| Air quality / MLX-ARX-invariant | 95.69% | 95.67% / 99.51% | 97.10% / 76.35% | residual conservative 3% |
| Air quality / MLX-MLP32-invariant | 96.06% | 95.99% / 95.32% | 97.24% / 84.85% | residual conservative 3% |
| Air quality / GradientBoosting-invariant | 98.03% | 97.95% / 96.06% | 98.03% / 100% | residual, no need to abstain |
| M4 / MLX-ARX-invariant | 48.54% | 49.84% / 92.69% | undefined / 0% | residual nominal 5% |
| Hydraulic / MLX-ARX-invariant | 90.93% | 91.10% / 92.58% | undefined / 0% | residual nominal 5% |
| Independent synthetic / MLX-ARX-invariant | 83.80% | not evaluated | 96.54% / 45.27% | simultaneous 95% bound |

On SKAB, the nominal five-percent residual policy for the invariant ARX
accepted 1,798/2,235 and made 70 excessive errors among accepted forecasts;
57/127 baseline errors were intercepted. Air MLP accepted 689/812 and made
19 excessive errors among accepted forecasts; the baseline made 32 errors.
GradientBoosting on air already passed target without abstaining.

The independent test has 47 errors among 1,358 accepted forecasts, intercepts
439/486 errors (90.33%), and reduces mean absolute error on accepted forecasts
from overall 0.2588 to 0.1256. Calibration simultaneous upper bound was 4.70%.
Coverage is below 70%, so this does not meet the combined objective.

Thermal tolerance 0.2056 °C is a stringent training-derived specification;
the new season/session has much greater errors. Hydraulic tolerance 3.2883
in recorded mean pump-power units. SKAB tolerance 0.96 in recorded flow
units. Air temperature tolerance 2.0 °C. These differing tolerances are
not interchangeable across sources. The independent synthetic tolerance
is 0.5288 arbitrary units.

**Conclusion:** the target is met in multiple model/source combinations,
but not generally. It is not scientifically valid to claim 95/100
universal abstention effectiveness. An always-reject policy is not success,
and an already good model does not need artificial abstention.
