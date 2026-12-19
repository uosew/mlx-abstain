# mlx-abstain

[![PyPI version](https://img.shields.io/pypi/v/mlx-abstain.svg?color=0071e3)](https://pypi.org/project/mlx-abstain/) [![Python versions](https://img.shields.io/badge/python-3.10%2B-3776ab)](https://pypi.org/project/mlx-abstain/) [![License MIT](https://img.shields.io/badge/license-MIT-238636)](LICENSE)

**Give your MLX time-series model a way to say “I don’t know.”**

Calibrate prediction intervals on Apple Silicon and check incoming signals for drift, sudden spikes and changes in noise. Get an `ACCEPT` decision with a forecast or an `ABSTAIN` decision with a reason.

```sh
pip install mlx-abstain
```

[Quick start](#quick-start) · [PyPI](https://pypi.org/project/mlx-abstain/) · [Thermal example](examples/m4_thermal_real.py) · [Multistep example](examples/multistep.py) · [Full report](REPORT.md)

## Selective forecast risk (development branch)

The primary objective is **reliability of the forecast, not detection of
equipment faults**. The optional `ForecastRiskGate` leaves a frozen model's
point forecasts unchanged. It learns to predict whether absolute forecast
error will exceed an application-defined tolerance, then calibrates a cutoff
on a separate set of labeled forecasts. A low-risk decision is not a guarantee
that any individual forecast is correct.

```sh
pip install -e '.[selective]'
```

```python
from mlx_abstain import ForecastRiskGate

gate = ForecastRiskGate(tolerance=1.0, risk_target=0.05)
# Each previous/history array is [batch, T] with T >= 8; the forecasts
# in previous were made BEFORE their corresponding outcomes in history.
# f is the current frozen point forecast, y its subsequently realized target.
gateway = gate.fit(p_risk, history_risk, f_risk, y_risk)
gateway.calibrate(p_cal, history_cal, f_cal, y_cal)
decision = gateway.batch(p_live, history_live, f_live)
# decision["accepted"], decision["abstain"], decision["pred"]
```

The base-model training, risk fitting, threshold calibration, and test
must be disjoint. Do not initialize historical predictions using future
outcomes. The optional context contains only information available at
the forecast origin. By default risk calibration is empirical, not a
distribution-shift guarantee. `confidence=0.95` with
`calibrate(..., independent=True)` is for genuinely independent, identically
distributed calibration rows only (not overlapping windows). The alternative
`calibrate_coverage(..., coverage=0.7)` is an explicit coverage budget,
not a risk promise. The gate can legitimately abstain on every forecast
when calibration finds no eligible threshold.

[Selective forecast benchmark and limitations](SELECTIVE_FORECAST_REPORT.md).
Experimental equipment alarm functionality remains available as a separate
application; it is not evidence that the forecast-abstention objective is met.

## Experimental local-language-model abstention

For generated answers, use the separate opt-in LanguageRiskGate; it does not
replace the time-series forecast gates. Fit on labeled answer signals (such as
token probability, margin, entropy and lexical evidence), then calibrate on
disjoint labeled answers. Inference uses only those observable signals.

```python
from mlx_abstain import LanguageRiskGate

gate = LanguageRiskGate(risk_target=0.05)
gate.fit(risk_signals, risk_correct)
gate.calibrate(cal_signals, cal_correct)
decision = gate.batch(live_signals)
# decision["accepted"] and decision["abstain"]
```

Install the native MLX runtime with `pip install -e '.[language]'`.
For CPU benchmarking, the optional GGUF backend uses llama-cpp-python.
The gate estimates answer-error risk, **not factual truth**; empirical
calibration can fail after distribution shift. For explicit record lookups,
verify_record_answer implements a strict deterministic evidence check, not
general semantic verification. Nothing is accepted if no threshold qualifies.

[Local-language-model evaluation, setup and limitations](LANGUAGE_ABSTENTION_REPORT.md).

## Certified Epistemic Engine (experimental)

The optional CertifiedEpistemicEngine compiles a restricted typed problem
language into Lean 4.19.0 proofs. It distinguishes formally true/false
natural-number arithmetic, exact rational probabilities in finite models,
a rigorous zero-error IID audit guarantee, and abstention. Lean validates
the mathematics, **not** unsupported assumptions about the real world.
Install the pinned Lean toolchain separately (e.g. using elan); no Mathlib
dependency or network call is required at runtime.

```python
from mlx_abstain import CertifiedEpistemicEngine

engine = CertifiedEpistemicEngine()  # Lean 4.19.0 must be on PATH
r = engine.assess({"kind": "partition", "weights": [980, 10, 7, 3]})
# exact 49/50 event probability; residual 1/100, 7/1000, 3/1000
# r["lean_verified"] is true only after successful kernel and axiom audit
assert engine.recheck({"kind": "partition", "weights": [980, 10, 7, 3]}, r)
```

A language or forecast gate's held-out accepted correctness labels can be
audited with engine.audit_gate(accepted, correct, ...), using the explicit
IID, frozen-policy, prespecified-test and label-quality attestations.
149 independently sampled, zero-error accepted decisions suffice for a
one-sided 95% confidence rejection of rational error rates at least 2%.
This is not a 98% posterior probability of an individual statement, and
independence is not inferred by Lean.

[Formalization, 500-problem benchmark and limitations](EPISTEMIC_REPORT.md).

## What happens 16 seconds ahead?

A temperature forecast gets harder as you look further ahead. In our M4 sensor example, using the same one-step uncertainty estimate at every step covered **90.7%** of temperatures at one second and just **29.2%** at 16 seconds. Calibrating each step separately kept average coverage near the **95%** target.

![MLP16 on M4 thermal windows. Average marginal coverage was 94.65% with mlx-abstain and 46.25% with the IID baseline.](results/thermal_coverage.png)

The forecasts are identical. The intervals change. Across 332 overlapping windows, the calibrated intervals were wider than the naive IID intervals and **13.31% narrower** than standard split conformal intervals. These averages include all windows, even the three where the gate abstained.

| MLP16 · 16 steps | Coverage | Mean full width | Interval score ↓ |
|---|---:|---:|---:|
| IID one-step scale | 46.25% | 2.33 °C | 55.74 |
| Gaussian per step | 96.84% | 13.58 °C | 17.00 |
| Split conformal per step | 93.99% | 11.41 °C | 16.76 |
| **mlx-abstain** | **94.65%** | **9.89 °C** | **15.21** |

A lower score rewards narrower intervals while penalizing missed temperatures. [Compare all configurations](#where-does-adaptive-scaling-help) · [Download the data](results/interval_comparison.csv)

> **Metal on Apple M4** · Median latency with the gate was **1.14×–1.39×** model-only latency across [24 multistep configurations](results/multistep_latency.csv).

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

## Choose a gate

| Forecasting task | Interface | Working example |
|---|---|---|
| Periodic signals with a known period | `AbstentionGate` | [Harmonic forecast](examples/quickstart.py) |
| One step from a trained MLX model | `CausalGate` | [Temperature prediction](examples/nonharmonic.py) |
| Several future steps from one input | `MultiStepGate` | [ARX and MLP16](examples/multistep.py) |

<details>
<summary>Model adapters, calibration inputs and Metal inference</summary>

### Bring your own model

A model adapter implements `forecast(x) -> Forecast` for float32 arrays shaped (batch, time). Return the fitted history, forecast (batch, horizon), equal-block forecasts (batch, blocks, horizon), iid standard error per unit residual noise and optional block supports. Block estimates should average to the full forecast. Supply a separate calibration set matching your forecasting target. Refit after any model, horizon or distribution change.

Use `predict` for one decision, `batch` for MLX diagnostics and `compiled(model)` for a pure fixed-model graph. Outputs of the compiled path are prediction, marginal and simultaneous half-widths and code (zero means accept). Rebuild compiled graphs after calibration changes. Use `Stream` for rolling updates. Standalone routines live in `uncertainty`, `residuals`, `stability` and `calibration`.

### One-step forecasts without a harmonic basis

A frozen MLX callable takes a two-dimensional array of feature rows and returns one float32 value per row. Encode lags in each row. Feature collection must stop before the target, and inference must be deterministic and independent across rows. The last row is the forecast origin. Earlier rows have known outcomes.

```python
from mlx_abstain import CausalGate
gate = CausalGate(model).fit(cal_x, cal_history, cal_target, training_rmse=fit_rmse)
decision = gate.predict(x[0], history[0])
predict_gpu = gate.metal()
prediction, half_width, code = predict_gpu(x, history)
```

Features have shape (batch, T+1, inputs), history (batch, T) and calibration targets (batch,). Use float32 and T divisible by four, at least 32. Code zero means accept. Refit and rebuild the kernel after changing the model or input distribution. The causal decision has no structural stability estimate. Its stability field is NaN. The standard harmonic interface remains available. Pass `sensitive=True` to an AbstentionGate for the v0.3 weak-anomaly profile. The default retains the previous conservative detector.

### Direct multistep forecasts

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

</details>

## Where does adaptive scaling help?

We compared the same point forecasts with two ways of setting interval widths. Standard split conformal uses a fixed error quantile for each step. `mlx-abstain` adjusts the width to recent forecast errors.

![Interval score improved in all six thermal comparisons and declined in five of six simulations.](results/interval_scores.png)

On the M4 thermal sample the score fell **7.31%** on average. In nonlinear simulations it rose **0.40%**. Each model and horizon gets equal weight. The thermal sample comes from two previously examined sessions with overlapping windows. These exploratory results do not establish superiority on new deployments.

[Methods and all 12 comparisons](REPORT.md#interval-comparison) · [Source code](benchmarks/interval_comparison.py) · [CSV](results/interval_comparison.csv)

## Apple M4 measurements

![Latency ratios of gated and model-only inference on Apple M4 for ARX and MLP16 at batches 1 and 32.](results/metal_multistep.png)

The gate added **14–39%** to median latency. For example, on the thermal MLP16 model at 16 steps and batch size 1, median latency went from **0.232 ms to 0.281 ms**. Timings cover synchronized inference after warm-up. [Latency CSV with p95 and p99](results/multistep_latency.csv)

Marginal coverage counts individual forecast steps. Simultaneous coverage requires the entire path to fit inside a separately calibrated, wider band.

| Direct horizons | Marginal coverage | Simultaneous coverage | Maximum median ratio |
|---|---:|---:|---:|
| M4 identification, 4/8/16 | 93.11–94.80% | 94.28–96.12% | 1.335× |
| Nonlinear simulations, 4/8/16 | 95.10–95.78% | 95.05–95.80% | 1.390× |

[Coverage by forecast step](results/horizons.png) · [Multistep results](results/multistep.csv)

## What triggers abstention?

In the paired synthetic harmonic benchmark, the new detector caught more anomalies in correlated noise and rejected more clean windows. Each row uses 1,000 windows per profile.

| Input | Previous profile | New profile |
|---|---:|---:|
| 3σ impulse in correlated noise | 10.8% | 90.2% |
| 3σ impulse in white noise | 8.5% | 10.6% |
| 1σ level shift in correlated noise | 32.8% | 46.2% |
| Clean signal with correlated noise | 0.8% | 1.7% |

These are rejection rates, including rejections for other reasons. Weak impulses in white noise remain hard to detect. [Detection curves](results/weak.png) · [Counts and reasons](results/weak.csv)

## Reproduce the benchmarks

Use the current GitHub checkout for the post-release comparisons and figures. The [v0.4.0 ZIP](https://github.com/uosew/mlx-abstain/releases/download/v0.4.0/mlx-abstain-0.4.0.zip) contains the original benchmarks, examples and an anonymized [thermal sample](examples/data/m4_thermal_sample.csv). The PyPI distributions exclude the sample. Run these commands from the project root.

```sh
python -m pip install -e '.[test,benchmark]'
python -m pytest -q
python examples/multistep.py
python -m benchmarks.interval_comparison
python -m benchmarks.evidence_plots
```

<details>
<summary>Rerun the original benchmark suite (overwrites saved measurements)</summary>

```sh
python -m benchmarks.run_mlx_demo --phase test
python -m benchmarks.multistep
python -m benchmarks.generalization
python -m benchmarks.weak
python -m benchmarks.matched
python -m benchmarks.fused
```

</details>

## Limitations

95% is the nominal calibration level. Exact split-conformal guarantees require exchangeable trajectories. S01 and S02 are previously examined identification sessions with overlapping windows. No blind rollout was accessed. The model must encode its own lags and prevent future information entering the features. Runtime ratios refer to synchronized steady-state medians on tested shapes. See [measurements](REPORT.md), [horizons](results/horizons.png) and [anomaly curves](results/weak.png). The thermal example processes the bundled sample locally.

## Experimental multisensor gate (development branch)

The new MultiSensorGate separates an unreliable forecast from an equipment
alarm. These are not interchangeable. CausalGate and MultiStepGate now
accept min_energy=None to disable the fixed null-energy rejection for
applications where near-zero predictions can be meaningful. Their defaults
are unchanged. MultiSensorGate defaults to that opt-out and retains each
channel's diagnostic reason code.

    from mlx_abstain import MultiSensorGate
    gate = MultiSensorGate(model, alarm_rate=0.05)
    gate.fit(cal_x, cal_history, cal_target, training_rmse=training_rmse)
    result = gate.batch(x, history)
    # result["alarm"], result["abstain"], result["valid"], result["sensor_codes"]

A model maps float32 [rows, features] to [rows, sensors]. Completed history
has shape [batch, T, sensors]; inputs have T+1 rows and targets [batch,
sensors]. The final feature row may predict the next observation; it is not
used in the joint alarm score. The result includes point forecasts and
marginal conformal half-widths. An invalid input is explicitly marked
invalid and abstained; the absence of an alarm on an invalid row is not a
healthy decision.

For supervised maintenance or commissioning, explicitly call
gate.recalibrate(cal_x, cal_history, cal_target, verified_healthy=True)
only after independent confirmation of health and while keeping the model
and preprocessing fixed. There is no automatic assimilation of faults.
A nominal alarm_rate is not a guarantee under distribution shift or
overlapping time windows.

**Not ready for industrial deployment.** The exploratory SKAB results
show substantial transfer failures and high false-alarm rates even with
commissioning; see [industrial evaluation](INDUSTRIAL_REPORT.md).


## Experimental regime-aware equipment alarms

Install the optional CPU scorer with the industrial extra. The alarm scorer
is independent of the MLX forecast gate: use its alarm and valid fields
alongside forecast abstention, never as interchangeable decisions.

    from mlx_abstain import OperatingRegimeGate, RegimeFeatures
    encoder = RegimeFeatures(expanded=True).fit(healthy_reference, verified_healthy=True)
    context = encoder.commission(healthy_prefix, verified_healthy=True)
    # Features are computed from completed [batch,64,sensors] histories.
    features = encoder.transform(history, context)
    # Fit and calibrate using distinct verified sessions, not the test stream.
    gate = OperatingRegimeGate(method="boosted", alarm_rate=0.03)
    gate.fit_reference(train_features, train_labels)
    gate.calibrate(healthy_calibration_features, verified_healthy=True)
    result = gate.batch(features)

Use method="knn" with verified healthy reference features for the
normal-only alternative; labeled faults are required for boosted or
extra_trees. Each calibration uses regime-specific thresholds where enough
healthy samples are available, otherwise pooled fallback. The output
identifies the assigned regime and whether its threshold is local.
The regime_clip parameter defaults to 5 to limit extreme values during
clustering only. The exploratory clip-10000 candidate had better pooled
metrics in SKAB but much sparser regime support.

On the repeated SKAB grouped evaluation, a supervised variant achieved
3.48% pooled FAR with 77.02% recall. Entirely unseen fault families raised
FAR to 17.86%; the target is not guaranteed. See [regime report](REGIME_REPORT.md)
and [grouped results](results/industrial_regimes.json). This is not a
production safety system or an Apple GPU benchmark.

### Living Brain H24 — formal combinatorial discovery audit

The optional Certified Epistemic Engine can now read an existing Living Brain
`modular_hunt.db` **without writing to it**. It distinguishes a checked
witness (lower bound), a certified maximum, a refuted upper bound and
abstention. Solver verification flags and agreement with a conjecture are
not treated as proof or as IID statistical samples.

```bash
python -m mlx_abstain.living_brain \
  --db /path/to/LivingBrain/modular_hunt.db \
  --lean /path/to/lean \
  --output living-brain-certificates
```

Lean proves the universal bound |A| ≤ floor(n/2) for the modular equation
x + b*y + c = z, with repeated coordinates allowed. When n is positive
and even, b is odd and c is even, the odd residues attain the bound,
certifying the exact maximum for the entire family, without enumerating
subsets. Small instances up to n=9 can also be proved by complete finite
enumeration. Larger arbitrary instances require additional upper-bound
proofs; a witness alone must not be interpreted as a maximum. See
[LIVING_BRAIN_REPORT.md](LIVING_BRAIN_REPORT.md).

#### Symbolic K3 theory (x + 3y = z)

`engine.assess({"kind": "k3_bounds", "n": 655})` certifies the constructive
Living Brain conjectured value as a **lower bound** and a universal upper
bound, without enumerating subsets. For even moduli or when the bounds
coincide it certifies the exact maximum. For odd moduli the upper bound is
floor((n−1)/3), with a CRT refinement when 3 divides n but 9 does not.
For odd multiples of 9, `k3_restricted_nine` proves the exact maximum
2n/9 **only in the domain excluding multiples of 3**.

The command above accepts `--k3-theory` to apply the symbolic K3 gate
to H24 rows. The complete conjectured upper bound remains open.
See [K3_THEORY_REPORT.md](K3_THEORY_REPORT.md) for proof statements,
reproducible tests, and limits.

### Living Brain Meta-Evolution (experimental research)

The opt-in `mlx_abstain.meta_evolution` module evolves typed algorithm
policies for exact maximum-weight forbidden-hyperedge search. It combines
branch selection, constructive heuristics, certified upper bounds and
stopping policies; it stores candidate lineage in a hash-linked archive.
A separate checker validates witnesses and exact-search certificates,
and budget exhaustion produces abstention. The benchmark freezes a
100-instance holdout, excludes one problem family from development,
and compares the selected policy with two fixed policies under equal
abstract work allowances. No Apple GPU or 7B inference is needed to
run the model-independent engine.

```sh
python -m benchmarks.meta_evolution_100 all --out new-meta-run
```

See [META_EVOLUTION_REPORT.md](META_EVOLUTION_REPORT.md). A separate
optional CPU-LLM proposal pilot is available in
`benchmarks.meta_evolution_llm_pilot`; it measures policy selection, not
model-alone mathematical discovery.

### Experimental: Living Brain proof-carrying rule synthesis

The Meta-Evolution Engine can now synthesize local mathematical pruning
inequalities rather than just combine named policies. Generated rules are
independently checked, exportable to Lean 4, and reusable via generic
hypergraph matching. The experimental candidates did not beat the existing
champion on paired 100-instance benchmarks, so the conservative validation
gate does not promote them. See [the synthesis report](RULE_SYNTHESIS_REPORT.md).

### Experimental: counterexample-guided algorithm synthesis

Living Brain can synthesize and verify transformation guards by iteratively
finding concrete semantic counterexamples, then compile those guards into
constraint deletion, vertex exchange, and independent factorization programs.
It selects deployment schedules on separate data and only promotes a verified
archive when the validation and holdout acceptance gates pass. See
[CEGIS report](CEGIS_REPORT.md).
