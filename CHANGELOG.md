# Unreleased (experimental)

Added a CPU operating-regime alarm scorer with certified session anchors, optional healthy-only nearest-neighbor or labeled fault learning, regime-specific calibration and sparse-regime fallback. SKAB grouped and family-held-out evidence documents both improvements and failures.

Configurable causal/multistep null-energy threshold (legacy default unchanged), native joint multisensor alarm separated from forecast abstention, explicit verified-healthy recalibration, and reproducible industrial evaluation. Metal configuration layout updated; hardware parity remains to be verified. No release or PyPI publication.

# 0.4.0

Added MultiStepGate with direct forecasts, per-step split calibration and simultaneous bands, a shared Metal path, conditional AR residual scoring and calibrated paired contrasts. The old one-step and harmonic profiles remain available.

# 0.3.0

Added CausalGate for scalar one-step MLX callables, a model-independent Metal residual kernel, ARX and neural examples, a sensitive harmonic profile and paired weak perturbation tests. Previous harmonic defaults remain available. Archived release artifacts are unchanged.

# 0.2.0

Added robust impulse and variance checks, gated drift detection, matching Metal decisions, paired anomaly timings and an offline thermal identification example. Code 1 now denotes missing data, code 2 null energy and code 3 regime shift. Numerical failures moved to code 12. Refit stored gates to adopt the new energy threshold. The 0.1.0 artifacts remain in dist.

# 0.1.0

Initial MLX implementation of block uncertainty, residual diagnostics, selective forecasting, rolling updates and an RC benchmark.
