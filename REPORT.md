# MLX Abstain 0.4.0 · M4 evaluation

Apple M4 GPU, 16 GiB, MLX 0.32.5. [Instructions](README.md) · [Frozen source, data and calibration](results/manifest.sha256)

## Interval comparison

This exploratory analysis was added after the v0.4.0 release. It reuses the [original protocol](#multistep-protocol) and the frozen model predictions for each comparison. Every method sees the same evaluation targets. All origins count, including abstentions. In the 16-step thermal MLP16 run the gate accepted 329/332 origins. Restricting the calibrated bands to those origins changes marginal coverage from 94.65% to 95.44%. The full-sample comparison avoids rewarding rejection.

![Coverage and full width by method on MLP16 thermal data](results/thermal_coverage.png)

### Four ways to construct a 95% interval

- **IID** applies 1.959964 times the historical one-step scale to every step at an origin.
- **Gaussian** uses 1.959964 times the calibration RMSE for each step separately, assuming errors centered on zero.
- **Split** uses the absolute calibration error at rank `ceil(0.95 × (n + 1))` per step.
- **mlx-abstain** uses the same rank on absolute errors divided by the past-only scale at each calibration origin. At inference it multiplies the quantile by the current scale.

For absolute error `e` and half-width `w`, the 95% interval score is `2w + 40 × max(e − w, 0)`. We average over forecast origins and steps. A lower score means a better balance between narrow intervals and the size of misses. Scores are in °C for thermal data and simulation units for nonlinear paths. Compare scores within a row. The last column is `100 × (1 − mlx-abstain / Split)` before rounding.

| Sample | Model | Steps | Origins | IID | Gaussian | Split | mlx-abstain | Reduction vs Split |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| M4 | ARX | 4 | 335 | 5.3051 | 5.0091 | 5.1083 | 4.6795 | +8.40% |
| M4 | ARX | 8 | 334 | 9.0312 | 7.2644 | 7.4993 | 7.0157 | +6.45% |
| M4 | ARX | 16 | 332 | 17.9220 | 12.0963 | 12.2416 | 11.7773 | +3.79% |
| M4 | MLP16 | 4 | 335 | 13.4103 | 8.0062 | 8.0061 | 7.4153 | +7.38% |
| M4 | MLP16 | 8 | 334 | 25.2028 | 10.9166 | 10.8635 | 9.9277 | +8.61% |
| M4 | MLP16 | 16 | 332 | 55.7384 | 16.9984 | 16.7582 | 15.2131 | +9.22% |
| nonlinear | ARX | 4 | 2000 | 4.2397 | 2.4764 | 2.4697 | 2.4638 | +0.24% |
| nonlinear | ARX | 8 | 2000 | 10.7675 | 4.1103 | 4.0738 | 4.0828 | -0.22% |
| nonlinear | ARX | 16 | 2000 | 22.3700 | 5.3437 | 5.3177 | 5.3827 | -1.22% |
| nonlinear | MLP16 | 4 | 2000 | 3.7391 | 2.2726 | 2.2708 | 2.2744 | -0.16% |
| nonlinear | MLP16 | 8 | 2000 | 11.0227 | 4.0794 | 4.0174 | 4.0321 | -0.37% |
| nonlinear | MLP16 | 16 | 2000 | 24.3534 | 5.4314 | 5.3783 | 5.4130 | -0.64% |

![Paired interval score reductions by model, sample and horizon](results/interval_scores.png)

Thermal scores improved in 6/6 comparisons (mean reduction 7.31%). Synthetic scores improved in 1/6 (mean reduction −0.40%). The averages weight each model and horizon equally. Scores and coverage can move in different directions. At 16 steps on thermal ARX, coverage dropped from 93.81% to 93.20% while the mean full width fell from 6.05 °C to 4.59 °C.

The thermal windows overlap and the synthetic paths are reused across horizons. These comparisons are descriptive. No significance test, independent blind validation or head-to-head comparison with SPCI or AcMCP was performed.

### Reproduce this analysis

From the current checkout on Apple Silicon, install the benchmark dependencies with `python -m pip install -e '.[benchmark]'`. Run `python -m benchmarks.interval_comparison` to recreate the [48 rows](results/interval_comparison.csv). The script checks the original manifest, model predictions, archived coverage, mean widths and acceptance counts. Per-step columns beyond each forecast horizon are empty. Only the gated method supplies an acceptance count.

Run `python -m benchmarks.evidence_plots` to redraw the three figures from saved CSVs. The latency plot uses the [original 24 measurements](results/multistep_latency.csv). For each configuration we alternate execution order, discard 20 warm-up pairs and synchronize each timed call for 500 pairs. The denominator is model-only inference on the latest feature row. The numerator includes the history-based gate and both interval types. This comparison excludes training and calibration.

![Apple M4 synchronized median latency ratios](results/metal_multistep.png)

## Multistep protocol

For H=4, 8 and 16, ARX and MLP16 output H future values directly from current features. The nonlinear residual branch uses 16 tanh units with 300 Adam updates. No future exogenous inputs are supplied. For each completed historical origin only the one-step error enters the diagnostics. All steps share the origin decision. Scale pools history MSE using an effective sample size from AR(1) correlation and the training MSE with weight 32. The confidence level is 95%.

For each step h, compute the finite-sample rank ceil((n+1)×0.95) across absolute calibration errors divided by the historical scale. Simultaneous calibration ranks the maximum of these normalized errors divided by the horizon-specific training RMSE relative to the first step. Rescale per horizon and take the maximum with marginal half-widths. Joint coverage counts windows containing every target. Marginal coverage averages individual points. Rates under conditional columns restrict to accepted origins. The IID column applies the same one-step scale at every horizon as an intentionally naive reference. Width columns report full widths. Error and width units on M4 are °C.

Two continuous historical identification blocks contain 1,982 and 1,407 one-second samples. S01 samples 0–799 train the model. The remainder calibrates it. S02 supplies evaluation windows with 64 historical steps and stride four. The sessions have been examined before. No blind data were opened. Marginal coverage in S02 is below nominal in each setting. The joint minimum is 94.28%. The linear model has lower thermal MAE and narrower intervals in every configuration. The overlapping windows preclude independent-sample confidence statements.

Synthetic multistep runs use separate seeds 41501/41502/41503 for 48 training paths, 2,000 calibration and 2,000 evaluation paths. Each path has 145 samples. At each step the random drive refreshes with probability 0.08. Dynamics follow 0.73x + 0.6 tanh(2u) + 0.16xu plus Gaussian noise of SD 0.075. The evaluation origin follows 128 historical one-step outcomes. The same paths are reused across horizons. Joint rates range from 95.05% to 95.80%.

## Sensitivity and specificity

Paired harmonic comparisons replay v0.3 sensitive rules with identical weights, thresholds and points. The new profile estimates within-quarter AR dependence, clips it to ±0.95 and subtracts a/(1+a²) times the two adjacent centered residuals. The endpoints have one neighbor. The standardized peak threshold is 4.10. All neighbors lie within completed history. The quarter-level contrast threshold decreases from 3.75 to 3.27. Development controls used seed 112302. Ten seed groups 104001–104010 give 1,000 windows per intensity and background. The same noise is used at different intensities. Shifts begin in the last quarter. Spike sign and position are randomized, with amplitudes in units of generating noise SD. Under AR noise clean rejections rose from 8 to 17 per 1,000. These rates are measured at different false-alarm levels. The new detector rejects 902/1,000 AR 3σ spikes and attributes 900 correctly. Only 455/1,000 AR 1σ shifts receive the correct reason. Sensitivity in white noise remains low.

CausalGate and MultiStepGate add the largest opposite-sign adjacent residual difference divided by a local standard deviation with a four-sample training prior and a square-root-two adjustment. Its cutoff is the larger of 3.75 and the calibration-history 99.5th percentile. The paired prior rule disables this check. Single-step perturbations are artificial additions to a measured state in both features and observed history. Their units are the individual model training RMSE. The random sweep uses seed 942010. Native sensor anomalies are unlabeled. One-step nonlinear training, calibration and evaluation seeds are 93301, 93302 and 93305. The one-step and multistep simulations have different drive schedules.

## Design

The physical model is the steady forced response of $\tau y'+y=A\sin(\omega t+\phi)$, with $\omega=2\pi/32$, independent uniform $\tau$ in [1,10], $A$ in [0.5,2] and phase in [−π,π]. Initial state follows the steady response. The experiment excludes startup transients. For standard normal innovations, $e_t=\rho e_{t-1}+\sqrt{1-\rho^2}\epsilon_t$ starts at unit variance. The noise SD equals 3% of the clean cycle RMS in the main experiment.

The known period is a strong prior. A fixed sine/cosine design fits two coefficients by least squares over the observed 256 samples and forecasts eight latent values. No shared training weights are learned. The gate sees the prefix and model outputs only. Held-out latent values, clean RMS and true noise parameters enter scoring only. The runner checks point predictions against the ungated model to absolute tolerance 2e−6 with NumPy's default relative tolerance.

| Partition | Seeds | Purpose |
| --- | --- | --- |
| Development | 999–1003 | 100 trajectories each for white, AR, shift, AR null and white null |
| Calibration | 3021, 3022 | 600 white plus 600 AR trajectories |
| Final | 17001, 27001, 37001, 47001, 57001 | Paired white and AR conditions per seed, independent controls at offsets 2, 3 and 4 |
| Stress | 70000 + 10i + j, 80100–80104 | Separate grid cells and additional checks |

For residuals $r$ the local scale is $s_0=\mathrm{RMS}(r)\sqrt{2/256}$. Residual autocorrelations are centered lag products divided by the full centered sum of squares. The balanced variance factor is $F=\max(1,1+2\sum_{k=1}^{6}(1-k/7)\hat\rho_k)$. Effective count is $256/F$ for valid residuals. The fast path substitutes a bounded AR(1) ratio $(1+\hat\rho_1)/(1-\hat\rho_1)$ floored at one. These long-run variance approximations describe averages and can misestimate uncertainty at the forcing frequency.

For eight equal cycle estimates $b_j$ the leave-one-cycle standard error is $s_J=\sqrt{\sum_j(b_j-\bar b)^2/[8(8-1)]}$ per horizon. Balanced uses $s=\max(s_0\sqrt F,s_J)$. Robust adds the maximum with a bias-adjusted SD of 128 resampled cycle means. The independent moving-block routine has a separate timing. Adjacent cycles can be dependent.

Calibration ranks $|y_h-\hat y_h|/s_h$ across trajectories at $\lceil1201p\rceil$. For simultaneous bands the score is the largest standardized error over all eight horizons. For noisy future observations a separate calibration uses $\sqrt{s_h^2+\mathrm{RMS}(r)^2}$. The split conformal interpretation relies on exchangeability across trajectories. Fixed mixture counts and conditioning on a noise group, gate acceptance or distribution shift do not imply exact conditional coverage.




## Verification

114 tests passed. Decision parity includes 14,002 multistep comparisons. Counts across settings include repeated windows. Metal timings alternate the two paths over 500 calls after 20 warm-ups. Baseline uses current features only. The protected path recomputes model outputs on the history and emits device arrays. Overhead is the ratio of p50 whole-batch times. The worst multistep ratio is 1.39×. Individual latency tails can be higher. The unmodified performance harness in latency.csv benchmarks the legacy standard API. Matched and multistep tables contain the new paths. Values in CSV files are authoritative.

## Multistep

| dataset | model | horizon | n | accepted | mae | mae_last | iid | marginal | joint | joint_hits | conditional_marginal | conditional_joint | mean_width | joint_width | mismatch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M4 | ARX | 4 | 335 | 334 | 0.491303 | 0.59309 | 0.879104 | 0.942537 | 0.961194 | 322 | 0.942365 | 0.961078 | 2.52643 | 4.24642 | 0 |
| M4 | ARX | 8 | 334 | 333 | 0.651515 | 0.955712 | 0.814371 | 0.931138 | 0.95509 | 319 | 0.931306 | 0.954955 | 2.97314 | 6.13849 | 0 |
| M4 | ARX | 16 | 332 | 331 | 0.965893 | 1.55907 | 0.706514 | 0.932041 | 0.942771 | 313 | 0.932402 | 0.942598 | 4.59048 | 9.76451 | 0 |
| M4 | MLP16 | 4 | 335 | 316 | 1.09511 | 1.42768 | 0.743284 | 0.947015 | 0.949254 | 318 | 0.954114 | 0.955696 | 5.33487 | 6.62602 | 0 |
| M4 | MLP16 | 8 | 334 | 331 | 1.47548 | 2.06917 | 0.625749 | 0.947979 | 0.949102 | 317 | 0.956571 | 0.957704 | 7.02881 | 9.32574 | 0 |
| M4 | MLP16 | 16 | 332 | 329 | 2.28441 | 3.42645 | 0.462538 | 0.946536 | 0.945783 | 314 | 0.954407 | 0.954407 | 9.89 | 14.1264 | 0 |
| nonlinear | ARX | 4 | 2000 | 1956 | 0.267798 | 0.425261 | 0.723125 | 0.9565 | 0.9545 | 1909 | 0.955649 | 0.953476 | 1.71841 | 2.15212 | 0 |
| nonlinear | ARX | 8 | 2000 | 1956 | 0.469765 | 0.807907 | 0.519125 | 0.953313 | 0.9505 | 1901 | 0.952774 | 0.949898 | 3.0353 | 3.96673 | 0 |
| nonlinear | ARX | 16 | 2000 | 1959 | 0.790955 | 1.29609 | 0.338344 | 0.951 | 0.9505 | 1901 | 0.950772 | 0.949974 | 4.40307 | 6.21027 | 0 |
| nonlinear | MLP16 | 4 | 2000 | 1988 | 0.173014 | 0.308987 | 0.716375 | 0.95775 | 0.958 | 1916 | 0.957746 | 0.957746 | 1.48928 | 1.85589 | 0 |
| nonlinear | MLP16 | 8 | 2000 | 1981 | 0.380665 | 0.741239 | 0.459313 | 0.956625 | 0.955 | 1910 | 0.956272 | 0.954568 | 2.92767 | 3.75787 | 0 |
| nonlinear | MLP16 | 16 | 2000 | 1988 | 0.730738 | 1.27564 | 0.259375 | 0.953969 | 0.9525 | 1905 | 0.953754 | 0.952213 | 4.41083 | 6.20056 | 0 |

## Multistep Latency

| dataset | model | batch | base | gate | p95 | p99 | ratio | horizon |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M4 | ARX | 1 | 0.248125 | 0.331208 | 0.470311 | 0.773964 | 1.33484 | 4 |
| M4 | ARX | 32 | 0.204125 | 0.261833 | 0.330568 | 1.9832 | 1.28271 | 4 |
| M4 | ARX | 1 | 0.198354 | 0.257688 | 0.324673 | 1.83405 | 1.29913 | 8 |
| M4 | ARX | 32 | 0.211646 | 0.270375 | 0.361979 | 1.8566 | 1.27749 | 8 |
| M4 | ARX | 1 | 0.215729 | 0.284771 | 0.328968 | 0.443021 | 1.32004 | 16 |
| M4 | ARX | 32 | 0.20025 | 0.259938 | 0.301012 | 0.693492 | 1.29806 | 16 |
| M4 | MLP16 | 1 | 0.230083 | 0.27625 | 0.407173 | 1.85741 | 1.20065 | 4 |
| M4 | MLP16 | 32 | 0.239833 | 0.274 | 0.339811 | 1.86927 | 1.14246 | 4 |
| M4 | MLP16 | 1 | 0.241458 | 0.287729 | 0.304564 | 0.374827 | 1.19163 | 8 |
| M4 | MLP16 | 32 | 0.255854 | 0.29475 | 0.32314 | 1.75079 | 1.15202 | 8 |
| M4 | MLP16 | 1 | 0.231666 | 0.281229 | 0.380137 | 1.85505 | 1.21394 | 16 |
| M4 | MLP16 | 32 | 0.252979 | 0.292146 | 0.363343 | 0.893532 | 1.15482 | 16 |
| nonlinear | ARX | 1 | 0.200229 | 0.266916 | 0.317506 | 1.8574 | 1.33305 | 4 |
| nonlinear | ARX | 32 | 0.207125 | 0.281521 | 0.378421 | 1.99825 | 1.35918 | 4 |
| nonlinear | ARX | 1 | 0.197688 | 0.270124 | 0.363696 | 1.84075 | 1.36642 | 8 |
| nonlinear | ARX | 32 | 0.206145 | 0.284167 | 0.38361 | 1.71046 | 1.37848 | 8 |
| nonlinear | ARX | 1 | 0.202375 | 0.271875 | 0.339986 | 1.93903 | 1.34342 | 16 |
| nonlinear | ARX | 32 | 0.214208 | 0.297667 | 0.316125 | 0.4092 | 1.38962 | 16 |
| nonlinear | MLP16 | 1 | 0.226334 | 0.287104 | 0.323427 | 1.8576 | 1.2685 | 4 |
| nonlinear | MLP16 | 32 | 0.253062 | 0.315187 | 0.400147 | 1.88143 | 1.24549 | 4 |
| nonlinear | MLP16 | 1 | 0.2365 | 0.300459 | 0.58591 | 2.12353 | 1.27044 | 8 |
| nonlinear | MLP16 | 32 | 0.249354 | 0.31175 | 0.402388 | 2.08433 | 1.25023 | 8 |
| nonlinear | MLP16 | 1 | 0.223979 | 0.285583 | 0.326656 | 1.72223 | 1.27504 | 16 |
| nonlinear | MLP16 | 32 | 0.25275 | 0.322604 | 0.403253 | 1.92166 | 1.27637 | 16 |

## Horizons

| dataset | model | horizon | step | coverage | width | mae |
| --- | --- | --- | --- | --- | --- | --- |
| M4 | ARX | 4 | 1 | 0.970149 | 2.29734 | 0.338254 |
| M4 | ARX | 4 | 2 | 0.943284 | 2.56978 | 0.458702 |
| M4 | ARX | 4 | 3 | 0.910448 | 2.3466 | 0.575166 |
| M4 | ARX | 4 | 4 | 0.946269 | 2.89198 | 0.59309 |
| M4 | ARX | 8 | 1 | 0.973054 | 2.42836 | 0.337734 |
| M4 | ARX | 8 | 2 | 0.943114 | 2.57395 | 0.458549 |
| M4 | ARX | 8 | 3 | 0.91018 | 2.36032 | 0.576305 |
| M4 | ARX | 8 | 4 | 0.949102 | 2.97134 | 0.594541 |
| M4 | ARX | 8 | 5 | 0.92515 | 2.85327 | 0.656151 |
| M4 | ARX | 8 | 6 | 0.889222 | 2.86011 | 0.759467 |
| M4 | ARX | 8 | 7 | 0.916168 | 3.55531 | 0.873659 |
| M4 | ARX | 8 | 8 | 0.943114 | 4.18249 | 0.955712 |
| M4 | ARX | 16 | 1 | 0.972892 | 2.42785 | 0.337902 |
| M4 | ARX | 16 | 2 | 0.942771 | 2.57313 | 0.457335 |
| M4 | ARX | 16 | 3 | 0.909639 | 2.35267 | 0.578137 |
| M4 | ARX | 16 | 4 | 0.948795 | 2.97668 | 0.594682 |
| M4 | ARX | 16 | 5 | 0.924699 | 2.84013 | 0.655806 |
| M4 | ARX | 16 | 6 | 0.891566 | 2.85529 | 0.760496 |
| M4 | ARX | 16 | 7 | 0.915663 | 3.55939 | 0.878569 |
| M4 | ARX | 16 | 8 | 0.942771 | 4.17605 | 0.95914 |
| M4 | ARX | 16 | 9 | 0.924699 | 4.06859 | 0.990439 |
| M4 | ARX | 16 | 10 | 0.903614 | 4.18508 | 1.03398 |
| M4 | ARX | 16 | 11 | 0.906627 | 4.60473 | 1.17772 |
| M4 | ARX | 16 | 12 | 0.945783 | 6.22977 | 1.23977 |
| M4 | ARX | 16 | 13 | 0.945783 | 6.90962 | 1.3107 |
| M4 | ARX | 16 | 14 | 0.942771 | 7.19189 | 1.4258 |
| M4 | ARX | 16 | 15 | 0.945783 | 8.02659 | 1.49475 |
| M4 | ARX | 16 | 16 | 0.948795 | 8.47027 | 1.55907 |
| M4 | MLP16 | 4 | 1 | 0.958209 | 3.36463 | 0.649584 |
| M4 | MLP16 | 4 | 2 | 0.946269 | 5.00421 | 1.00188 |
| M4 | MLP16 | 4 | 3 | 0.940299 | 5.9368 | 1.30131 |
| M4 | MLP16 | 4 | 4 | 0.943284 | 7.03385 | 1.42768 |
| M4 | MLP16 | 8 | 1 | 0.958084 | 3.27775 | 0.633821 |
| M4 | MLP16 | 8 | 2 | 0.946108 | 4.63617 | 0.931212 |
| M4 | MLP16 | 8 | 3 | 0.943114 | 5.69956 | 1.23448 |
| M4 | MLP16 | 8 | 4 | 0.943114 | 6.76489 | 1.40638 |
| M4 | MLP16 | 8 | 5 | 0.95509 | 8.66003 | 1.65716 |
| M4 | MLP16 | 8 | 6 | 0.943114 | 8.38503 | 1.83008 |
| M4 | MLP16 | 8 | 7 | 0.94012 | 9.10212 | 2.04156 |
| M4 | MLP16 | 8 | 8 | 0.95509 | 9.70493 | 2.06917 |
| M4 | MLP16 | 16 | 1 | 0.966867 | 3.02774 | 0.559366 |
| M4 | MLP16 | 16 | 2 | 0.942771 | 4.2975 | 0.899741 |
| M4 | MLP16 | 16 | 3 | 0.930723 | 5.20918 | 1.22076 |
| M4 | MLP16 | 16 | 4 | 0.939759 | 6.57424 | 1.42986 |
| M4 | MLP16 | 16 | 5 | 0.954819 | 8.10564 | 1.68972 |
| M4 | MLP16 | 16 | 6 | 0.945783 | 8.81924 | 1.93667 |
| M4 | MLP16 | 16 | 7 | 0.942771 | 9.02431 | 2.12483 |
| M4 | MLP16 | 16 | 8 | 0.948795 | 8.83148 | 2.13397 |
| M4 | MLP16 | 16 | 9 | 0.942771 | 9.66435 | 2.38549 |
| M4 | MLP16 | 16 | 10 | 0.945783 | 11.4184 | 2.72535 |
| M4 | MLP16 | 16 | 11 | 0.951807 | 12.6702 | 2.98389 |
| M4 | MLP16 | 16 | 12 | 0.951807 | 13.6029 | 3.09137 |
| M4 | MLP16 | 16 | 13 | 0.945783 | 13.7939 | 3.186 |
| M4 | MLP16 | 16 | 14 | 0.942771 | 14.4516 | 3.31241 |
| M4 | MLP16 | 16 | 15 | 0.945783 | 14.5818 | 3.44466 |
| M4 | MLP16 | 16 | 16 | 0.945783 | 14.1675 | 3.42645 |
| nonlinear | ARX | 4 | 1 | 0.9575 | 0.602665 | 0.113397 |
| nonlinear | ARX | 4 | 2 | 0.9595 | 1.29953 | 0.213652 |
| nonlinear | ARX | 4 | 3 | 0.956 | 2.12672 | 0.318882 |
| nonlinear | ARX | 4 | 4 | 0.953 | 2.84474 | 0.425261 |
| nonlinear | ARX | 8 | 1 | 0.956 | 0.600651 | 0.113264 |
| nonlinear | ARX | 8 | 2 | 0.96 | 1.30879 | 0.213505 |
| nonlinear | ARX | 8 | 3 | 0.956 | 2.12851 | 0.318698 |
| nonlinear | ARX | 8 | 4 | 0.953 | 2.85512 | 0.425023 |
| nonlinear | ARX | 8 | 5 | 0.9535 | 3.68495 | 0.527417 |
| nonlinear | ARX | 8 | 6 | 0.948 | 4.07519 | 0.630992 |
| nonlinear | ARX | 8 | 7 | 0.949 | 4.56339 | 0.721318 |
| nonlinear | ARX | 8 | 8 | 0.951 | 5.06578 | 0.807907 |
| nonlinear | ARX | 16 | 1 | 0.9555 | 0.602554 | 0.113432 |
| nonlinear | ARX | 16 | 2 | 0.9605 | 1.31302 | 0.213813 |
| nonlinear | ARX | 16 | 3 | 0.9565 | 2.13963 | 0.319005 |
| nonlinear | ARX | 16 | 4 | 0.9525 | 2.85218 | 0.425426 |
| nonlinear | ARX | 16 | 5 | 0.953 | 3.6748 | 0.52784 |
| nonlinear | ARX | 16 | 6 | 0.9485 | 4.0912 | 0.631712 |
| nonlinear | ARX | 16 | 7 | 0.949 | 4.56717 | 0.722107 |
| nonlinear | ARX | 16 | 8 | 0.9525 | 5.09136 | 0.808976 |
| nonlinear | ARX | 16 | 9 | 0.9475 | 5.32506 | 0.889949 |
| nonlinear | ARX | 16 | 10 | 0.9565 | 5.72206 | 0.959779 |
| nonlinear | ARX | 16 | 11 | 0.951 | 5.72464 | 1.02872 |
| nonlinear | ARX | 16 | 12 | 0.9545 | 5.85944 | 1.09388 |
| nonlinear | ARX | 16 | 13 | 0.952 | 5.8952 | 1.15562 |
| nonlinear | ARX | 16 | 14 | 0.945 | 5.86606 | 1.21109 |
| nonlinear | ARX | 16 | 15 | 0.942 | 5.86283 | 1.25785 |
| nonlinear | ARX | 16 | 16 | 0.9395 | 5.86194 | 1.29609 |
| nonlinear | MLP16 | 4 | 1 | 0.958 | 0.304237 | 0.0605661 |
| nonlinear | MLP16 | 4 | 2 | 0.9585 | 0.878781 | 0.117565 |
| nonlinear | MLP16 | 4 | 3 | 0.9595 | 1.99029 | 0.204937 |
| nonlinear | MLP16 | 4 | 4 | 0.955 | 2.7838 | 0.308987 |
| nonlinear | MLP16 | 8 | 1 | 0.956 | 0.305963 | 0.0613675 |
| nonlinear | MLP16 | 8 | 2 | 0.9585 | 0.873307 | 0.120355 |
| nonlinear | MLP16 | 8 | 3 | 0.961 | 2.02143 | 0.208589 |
| nonlinear | MLP16 | 8 | 4 | 0.9555 | 2.79428 | 0.3114 |
| nonlinear | MLP16 | 8 | 5 | 0.9565 | 3.60327 | 0.423493 |
| nonlinear | MLP16 | 8 | 6 | 0.9535 | 4.10184 | 0.536471 |
| nonlinear | MLP16 | 8 | 7 | 0.953 | 4.59813 | 0.642405 |
| nonlinear | MLP16 | 8 | 8 | 0.959 | 5.12318 | 0.741239 |
| nonlinear | MLP16 | 16 | 1 | 0.955 | 0.306366 | 0.0616144 |
| nonlinear | MLP16 | 16 | 2 | 0.9595 | 0.871779 | 0.123438 |
| nonlinear | MLP16 | 16 | 3 | 0.9595 | 1.97716 | 0.210597 |
| nonlinear | MLP16 | 16 | 4 | 0.955 | 2.79828 | 0.314624 |
| nonlinear | MLP16 | 16 | 5 | 0.955 | 3.58481 | 0.426622 |
| nonlinear | MLP16 | 16 | 6 | 0.953 | 4.09328 | 0.541204 |
| nonlinear | MLP16 | 16 | 7 | 0.951 | 4.58272 | 0.647238 |
| nonlinear | MLP16 | 16 | 8 | 0.9565 | 5.06782 | 0.746178 |
| nonlinear | MLP16 | 16 | 9 | 0.9595 | 5.52306 | 0.836035 |
| nonlinear | MLP16 | 16 | 10 | 0.9565 | 5.7264 | 0.914174 |
| nonlinear | MLP16 | 16 | 11 | 0.9555 | 5.89942 | 0.990378 |
| nonlinear | MLP16 | 16 | 12 | 0.9515 | 5.88878 | 1.06058 |
| nonlinear | MLP16 | 16 | 13 | 0.9535 | 6.03316 | 1.12599 |
| nonlinear | MLP16 | 16 | 14 | 0.949 | 6.01078 | 1.1839 |
| nonlinear | MLP16 | 16 | 15 | 0.951 | 6.14713 | 1.2336 |
| nonlinear | MLP16 | 16 | 16 | 0.9425 | 6.0623 | 1.27564 |

## Weak

| kind | size | background | n | old_reject | new_reject | old_reason | new_reason | mismatch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clean | 0 | white | 1000 | 6 | 12 | 994 | 988 | 0 |
| spike | 2 | white | 1000 | 11 | 24 | 11 | 21 | 0 |
| spike | 3 | white | 1000 | 85 | 106 | 85 | 104 | 0 |
| spike | 4 | white | 1000 | 345 | 393 | 345 | 392 | 0 |
| spike | 5 | white | 1000 | 707 | 768 | 705 | 765 | 0 |
| spike | 6 | white | 1000 | 941 | 954 | 932 | 945 | 0 |
| spike | 8 | white | 1000 | 999 | 999 | 953 | 953 | 0 |
| hetero | 1.25 | white | 1000 | 50 | 60 | 29 | 29 | 0 |
| hetero | 1.5 | white | 1000 | 353 | 367 | 324 | 324 | 0 |
| hetero | 2 | white | 1000 | 980 | 984 | 976 | 976 | 0 |
| hetero | 2.5 | white | 1000 | 1000 | 1000 | 1000 | 1000 | 0 |
| hetero | 3 | white | 1000 | 1000 | 1000 | 1000 | 1000 | 0 |
| shift | 0.25 | white | 1000 | 33 | 72 | 27 | 60 | 0 |
| shift | 0.5 | white | 1000 | 370 | 557 | 366 | 546 | 0 |
| shift | 1 | white | 1000 | 1000 | 1000 | 995 | 989 | 0 |
| shift | 1.5 | white | 1000 | 1000 | 1000 | 996 | 994 | 0 |
| shift | 2 | white | 1000 | 1000 | 1000 | 999 | 999 | 0 |
| clean | 0 | ar | 1000 | 8 | 17 | 992 | 983 | 0 |
| spike | 2 | ar | 1000 | 17 | 310 | 10 | 305 | 0 |
| spike | 3 | ar | 1000 | 108 | 902 | 100 | 900 | 0 |
| spike | 4 | ar | 1000 | 430 | 999 | 413 | 984 | 0 |
| spike | 5 | ar | 1000 | 761 | 1000 | 659 | 899 | 0 |
| spike | 6 | ar | 1000 | 942 | 1000 | 736 | 794 | 0 |
| spike | 8 | ar | 1000 | 999 | 1000 | 808 | 809 | 0 |
| hetero | 1.25 | ar | 1000 | 28 | 52 | 9 | 9 | 0 |
| hetero | 1.5 | ar | 1000 | 294 | 327 | 261 | 259 | 0 |
| hetero | 2 | ar | 1000 | 972 | 972 | 945 | 921 | 0 |
| hetero | 2.5 | ar | 1000 | 1000 | 1000 | 957 | 928 | 0 |
| hetero | 3 | ar | 1000 | 1000 | 1000 | 947 | 912 | 0 |
| shift | 0.25 | ar | 1000 | 16 | 30 | 12 | 24 | 0 |
| shift | 0.5 | ar | 1000 | 45 | 90 | 40 | 84 | 0 |
| shift | 1 | ar | 1000 | 328 | 462 | 325 | 455 | 0 |
| shift | 1.5 | ar | 1000 | 749 | 852 | 749 | 841 | 0 |
| shift | 2 | ar | 1000 | 970 | 993 | 970 | 964 | 0 |

## Causal Faults

| dataset | model | location | sigma | n | old_reject | old_impulses | abstained | impulses | mismatch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M4 | ARX | fixed | 0 | 336 | 1 | 1 | 1 | 1 | 0 |
| M4 | ARX | fixed | 2 | 336 | 11 | 10 | 33 | 32 | 0 |
| M4 | ARX | fixed | 3 | 336 | 34 | 33 | 115 | 114 | 0 |
| M4 | ARX | fixed | 4 | 336 | 188 | 187 | 207 | 206 | 0 |
| M4 | ARX | fixed | 6 | 336 | 313 | 312 | 314 | 313 | 0 |
| M4 | ARX | fixed | 8 | 336 | 333 | 332 | 333 | 332 | 0 |
| M4 | ARX | random | 0 | 336 | 1 | 1 | 1 | 1 | 0 |
| M4 | ARX | random | 2 | 336 | 6 | 6 | 25 | 25 | 0 |
| M4 | ARX | random | 3 | 336 | 25 | 25 | 108 | 108 | 0 |
| M4 | ARX | random | 4 | 336 | 168 | 167 | 196 | 195 | 0 |
| M4 | ARX | random | 6 | 336 | 312 | 312 | 312 | 312 | 0 |
| M4 | ARX | random | 8 | 336 | 331 | 331 | 331 | 331 | 0 |
| M4 | MLP16 | fixed | 0 | 336 | 3 | 1 | 3 | 1 | 0 |
| M4 | MLP16 | fixed | 2 | 336 | 3 | 2 | 71 | 70 | 0 |
| M4 | MLP16 | fixed | 3 | 336 | 3 | 2 | 88 | 87 | 0 |
| M4 | MLP16 | fixed | 4 | 336 | 19 | 18 | 108 | 107 | 0 |
| M4 | MLP16 | fixed | 6 | 336 | 191 | 189 | 194 | 192 | 0 |
| M4 | MLP16 | fixed | 8 | 336 | 311 | 310 | 312 | 312 | 0 |
| M4 | MLP16 | random | 0 | 336 | 3 | 1 | 3 | 1 | 0 |
| M4 | MLP16 | random | 2 | 336 | 3 | 2 | 69 | 68 | 0 |
| M4 | MLP16 | random | 3 | 336 | 3 | 2 | 89 | 88 | 0 |
| M4 | MLP16 | random | 4 | 336 | 17 | 16 | 105 | 104 | 0 |
| M4 | MLP16 | random | 6 | 336 | 205 | 205 | 206 | 206 | 0 |
| M4 | MLP16 | random | 8 | 336 | 305 | 305 | 307 | 307 | 0 |
| nonlinear | ARX | fixed | 0 | 500 | 8 | 2 | 9 | 3 | 0 |
| nonlinear | ARX | fixed | 2 | 500 | 9 | 1 | 10 | 2 | 0 |
| nonlinear | ARX | fixed | 3 | 500 | 36 | 20 | 37 | 21 | 0 |
| nonlinear | ARX | fixed | 4 | 500 | 297 | 268 | 297 | 268 | 0 |
| nonlinear | ARX | fixed | 6 | 500 | 497 | 492 | 497 | 493 | 0 |
| nonlinear | ARX | fixed | 8 | 500 | 500 | 500 | 500 | 500 | 0 |
| nonlinear | ARX | random | 0 | 500 | 8 | 2 | 9 | 3 | 0 |
| nonlinear | ARX | random | 2 | 500 | 10 | 2 | 11 | 3 | 0 |
| nonlinear | ARX | random | 3 | 500 | 34 | 23 | 35 | 24 | 0 |
| nonlinear | ARX | random | 4 | 500 | 258 | 246 | 258 | 246 | 0 |
| nonlinear | ARX | random | 6 | 500 | 492 | 491 | 493 | 493 | 0 |
| nonlinear | ARX | random | 8 | 500 | 500 | 498 | 500 | 498 | 0 |
| nonlinear | MLP16 | fixed | 0 | 500 | 2 | 2 | 3 | 3 | 0 |
| nonlinear | MLP16 | fixed | 2 | 500 | 11 | 11 | 25 | 25 | 0 |
| nonlinear | MLP16 | fixed | 3 | 500 | 104 | 103 | 169 | 168 | 0 |
| nonlinear | MLP16 | fixed | 4 | 500 | 325 | 323 | 384 | 384 | 0 |
| nonlinear | MLP16 | fixed | 6 | 500 | 498 | 493 | 500 | 500 | 0 |
| nonlinear | MLP16 | fixed | 8 | 500 | 500 | 499 | 500 | 500 | 0 |
| nonlinear | MLP16 | random | 0 | 500 | 2 | 2 | 3 | 3 | 0 |
| nonlinear | MLP16 | random | 2 | 500 | 17 | 17 | 28 | 28 | 0 |
| nonlinear | MLP16 | random | 3 | 500 | 89 | 89 | 155 | 155 | 0 |
| nonlinear | MLP16 | random | 4 | 500 | 305 | 305 | 382 | 382 | 0 |
| nonlinear | MLP16 | random | 6 | 500 | 497 | 495 | 500 | 500 | 0 |
| nonlinear | MLP16 | random | 8 | 500 | 500 | 500 | 500 | 500 | 0 |

## Generalization

| dataset | model | n | accepted | mae | mae_accepted | iid | covered | covered_accepted | iid_width | width | rho | mismatch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M4 | ARX | 336 | 335 | 0.338235 | 0.338524 | 312 | 326 | 325 | 1.85455 | 2.30197 | -0.142809 | 0 |
| M4 | MLP16 | 336 | 333 | 0.706513 | 0.704837 | 322 | 327 | 325 | 3.24702 | 3.57112 | -0.0244847 | 0 |
| nonlinear | ARX | 500 | 491 | 0.213714 | 0.212732 | 383 | 467 | 459 | 0.610743 | 1.42388 | 0.555403 | 0 |
| nonlinear | MLP16 | 500 | 497 | 0.0622553 | 0.0623146 | 469 | 479 | 476 | 0.295754 | 0.314433 | -0.0153377 | 0 |

## Causal Latency

| dataset | model | batch | base | gate | p95 | p99 | ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M4 | ARX | 1 | 0.212792 | 0.24798 | 0.300658 | 0.720351 | 1.16536 |
| M4 | ARX | 32 | 0.206792 | 0.260979 | 0.309358 | 1.91937 | 1.26204 |
| M4 | MLP16 | 1 | 0.258833 | 0.278541 | 0.37064 | 1.75597 | 1.07614 |
| M4 | MLP16 | 32 | 0.243458 | 0.277208 | 0.312129 | 0.742421 | 1.13863 |
| nonlinear | ARX | 1 | 0.220875 | 0.294958 | 0.343248 | 1.8136 | 1.33541 |
| nonlinear | ARX | 32 | 0.198 | 0.316646 | 0.398954 | 0.702383 | 1.59922 |
| nonlinear | MLP16 | 1 | 0.259896 | 0.309104 | 0.421802 | 1.83224 | 1.18934 |
| nonlinear | MLP16 | 32 | 0.254542 | 0.359042 | 0.376377 | 0.458148 | 1.41054 |

## Matched

| batch | scenario | mode | p50 | p95 | p99 | peak_mb | overhead |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | white | control | 0.201667 | 0.342324 | 2.01617 | 9.6e-05 | 1 |
| 1 | white | fast | 0.283646 | 0.474456 | 0.726513 | 0.000164 | 1.40651 |
| 32 | white | control | 0.199875 | 0.217017 | 1.76727 | 0.001088 | 1 |
| 32 | white | fast | 0.282937 | 0.306813 | 0.466357 | 0.003296 | 1.41557 |
| 1 | spike | control | 0.201583 | 0.297491 | 1.96399 | 9.6e-05 | 1 |
| 1 | spike | fast | 0.262 | 0.340193 | 0.7166 | 0.000164 | 1.29971 |
| 32 | spike | control | 0.195395 | 0.245715 | 1.7086 | 0.001088 | 1 |
| 32 | spike | fast | 0.259542 | 0.327946 | 1.90607 | 0.003296 | 1.32829 |
| 1 | hetero | control | 0.199667 | 0.217134 | 0.698599 | 9.6e-05 | 1 |
| 1 | hetero | fast | 0.260667 | 0.337852 | 1.78946 | 0.000164 | 1.30551 |
| 32 | hetero | control | 0.190333 | 0.198763 | 1.78176 | 0.001088 | 1 |
| 32 | hetero | fast | 0.25425 | 0.264465 | 0.343969 | 0.003296 | 1.33582 |
| 1 | weak | control | 0.189459 | 0.214725 | 1.95607 | 9.6e-05 | 1 |
| 1 | weak | fast | 0.271104 | 0.28357 | 0.480572 | 0.000164 | 1.43094 |
| 32 | weak | control | 0.191812 | 0.213802 | 0.707661 | 0.001088 | 1 |
| 32 | weak | fast | 0.274875 | 0.310419 | 1.78373 | 0.003296 | 1.43304 |

## Metal Holdout

| case | n | accepted | mismatch | max_error | coverage | simultaneous |
| --- | --- | --- | --- | --- | --- | --- |
| white | 500 | 495 | 0 | 1.86265e-09 | 0.9525 | 0.954 |
| ar | 500 | 488 | 0 | 2.79397e-08 | 0.96325 | 0.956 |
| null_white | 50 | 0 | 0 | 7.45058e-08 |  |  |
| null_ar | 50 | 0 | 0 | 1.19209e-06 |  |  |
| shift | 50 | 0 | 0 | 1.72853e-05 |  |  |

## Metal Stress

| case | n | mismatch | accepted |
| --- | --- | --- | --- |
| ar_0_0.01 | 100 | 0 | 98 |
| ar_0_0.03 | 100 | 0 | 98 |
| ar_0_0.05 | 100 | 0 | 99 |
| ar_0_0.1 | 100 | 0 | 97 |
| ar_0_0.2 | 100 | 0 | 98 |
| ar_0.25_0.01 | 100 | 0 | 99 |
| ar_0.25_0.03 | 100 | 0 | 97 |
| ar_0.25_0.05 | 100 | 0 | 98 |
| ar_0.25_0.1 | 100 | 0 | 100 |
| ar_0.25_0.2 | 100 | 0 | 93 |
| ar_0.5_0.01 | 100 | 0 | 99 |
| ar_0.5_0.03 | 100 | 0 | 98 |
| ar_0.5_0.05 | 100 | 0 | 98 |
| ar_0.5_0.1 | 100 | 0 | 98 |
| ar_0.5_0.2 | 100 | 0 | 51 |
| ar_0.75_0.01 | 100 | 0 | 98 |
| ar_0.75_0.03 | 100 | 0 | 98 |
| ar_0.75_0.05 | 100 | 0 | 100 |
| ar_0.75_0.1 | 100 | 0 | 98 |
| ar_0.75_0.2 | 100 | 0 | 12 |
| ar_0.9_0.01 | 100 | 0 | 97 |
| ar_0.9_0.03 | 100 | 0 | 94 |
| ar_0.9_0.05 | 100 | 0 | 97 |
| ar_0.9_0.1 | 100 | 0 | 91 |
| ar_0.9_0.2 | 100 | 0 | 11 |
| ar_0.95_0.01 | 100 | 0 | 63 |
| ar_0.95_0.03 | 100 | 0 | 52 |
| ar_0.95_0.05 | 100 | 0 | 58 |
| ar_0.95_0.1 | 100 | 0 | 57 |
| ar_0.95_0.2 | 100 | 0 | 13 |
| walk | 100 | 0 | 0 |
| hetero | 100 | 0 | 0 |
| spike | 100 | 0 | 0 |
| missing | 100 | 0 | 0 |
| tiny | 100 | 0 | 0 |

## Extras

| case | n | accepted | missing_data | null_energy | regime_shift | impulsive_outliers | heteroscedasticity |
| --- | --- | --- | --- | --- | --- | --- | --- |
| walk | 100 | 0 | 0 | 100 | 0 | 0 | 0 |
| hetero | 100 | 0 | 0 | 0 | 0 | 0 | 100 |
| spike | 100 | 0 | 0 | 0 | 0 | 100 | 0 |
| missing | 100 | 0 | 100 | 0 | 0 | 0 | 0 |
| tiny | 100 | 0 | 0 | 100 | 0 | 0 | 0 |

## Null Controls

| scenario | n | accepted | rejected | upper95 | change_detected | null_energy |
| --- | --- | --- | --- | --- | --- | --- |
| null_white | 50 | 0 | 50 | 0.0581551 | 0 | 50 |
| null_ar | 50 | 0 | 50 | 0.0581551 | 0 | 50 |
| shift | 50 | 0 | 50 | 0.0581551 | 50 | 0 |

## Calibration

| scenario | level | before | after |
| --- | --- | --- | --- |
| white | 0.5 | 0.475 | 0.49875 |
| white | 0.8 | 0.7855 | 0.83 |
| white | 0.9 | 0.896 | 0.9285 |
| white | 0.95 | 0.94425 | 0.96225 |
| white | 0.99 | 0.9845 | 0.99375 |
| ar | 0.5 | 0.22225 | 0.47825 |
| ar | 0.8 | 0.42225 | 0.79275 |
| ar | 0.9 | 0.53425 | 0.90275 |
| ar | 0.95 | 0.62625 | 0.94825 |
| ar | 0.99 | 0.75475 | 0.99 |

## Stress

| rho | noise | coverage | acceptance |
| --- | --- | --- | --- |
| 0 | 0.01 | 0.965 | 0.98 |
| 0 | 0.03 | 0.94625 | 0.98 |
| 0 | 0.05 | 0.9525 | 0.99 |
| 0 | 0.1 | 0.97875 | 0.97 |
| 0 | 0.2 | 0.96875 | 0.98 |
| 0.25 | 0.01 | 0.97375 | 0.99 |
| 0.25 | 0.03 | 0.93625 | 0.97 |
| 0.25 | 0.05 | 0.96125 | 0.98 |
| 0.25 | 0.1 | 0.94125 | 1 |
| 0.25 | 0.2 | 0.95875 | 0.93 |
| 0.5 | 0.01 | 0.93125 | 0.99 |
| 0.5 | 0.03 | 0.95125 | 0.98 |
| 0.5 | 0.05 | 0.945 | 0.98 |
| 0.5 | 0.1 | 0.94 | 0.98 |
| 0.5 | 0.2 | 0.95375 | 0.5 |
| 0.75 | 0.01 | 0.9375 | 0.98 |
| 0.75 | 0.03 | 0.9425 | 0.98 |
| 0.75 | 0.05 | 0.9375 | 1 |
| 0.75 | 0.1 | 0.94125 | 0.98 |
| 0.75 | 0.2 | 0.9375 | 0.12 |
| 0.9 | 0.01 | 0.985 | 0.97 |
| 0.9 | 0.03 | 0.9525 | 0.95 |
| 0.9 | 0.05 | 0.9725 | 0.98 |
| 0.9 | 0.1 | 0.96 | 0.91 |
| 0.9 | 0.2 | 0.975 | 0.1 |
| 0.95 | 0.01 | 0.99875 | 0.95 |
| 0.95 | 0.03 | 0.99625 | 0.89 |
| 0.95 | 0.05 | 0.9875 | 0.91 |
| 0.95 | 0.1 | 1 | 0.79 |
| 0.95 | 0.2 | 0.99625 | 0.17 |

## Ablation

| method | n | accepted | correct | fp | shift_rejections | covered | entries | precision | risk | acceptance | coverage | ms | peak_mb |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | 1000 | 992 | 991 | 0 | 50 | 7642 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.95525 | 1.0996 | 0.054824 |
| fast | 1000 | 992 | 991 | 0 | 50 | 7645 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.955625 | 0.959333 | 0.030782 |
| robust | 1000 | 992 | 991 | 0 | 50 | 7644 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.9555 | 1.20935 | 0.110256 |
| ar | 1000 | 992 | 991 | 0 | 50 | 7668 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.9585 | 1.10102 | 0.054752 |
| hac | 1000 | 992 | 991 | 0 | 50 | 7443 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.930375 | 1.09133 | 0.054732 |
| jack | 1000 | 992 | 991 | 0 | 50 | 7288 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.911 | 1.07831 | 0.054812 |
| bootstrap | 1000 | 992 | 991 | 0 | 50 | 7322 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.91525 | 1.20327 | 0.110176 |
| iid | 1000 | 992 | 991 | 0 | 50 | 6282 | 8000 | 0.998992 | 0.00100806 | 0.992 | 0.78525 | 1.06567 | 0.05472 |
| energy | 1000 | 1000 | 999 | 0 | 0 | 7642 | 8000 | 0.999 | 0.001 | 1 | 0.95525 | 0.767021 | 0.042856 |
| uncertainty | 1000 | 1000 | 999 | 0 | 42 | 7642 | 8000 | 0.999 | 0.001 | 1 | 0.95525 | 0.770688 | 0.04285 |
| stability | 1000 | 1000 | 999 | 0 | 25 | 7642 | 8000 | 0.999 | 0.001 | 1 | 0.95525 | 0.795416 | 0.04285 |
| no_drift | 1000 | 996 | 995 | 0 | 50 | 7642 | 8000 | 0.998996 | 0.00100402 | 0.996 | 0.95525 | 1.02085 | 0.054643 |
| baseline | 1000 | 1000 | 999 | 100 | 0 | 6282 | 8000 | 0.999 | 0.001 | 1 | 0.78525 | 0.239875 | 0.00178 |

## Latency

| mode | operation | batch | repeats | cold_ms | p50_ms | p95_ms | p99_ms | throughput | peak_mb | total_peak_mb | overhead | amortized_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | init | 1 | 250 | 0.576834 | 0.208375 | 0.22114 | 0.309855 | 4529.74 | 0.001064 | 0.001064 |  |  |
| base | batch | 1 | 250 | 0.704042 | 0.216041 | 0.284277 | 1.90474 | 3922.29 | 0.000108 | 0.262444 | 1 | 0.254953 |
| base | batch | 32 | 250 | 0.256792 | 0.20927 | 0.303191 | 1.89171 | 127826 | 0.004484 | 0.26682 | 1 | 0.00782316 |
| base | compiled | 1 | 250 | 0.734166 | 0.219229 | 0.255384 | 1.26393 | 4110.96 | 0.000104 | 0.262444 | 1 | 0.243252 |
| base | compiled | 32 | 250 | 0.2945 | 0.212105 | 0.300816 | 0.42147 | 133010 | 0.00448 | 0.266824 | 1 | 0.00751821 |
| fast | fit | 200 | 250 | 1.98375 | 1.069 | 1.99122 | 4.22273 | 152766 | 1.50717 | 1.76955 |  |  |
| fast | batch | 1 | 250 | 0.797208 | 0.672562 | 0.971081 | 2.5549 | 1291.14 | 0.018416 | 0.280796 | 3.11312 | 0.781053 |
| fast | batch | 32 | 250 | 0.898417 | 0.642834 | 0.903039 | 2.31749 | 43015.5 | 0.61741 | 0.87979 | 3.07178 | 0.0297934 |
| fast | compiled | 1 | 250 | 14.324 | 0.355958 | 0.576414 | 1.72328 | 2445.47 | 0.017266 | 0.279818 | 1.62368 | 0.415465 |
| fast | compiled | 32 | 250 | 1.27792 | 0.365271 | 0.528403 | 2.12505 | 75709.6 | 0.582184 | 0.844908 | 1.72213 | 0.0197543 |
| fast | predict | 1 | 250 | 1.06171 | 0.728667 | 1.92181 | 5.18013 | 1111.65 | 0.018642 | 0.28239 | 3.37281 | 0.90611 |
| fast | stream | 1 | 250 | 0.92075 | 0.882021 | 1.88424 | 2.72309 | 1019.35 | 0.019666 | 0.283414 | 4.08265 | 0.987568 |
| balanced | fit | 200 | 250 | 1.787 | 1.16877 | 2.23729 | 2.96356 | 157633 | 4.61527 | 4.87906 |  |  |
| balanced | batch | 1 | 250 | 2.73725 | 0.81448 | 2.24254 | 4.54864 | 998.787 | 0.042458 | 0.306242 | 3.77001 | 1.00756 |
| balanced | batch | 32 | 250 | 0.977666 | 0.793354 | 2.31737 | 5.36619 | 31252 | 1.1745 | 1.43829 | 3.79105 | 0.0383418 |
| balanced | compiled | 1 | 250 | 7.6415 | 0.38573 | 0.53155 | 2.04566 | 2271.76 | 0.038856 | 0.302476 | 1.75948 | 0.446531 |
| balanced | compiled | 32 | 250 | 1.598 | 0.398292 | 0.778808 | 2.24344 | 68505.6 | 1.08936 | 1.35316 | 1.87781 | 0.0209412 |
| balanced | predict | 1 | 250 | 2.48942 | 0.907583 | 2.34965 | 5.02502 | 905.178 | 0.04272 | 0.30652 | 4.20097 | 1.1111 |
| balanced | stream | 1 | 250 | 2.77717 | 1.04908 | 2.49365 | 2.7862 | 858.463 | 0.043726 | 0.30749 | 4.85594 | 1.17122 |
| robust | fit | 200 | 250 | 2.08317 | 1.83252 | 3.22044 | 3.59421 | 102885 | 12.8426 | 13.1064 |  |  |
| robust | batch | 1 | 250 | 2.09308 | 1.00306 | 2.34079 | 5.00716 | 843.622 | 0.097908 | 0.361708 | 4.64292 | 1.19508 |
| robust | batch | 32 | 250 | 1.48571 | 0.808729 | 1.96169 | 2.58675 | 32396.5 | 2.50788 | 2.77168 | 3.86452 | 0.0405871 |
| robust | compiled | 1 | 250 | 4.92271 | 0.388105 | 0.657346 | 2.11812 | 2166.77 | 0.106188 | 0.369832 | 1.77032 | 0.471235 |
| robust | compiled | 32 | 250 | 3.14742 | 0.476105 | 0.574702 | 2.10791 | 60809.1 | 2.92969 | 3.19354 | 2.24467 | 0.0261645 |
| robust | predict | 1 | 250 | 1.06833 | 0.910208 | 2.43116 | 4.5482 | 889.016 | 0.098188 | 0.362036 | 4.21312 | 1.13456 |
| robust | stream | 1 | 250 | 1.25863 | 1.05227 | 2.44195 | 2.85116 | 828.497 | 0.099194 | 0.363006 | 4.87069 | 1.21672 |
| robust | bootstrap | 1 | 250 | 0.949625 | 0.443708 | 0.846169 | 2.17913 | 1971.57 | 0.533712 | 0.797524 |  |  |

![horizons](results/horizons.png)

![weak](results/weak.png)

![reliability](results/reliability.png)

![risk_coverage](results/risk_coverage.png)

![stress](results/stress.png)

![latency](results/latency.png)

![timeline](results/timeline.png)

