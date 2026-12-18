# Three-source industrial validation — 2026-12-18

CPU exploratory evaluation, not an independent prospective acceptance test.
No claim of a universal 5% false-alarm rate. No change to forecast abstention
semantics. The new group-floor calibration, optional upper-tail guard band,
completed-window signal features, and causal N-of-M filter are opt-in.

## Data provenance and reproducibility

* SKAB: original data and pinned manifest in results/industrial_data_manifest.json;
  31 eligible trials, certified healthy commissioning prefix, held-out trials
  and held-out fault families. Previous protocol and exclusions retained.
* UCI Condition Monitoring of Hydraulic Systems, DOI 10.24432/C5CW21.
  Original zip SHA-256: 24128aad2ee45ee7e6b63ebbd9992cdf25d0483a2cebefbfc13bc69079af1f2.
  All 2,205 cycles, physical sensor channels only (no derived efficiency or
  stability flags as predictors). 21 fully nominal labeled cycles, one
  singleton and two runs of ten (one stability flag 1, the other 0).
  Main endpoint: 2-fold complete fault-profile holdout, entire healthy test
  runs held out, only five calibration cycles each; reference and calibration
  share the other contiguous healthy run. The empirical maximum fallback
  cannot resolve a 3% quantile from five cycles; no valid 3% guarantee.
  Secondary component-specific endpoints treat other component conditions as
  nuisance and hold out their combinations; different tasks, not comparable
  to all-fault classification. Component union is exploratory.
* Case Western Reserve University bearing dataset, selected 28 recordings
  from https://github.com/s-whynot/CWRU-dataset/tree/0d07cb1caf0a5a68a955c2f43cfc21b9a208406a.
  Drive-end 48k data, four motor loads, 0.007/0.014-inch defects, three fault
  families; four normal files. Exact paths and SHA-256 in results/cwru_external.json
  and in the required input cwru_manifest.json (copy the manifest object).
  Non-overlapping windows of 2,048 samples, full recordings separated by
  load; one other load for healthy calibration, remaining loads reference.
  Family-held-out supervised challenge also excludes the test family.
  Guard bands of 1 and 3 upper-tail spreads were tested after the initial
  results. They are exploratory variants, not frozen external validation.
  828 healthy windows are only four healthy recordings, not 828
  independent trials. No claim of production generalization.

Run from repository root with the industrial and benchmark extras installed:
```bash
python -m benchmarks.industrial_regimes --data /path/to/skab --group-calibration --output results/skab_group_calibration.json
python -m benchmarks.industrial_regimes --data /path/to/skab --persistence --output results/skab_persistence.json
python -m benchmarks.industrial_external --root /path/to/external_data --dataset hydraulic --output results/hydraulic_external.json
python -m benchmarks.industrial_external --root /path/to/external_data --dataset cwru --output results/cwru_external.json
```
External root contains hydraulic/ (unpacked UCI archive), cwru/ (manifest
paths), cwru_manifest.json. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0,
scikit-learn 1.8.0. Linux CPU; Metal kernels unavailable.

## Results

Sensitivity is TP/(TP+FN); FAR is FP/(FP+TN), not 1-precision.
Healthy rows are highly correlated and fault prevalence is artificially high.
Do not score on pooled F1 alone or interpret exploratory configuration
selection as an independent test.

| Dataset / configuration | Sensitivity | FAR |
|---|---:|---:|
| SKAB previous pooled/regime boosted nominal 3%, grouped | 77.02% | 3.48% |
| SKAB session max-floor grouped | 54.06% | 1.10% |
| SKAB session max-floor family held out | 69.01% | 9.00% |
| SKAB persistence grouped | 76.84% | 3.62% |
| SKAB persistence family held out | 74.69% | 17.74% |
| CWRU KNN, load held out, no guard band | 100% | 15.82% |
| CWRU KNN, 3-spread guard band, exploratory | 100% | 0.00% |
| CWRU ExtraTrees, load and family held out | 100% | 15.46% |
| Hydraulic KNN all-fault, no guard band | 99.63% | 80.00% |
| Hydraulic KNN all-fault, 1-spread margin | 98.03% | 50.00% |
| Hydraulic valve-only ExtraTrees | 89.26% | 0.71% |

The full all-fault industrial acceptance objective is not met. On SKAB the
worst-session calibration trades away substantial recall. Persistence did
not improve the primary point metrics. Hydraulic strict nominal negatives
are scarce and drift across runs; further healthy recordings are required.
CWRU guard-band results require a fresh, locked evaluation on independent
recordings. Keep the existing default operating profile and draft PR;
do not publish or merge as production-certified. Metal and Apple Silicon
performance remain unverified in this round.

### Component decomposition (secondary exploratory challenge)

| Hydraulic component endpoint | Sensitivity | FAR |
|---|---:|---:|
| Cooler | 100.00% | 2.97% |
| Valve | 89.26% | 0.71% |
| Pump | 93.90% | 0.66% |
| Accumulator | 79.70% | 2.84% |
| Any component (OR of out-of-fold predictions) | 99.59% | 0.00% |

For the union the 21 nominal cycles produced no alarms; 2,175/2,184
fault cycles were detected. Even assuming independent healthy cycles,
0/21 yields a one-sided 95% binomial upper limit of about 13.3%;
correlation makes this optimistic. Four component models use different
group folds; this is not a single prospective shared test split. This
improvement supports a specialized diagnostic architecture, not universal
validation. No component labels are used as model inputs.
