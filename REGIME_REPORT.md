# Operating-regime calibration — SKAB follow-up (unreleased)

## Outcome

The pooled false-alarm target under 5% was reached on the same commissioned
suffix evaluation used before (31 experiments, 28,366 overlapping windows;
11,886 abnormal, 16,480 normal). The strongest balanced candidate at nominal
3% calibration achieved 77.02% recall, 3.48% FAR, 94.11% precision and F1
0.847. This is **not** a universal <5% guarantee: one outer fold exceeded 5%,
and generalization to entirely unseen fault families failed the target.

| Matched evaluation, 31 runs | Recall | FAR | Precision | F1 | Runs with hit |
|---|---:|---:|---:|---:|---:|
| Previous commissioned joint alarm | 94.62% | 70.13% | 49.32% | 0.648 | 30/31 |
| Healthy-only kNN, pooled 3% | 38.38% | 4.51% | 85.99% | 0.531 | 21/31 |
| Healthy-only kNN, regime 2% | 39.66% | 4.65% | 86.02% | 0.543 | 21/31 |
| Labeled ExtraTrees, pooled 3% | 72.18% | 3.24% | 94.14% | 0.817 | 27/31 |
| Labeled boosted, pooled 3% | 76.58% | 3.48% | 94.08% | 0.844 | 29/31 |
| Labeled boosted, regime 3%, clip 10000 | 77.02% | 3.48% | 94.11% | 0.847 | 29/31 |
| Labeled boosted, regime 5%, clip 10000 | 79.29% | 4.90% | 92.10% | 0.852 | 30/31 |
| Labeled boosted, regime 3%, robust clip 5 | 72.08% | 4.68% | 91.73% | 0.807 | 28/31 |
| Labeled boosted, regime 2%, robust clip 5 | 68.53% | 3.83% | 92.81% | 0.788 | 28/31 |

The 3% balanced candidate emits 573 false alarms vs 11,557 for prior
commissioned mode (95.04% reduction in count, identical suffix sample size).
Its 9,155 true-positive windows vs 11,247 previously show the real recall
trade-off. The more aggressive 5% setting is reported as an exploratory
operating point, not a statistically established safe threshold. At 3%,
outer-fold FARs were 0.32%, 8.90%, 1.51%, 3.14%; valve1_1 alone had 41.27%.
Per-run macro FAR was 3.38%, not evidence of uniform control.

## Regimes rather than a single normal operating point

The new CPU-based OperatingRegimeGate is optional (industrial extra).
It robust-scales healthy features and fits KMeans operating-mode proxies.
A learned nearest-neighbor distance (healthy-only) or a supervised
boosted/ExtraTrees scorer is calibrated against separate healthy sessions.
Thresholds can be conditioned on the nearest cluster; sparse regimes use
the pooled threshold and expose a fallback flag. The cluster assignment
does not establish that the mode is physically understood or healthy.
Invalid rows must not be interpreted as all-clear.

RegimeFeatures uses globally scaled observations and a separate, certified
session anchor; its basic 48 features and expanded 120 features capture
absolute/relative levels, variations and causal multi-scale changes. There
is no future target in any alarm feature. Training samples use every fourth
window; calibration and evaluation score every window. The optional
classifier uses labeled fault examples, unlike the healthy-only mode.

Unclipped (clip 10000) clustering was dominated by extreme scaled values:
only one cluster per outer fold had at least 200 calibration rows. The
better balanced clip-5 default spreads support across regimes, at the cost
of inferior aggregate recall/FAR in this benchmark. Both variants are
retained and evaluated transparently. Clipping is for assignment only, not
fault scoring. The best balanced score was largely achieved by supervised
fault learning and cross-session threshold calibration, not proof that
cluster-specific thresholds alone caused the improvement.

## Entire fault family held out

All runs of a test family are absent from both fit and threshold calibration.
The remaining runs are split 75/25 for fit/calibration, stratified by family.

| Method | Recall | FAR | F1 | Runs with hit |
|---|---:|---:|---:|---:|
| Healthy-only kNN pooled 3% | 40.85% | 41.17% | 0.413 | 13/31 |
| Boosted regime 3%, clip 10000 | 74.95% | 17.86% | 0.751 | 30/31 |
| Boosted regime 3%, clip 5 | 73.41% | 16.32% | 0.749 | 30/31 |

This test fails the 5% goal. In the clip-10000 variant individual held-out
family FARs are 36.01% (other), 6.09% (valve1), 0% (valve2).
Do not claim unseen-family generalization. New external healthy operating
regimes and fault data are required for an industrial release.

## Protocol and limitations

Uses the pinned SKAB revision and hashes from INDUSTRIAL_REPORT.md. Only
31 runs have a known healthy initial 192 samples. One run (other_2) is
excluded from this commissioning scenario, never silently marked healthy.
Normal reference scaling uses only the first 5,643 rows of the separate
anomaly-free recording. For the grouped protocol, four seeded outer folds
use whole sessions; one other fold supplies calibration sessions and the
remaining two supply training sessions. No fit or threshold calibration uses
the tested suffix or its labels. Three valve2 runs cannot populate all four
folds; one split lacks that family. The same fault families can occur in
training and test. Labels are used to simulate healthy-prefix certification
and to identify verified normals in calibration. The supervised model
learns labeled anomalies only in training sessions. No automatic
recalibration on unverified data.

This is exploratory development on an already examined dataset; comparisons
among methods and alarm rates are not pristine prospective model selection.
Overlapping windows violate independent-sample assumptions, and an empirical
FAR below 5% is not a guarantee under shift. No inference of early fault
prediction, no safety certification, no Apple GPU latency claims for the
CPU scorer. Counts of runs with a hit within 60 samples are measured after
the labeled onset; repeated alarms and false alarms can inflate event hits.

## Reproduce

    python -m pip install -e '.[test,industrial]'
    python -m benchmarks.download_skab --data /tmp/skab-data
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmarks.industrial_regimes --data /tmp/skab-data

The JSON contains each fold's exact file names, thresholds, calibration
regime counts, fallback status, per-run confusion counts and summary. The
new test module covers causal feature extraction, two-regime calibration,
invalid data, pooled fallback, refit invalidation and supervised scoring.
Run on Linux CPU with MLX 0.33.0, scikit-learn 1.8.0, Python 3.12.16.

Final CPU regression run: 86 passed, 2 Metal tests skipped and 38 previously
identified Metal-dependent cases explicitly deselected. The 40 Metal cases
still require Apple Silicon validation. Five new regime tests passed.
