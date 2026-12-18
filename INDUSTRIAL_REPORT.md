# Industrial evaluation — unreleased experimental changes

## Status: not an industrial release candidate

The experiment was motivated by a failure of the original 0.4.0 CausalGate
on SKAB. In particular, pressure was rejected as null_energy on all 1,813
normal calibration windows. The new option disables this particular heuristic
without disabling finite-value checks or the other residual diagnostics.
Legacy CausalGate and MultiStepGate defaults are unchanged.

The native MultiSensorGate calibrates a regularized joint score from
recent measured levels, signed errors, RMS errors, and temporal variation.
Geometry is estimated on the first half of calibration rows; the second half
sets a split-conformal score threshold. Forecast intervals remain per-sensor
and separately calibrated; abstention is not an equipment fault diagnosis.
The opt-in recalibration operation requires a verified healthy reference and
does not change predictor weights. Missing/nonfinite inputs must be handled
as invalid, never interpreted as an all-clear.

## Data and protocol

- [SKAB](https://github.com/waico/SKAB), revision b2c0d46c2971dcbfe71e26087b6d231998bb91c2.
- 9,405 normal rows, chronological split 5,643 / 1,881 / 1,881 for training, calibration and validation.
- 32 available fault experiment CSVs, 32,953 evaluated origins, 12,270 labeled abnormal.
  The two documented paths valve1/16.csv and valve2/4.csv returned HTTP 404.
- Same frozen Ridge predictor, 4 multivariate lags, 64 completed outcomes,
  per-channel scales estimated on training only. Score labels are for the
  last observed sample, not the forecast target.
- Legacy rule reconstructed from identical per-sensor diagnostics by restoring
  energy < 1 and OR aggregation, reproducing the independently measured
  0.4.0 baseline exactly.
- The commissioning scenario uses the first 192 samples of each experiment.
  Dataset labels simulate an independent healthy-prefix certification
  (one experiment, other_2, fails certification and is excluded ONLY from
  this scenario). Evaluation begins after that prefix. No suffix labels
  enter fitting or threshold selection.
- Previously viewed benchmark; exploratory, not blind. Windows overlap,
  including across the geometry/threshold boundary; no exact conformal
  guarantee or independent-row confidence interval is claimed. Sample index,
  not elapsed wall time, defines the window. No pre-fault prognostic claim.

## Results

| Method (all 32 trials, 32,953 origins) | Recall | False-alarm rate | F1 |
|---|---:|---:|---:|
| Legacy abstention treated as alarm | 93.00% | 99.86% | 0.515 |
| Energy opt-out; abstention treated as alarm | 39.77% | 46.38% | 0.365 |
| New joint alarm, frozen calibration | 100.00% | 100.00% | 0.543 |

The frozen joint alarm does **not** solve transfer across operating regimes.
On the independent normal validation block it alarms on 99.61% of origins
(calibration 2.43%). With energy opt-out the abstention rate on normal
calibration is 4.58% vs 100% previously; on validation it is 24.99%.
Marginal forecast coverage is 95.09% on calibration and 94.45% on validation.

| Matched commissioning subset (31 trials, 28,366 origins) | Recall | False-alarm rate | F1 |
|---|---:|---:|---:|
| Frozen joint alarm | 100.00% | 100.00% | 0.591 |
| Joint alarm with healthy commissioning | 94.62% | 70.13% | 0.648 |

Commissioned mode detects at least one labeled abnormal sample in 30/31
trials, not evidence of early warning: the false-alarm rate is unacceptably
high. It does not reach the 5% operational target. Further work needs
independent normal operating regimes, calibration across sessions, cost-aware
thresholding and a held-out external fault dataset. Never use alarm alone
for safety-critical or automated equipment decisions.

## Reproduction

    python -m pip install -e '.[test,industrial]'
    python -m benchmarks.download_skab --data /tmp/skab-data
    python -m benchmarks.industrial --data /tmp/skab-data --output results/industrial.json

The benchmark JSON records per-trial counts; the data manifest records the
SHA-256 of every source file. Data are not bundled. The run used Linux x86_64,
MLX 0.33.0 CPU and Python 3.12.16; no Apple GPU latency claims are made.

## Tests

Initial expanded suite: 80 passed, 1 skipped, 38 blocked solely by
"no Metal back-end" on this Linux host. The subsequent focused suite
(see tests/test_multisensor.py) passed 5 CPU tests, with 2 Metal parity tests
skipped. Combined final coverage: 81 tests passed, 38 Metal-dependent
tests blocked and 2 additional tests skipped (40 total not verified on
hardware). The original Metal index changes require validation on Apple Silicon.
No release is published.
