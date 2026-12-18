# Living Brain: reusable discovery algorithms, not just answers

## Research experiment: K3 weighted coefficient templates

The general conjecture for x+3y=z in cyclic groups is **not solved**.
This experiment discovers and preserves an alternative upper-bound
strategy using finite coefficient patterns, an adversarial optimiser,
and a proof-certificate checker. It does not depend on an LLM.

For weights w_c>0 on a finite set C of nonzero integer coefficients,
define M as the maximum total weight of a subset of C avoiding
x+3y=z over the integers. Suppose n>0 and every c in C is coprime
to n. For any admissible A mod n and any nonzero residue t, the
subset of C with ct mod n in A is integer-equation-free: otherwise
multiplication by t would give a forbidden modular solution.
It therefore has weight at most M. Sum this inequality over all
n−1 nonzero residues. Multiplication by each c permutes these
residues, and 0 cannot belong to A, so each coefficient is counted
exactly |A| times. Consequently

    (sum_c w_c) |A| ≤ M (n−1).

This is a universal implication, not a statistical estimate. The
condition on coefficients is essential: it is not an upper bound
for arbitrary n. The concrete pattern below applies to all primes
greater than 13 and to composite n coprime to its coefficients.

| Method | Local maximum / total weight | Density bound |
|---|---:|---:|
| Previous generic disjoint-dilate bound | 1/3 | 33.333% |
| Discovered baseline pattern | 13/42 | 30.952% |
| Adversarially optimised integer weights | 298/1003 | 29.711% |

For p=541, the prior bound is 180 and the new bound is 160. The
conjectured lower value is 108, so this is not a determination of
the maximum. The lower bound 108 follows from the existing construction.

## Algorithm record

1. Find a finite obstruction to a three-colour saturation of the
   disjoint dilates; greedily remove dispensable coefficients.
2. Start with multiplicity weights induced by three dilates.
3. Solve a linear programming relaxation against the known
   independent subsets. Search for an adversarial subset maximising
   the proposed weights using a mixed integer program.
4. Add that subset and repeat. Round the proposal to integer weights.
5. Produce a complete branch-and-bound certificate with forced
   exclusions and total weight upper bounds. Independently validate
   it with a separate set-based checker.
6. Retain the strategy only if exact integer validation succeeds.

Fixed-weight replay: 3,573 branching/terminal nodes and 4,516 forced
exclusions for the baseline, 2,185 and 2,764 for the optimised
template, i.e. 8,089 and 4,949 certificate nodes checked independently.
Exact local lower witnesses attain both maxima (tested).
The optimiser rediscovered the exact same integer weights in 29.45
seconds, without using an LLM. Across the 516 K3 H24 records previously
snapshot, 87 fall within scope, 86 have a strictly tighter upper
bound than the previous symbolic engine and zero contradict the
new bound. They are adaptive research records, not IID measurements.

The finite colour obstruction and the generic certificate-checker
soundness and double-counting transfer theorems compile with Lean 4.19
using only propext and Quot.sound. Both concrete integer proof trees are checked independently by Python.
The optimized tree was also checked in the actual Lean kernel via
chunked decidable certificates: optimizedUpper uses only propext and
Quot.sound, without sorry or native reduction. The unchunked baseline
replay timed out and is not reported as a kernel-checked weighted bound.
Applying the formal abstract transfer to modular multiplication uses
the elementary written bijection argument above; this last instantiation
is not yet itself formalized in Lean.

## Reproduction

```sh
python -m benchmarks.k3_template_discovery --out discovered.json
python -m benchmarks.k3_template_search --out new-certificates
lean benchmarks/k3_certificate_core.lean
lean benchmarks/k3_colour_obstruction.lean
lean new-certificates/optimized.lean
python -m pytest -q tests/test_k3_template_search.py
```

The optimiser requires scipy; the integer certificate generator
and verifier use only the Python standard library. The generated
Lean source is chunked to permit replay. Solver proposals are
non-authoritative until the independent verifier succeeds.
See results/k3_template_search.json.

## Next experiment: can a small model outperform a frontier model?

Test five arms on a frozen, sealed task set:

1. Local 7B alone.
2. Identical 7B + reusable Living Brain algorithm archive.
3. Frontier model alone.
4. Frontier model + identical archive.
5. Archive and deterministic search only.

Use new modular equation families, proof tasks and algorithmic
optimisation tasks; exclude the development problems and closely
related variants from the sealed final evaluation. Freeze the
initial algorithm archive, tools, evaluator and time/cost limits
before running any arm. Compare equal wall time separately from
equal monetary cost, with CPU/GPU usage and local electricity
assumptions reported explicitly. Do not mix tool access differences
with model differences. Record all calls, model versions, costs,
proofs, failures and seeds. Grade verified discoveries and reusable
performance improvements rather than fluent answers. Use an
independent verifier; report confidence intervals and repeated runs.
Evaluate learned algorithms a second time on novel held-out tasks
without the proposing LLM. Archive code, hypotheses, scope, provenance,
benchmark and failure cases; do not silently overwrite prior versions.

No 7B MacBook or frontier inference trial has been executed in this
experiment. The measured result is an autonomous algorithm replay
and rediscovery on the available CPU environment, not superiority
of any model, nor a demonstration of general autonomous learning.
