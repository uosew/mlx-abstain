# Certified Epistemic Engine — Lean 4 integration

## Claim and scope

This proof-of-concept is a typed, fail-closed epistemic engine, not a
general-purpose natural-language truth oracle. It generates Lean proofs using
only allowlisted constructors; caller text is never interpreted as Lean code.
It distinguishes proved/refuted closed arithmetic, exact probabilities in
specified finite models, statistical guarantees about a repeated IID audit,
and abstention. The executable Lean kernel, packaged proof source, input
translation and external assumptions are part of the trust boundary.

The original forecasting, language and industrial gates remain unchanged.
An adapter audits a frozen abstention policy's accepted decisions against
separately obtained correctness labels. A lack of accepted decisions,
nonzero observed errors (this first zero-error method), inadequate sample
size, missing attestation, unsupported claim, or failure of Lean produces
ABSTAIN rather than a false certificate.

## Formalization

Lean 4.19.0 (official Linux x86_64 release, commit 6caaee842e94),
archive SHA-256 6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe.
Uses Lean Std only. No Mathlib, no sorry, no introduced axioms and no
native_decide. Each theorem is audited with #print axioms and only standard
Lean logical axioms are permitted. Kernel checking uses decide on closed
propositions, not arbitrary supplied proof text. Code is in
mlx_abstain/epistemic_core.lean and mlx_abstain/epistemic.py.

Finite models: list of distinct atom IDs with positive integer weights and
exactly one category per atom. Lean checks validity, total and category
masses, mass conservation, event-complement partition, exact fraction
cross-products and reduced denominators. Categories are exhaustive **in
the declared model**, not necessarily in reality. Constructors cover
provided finite partitions, ordered urn draws without replacement,
independent binary pairs, independent uniform dice and conditional joint
weights. No floating point in any certificate.

For example, partition weights [980,10,7,3] produce event 49/50 and
residual 1/50 with separate 1/100, 7/1000, 3/1000 categories. This
certifies the stated finite model; it does not establish that the model
matches an unknown population.

Statistical protocol: suppose the true fixed rational success probability
is at most q/d (null risk at least 1-q/d), with independent identical
Bernoulli errors and positive total weight. The recursive path
formalization proves all-path mass (good+bad)^n and all-good mass good^n.
The universal theorem zero_failure_bound proves that if
alphaDen * q^n <= alphaNum * d^n, then
alphaDen * allGoodMass good n <= alphaNum * allPathMass good bad n
for every pair of integer weights satisfying good*d <= q*(good+bad).
Thus the zero-observed-error rejection rule has false-certification
probability <= alphaNum/alphaDen on the rational null family. No posterior
probability of truth for an individual answer is implied.

With target error 2% and one-sided confidence 95%, n=148 is insufficient;
n=149 is sufficient because (49/50)^149 = approximately 0.04928165433.
The fixed prespecified audit cannot be stopped early, repeated until
success, tuned on the audit itself, or selected after seeing labels.
IID, frozen policy, prespecification, truth of labels, and the match between
the target population and deployment are external attestations, not
inferred or established by Lean. The current procedure abstains on any
nonzero observed error; arbitrary nonzero binomial count confidence bounds
are future work. The universal formal statement is for rational probabilities;
extension to all real-valued probabilities by continuity is not formalized.

## Benchmark protocol

500 distinct typed synthetic problems, separate deterministic per-case
pseudorandom seeds within predeclared strata (uniqueness enforced),
independent reference computation. This is not a blind set of natural
mathematical problems, nor 500 real-world IID evidence samples.

* 100 arithmetic (addition, multiplication, comparison, remainder and gcd;
  true and false propositions).
* 250 finite probability models: 50 each partition, urn, independent binary
  experiments, dice, conditional probability.
* 100 statistical decision/threshold cases, including zero failures,
  sample sizes near a significance boundary, observed failures and missing
  attestations.
* 50 invalid or unsupported problems, including bad weights, bad modulus,
  unsupported claims and invalid constructors, expected to abstain.

Oracles enumerate ordered elementary outcomes for urns and dice and binary
pairs, compute conditional probability via joint probability, use trial
divisors for gcd, and use Fraction multiplication for the audit boundary.
The exact mathematical guarantees also carry kernel proof objects, which
are stronger evidence than agreement between two software implementations.

A separate Monte Carlo exercise uses 200,000 synthetic independent IID
binomial audits per true risk value (1%, 2%, 3%, 5%, 10%), n=149,
and reports the exact zero-failure probability, observed proportion,
simultaneous 99% Clopper-Pearson descriptive intervals with Bonferroni
correction. The simulation is a sanity check; the generic Lean theorem
proves the bound under its hypotheses, independent of simulation noise.
The intervals themselves are not Lean-certified.

Initial attempt: seven large dice cases hit Lean's recursion-depth limit.
The entire batch failed closed. See epistemic_initial_attempt.json; the
same typed problems are rerun after controlled increases in Lean
recursion/heartbeat budgets. No failed problems removed.

## Reproduce

Install Lean 4.19.0 (for example via elan; ensure the executable reports
the pinned version), then from the repository root:

```bash
pip install -e '.[test,benchmark]'
EPISTEMIC_LEAN=/absolute/path/to/lean python -m pytest -q tests/test_epistemic.py
python -m benchmarks.epistemic_500 --lean /absolute/path/to/lean --output-dir results
/absolute/path/to/lean results/epistemic_certificates.lean
```

All certificate source hashes and axiom audits are output alongside
the results. Rechecking a typed problem recompiles it and reruns the
kernel; a hash alone is not a signature and cannot establish correctness.
The bundled .lean file is installed as Python package data. No Lean binary
or third-party dataset is committed.

## Final measured results (2026-12-18)

| Decision | Count | Matched independent oracle |
|---|---:|---:|
| PROVEN_TRUE | 50 | 50 |
| PROVEN_FALSE | 50 | 50 |
| EXACT_PROBABILITY | 250 | 250 |
| STATISTICAL_GUARANTEE | 36 | 36 |
| ABSTAIN | 114 | 114 |
| Total | 500 | 500 |

386 non-abstained decisions, zero incorrect certifications in this suite.
421 kernel-checked theorems (including 35 proofs of an insufficient sample
size among abstentions), 79 abstentions before kernel invocation. Lean
4.19.0 exited 0; all expected axiom reports passed the allowlist. Measured
end-to-end batch time 176.76 seconds on Linux CPU. The seven cases that
failed the initial resource limit all passed on retry and in the full rerun.

| True error | Exact probability of passing zero-error audit | Observed (200,000 each) |
|---:|---:|---:|
| 1% | 22.3688674% | 22.534% |
| 2% | 4.9281654% | 4.981% |
| 3% | 1.0690263% | 1.0325% |
| 5% | 0.0479532% | 0.0485% |
| 10% | 0.0000152102% | 0% |

All five exact rates fell within their simultaneous 99% descriptive
intervals. The 1% row lies outside the null and therefore is not a false
certification rate. At the 2% null boundary, the universal theorem ensures
less than 5% false certification probability under the formal assumptions.
The 500/500 result is benchmark agreement, not a population-wide accuracy
claim. The case shards, per-case records and exact rational probabilities
are indexed by SHA-256 in `results/epistemic_500.json`.

Repository regression suite: 114 passed, 2 skipped, 38 failed on the Linux
host because the existing Apple Metal backend is unavailable. The 9 new
epistemic tests passed, including fail-closed and certificate-tampering
checks. The 38 Metal-dependent failures were already present before these
changes; native Apple Silicon validation remains outstanding.
