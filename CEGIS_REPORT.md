# Living Brain: counterexample-guided algorithm synthesis

## Architecture

The CEGIS (counterexample-guided inductive synthesis) module searches an
explicit bounded hypothesis language of signed set/graph observations. It
begins with the most permissive guard, invokes a semantic oracle over complete
Boolean assignments, retains a concrete false-positive or false-negative
counterexample, and searches for the shortest hypothesis consistent with
accumulated feedback. The oracle evaluates preservation of feasibility,
objective dominance, or Cartesian-product equivalence; it does not provide
the accepted guard to the learner.

Three generated executable transformations are compiled from the accepted
guards:

1. **Constraint-deletion program**: compile the discovered set-inclusion guard
   into a normalized antichain of residual hyperedges. The solver can omit
   edges whose feasibility is implied by smaller premises.
2. **Exchange program**: replace a vertex in a feasible independent set by
   another vertex under the discovered conflict, neighborhood and nondecreasing
   weight conditions. The search removes only a dominated vertex and emits
   an exchange certificate. The independent verifier checks the original
   residual constraints, including any removed supersets.
3. **Factorization program**: split residual constraints into independent
   connected components after the discovered no-crossing guard. Solve subproblems
   recursively, combine witnesses, and attach independently verified local
   optimality certificates with an additive upper bound.

The mathematical proof-schema gate is deliberately restrictive: it refuses
guards outside the three supported semantic theorems. Lean proofs in
`benchmarks/cegis_general.lean` are written as general proof schemas, not
learned source code. The Python compiler and execution schedules are authored
infrastructure. This is synthesis of transformation *guards and resulting
executable strategies*, not open-ended invention of arbitrary programs,
novel theorem discovery, or autonomous generation of Lean kernel code.

The independent checker reconstructs residual constraints from the original
problem. It checks exchange preimages, independent factor subproblems,
coverage of all original constraints and the global bound. Each successful
result carries a certificate. On exhausted work, the solver abstains from
claiming exactness. No changes were made to the default prior policy.

## Experimental protocol

- Semantic synthesis is independent of performance examples.
- 20 training and 24 validation tasks; seven deployment schedules evaluated
  on training, top three independently evaluated on validation.
- A schedule is frozen before testing 200 fresh generated tasks, 40 per
  family; set packing withheld from development.
- Same preceding promoted champion as baseline, 1,200,000 abstract-work
  units per task. The preceding rule-synthesis challenger was not promoted
  because it failed its validation gate.
- Same input, same budget, paired independent verification. Work is an
  instrumented proxy, not identical CPU operations; end-to-end wall time also
  reported, in a shared Linux environment. Offline training/synthesis is
  separate from per-instance runtime.
- Engineering index frozen in the protocol, not a standardized scientific
  score or probability: 40 points coverage, 20 paired wins, 25 for work
  reduction (full credit at 25%), 10 worst-family coverage, 5 proof/replay.
  A non-win is not counted as improvement. Coverage alone cannot earn 95.
- The archive loader requires validation improvement, held-out no coverage
  regression per family, reduced charged work and reduced observed wall time.
  The new algorithm is not globally enabled by a benchmark score alone.

## Reproduction

```bash
python -m benchmarks.cegis_200 /tmp/lb-cegis-200
lean benchmarks/cegis_general.lean
python -m pytest -q tests/test_cegis.py tests/test_meta_evolution.py tests/test_rule_synthesis.py
```

The program, counterexamples, selected schedule, protocol and summary are
retained under `results/cegis/`. Full evidence contains all baseline and
challenger proof trees and input instances.

## Initial frozen holdout results

| Family | Previous exact | CEGIS exact | Previous charged work | CEGIS charged work |
|---|---:|---:|---:|---:|
| Modular equations | 21/40 | 27/40 | 33,376,187 | 30,817,292 |
| Integer equations | 39/40 | 40/40 | 7,059,973 | 7,815,079 |
| Weighted graphs | 40/40 | 40/40 | 1,985,992 | 1,578,160 |
| Uniform hypergraphs | 40/40 | 40/40 | 10,774,254 | 12,100,009 |
| Set packing (withheld family) | 40/40 | 40/40 | 2,548,380 | 1,709,840 |
| Total | **180/200** | **187/200** | **55,744,786** | **54,020,380** |

Seven additional optima certified, no lost optimum, no contradictory jointly
certified answer. 104 paired wins, 83 paired losses (other pairs tied or both
abstained). Work fell 3.093%, nodes fell from 65,104 to 63,465. Wall time
increased from 24.13 to 37.01 seconds. The selected schedule used normalization
and exchange at every eligible state; it rejected factorization at deployment
because its extensive recursive overhead caused failures on training.
1,368,366 residual edges removed (including duplicate/repeated appearances),
3,497 exchanges. Validation selected the candidate with 22/24 certified,
which beat baseline coverage. The complete proof archive was rechecked.
The engineering index is **62.64/100** (target 95 not reached). This is
not the same as 93.5% certified coverage; it explicitly penalizes
limited win rate, work reduction and worst-family coverage.

No automatic deployment: despite increased certified coverage and lower
abstract work, wall time regressed. Evidence is now stronger than the prior
rule-synthesis challenger, but not a demonstration of general superhuman
or unbounded self-improvement.

## Compiler equivalence audit

The accelerated normalization kernel batches identical inclusion probes, and
the checker uses an independent set-membership implication query. A timing
replay on the **same already-opened holdout**, not a second independent
benchmark, preserved all 400 outputs (baseline and candidate), including
statuses, witnesses, charged work, node counts and certificate trees.
The alternate compiler reduced candidate time to 34.67 s against 24.02 s for
the simultaneously replayed baseline, still not enough to promote. The
original compiler remains default for exact reproduction.

```bash
python -m benchmarks.cegis_replay /tmp/lb-cegis-200
python -m benchmarks.cegis_brute_audit
```

Independent correctness checks: 500 fresh small random problems compared
with complete brute-force optima (500/500, zero errors), exercising 654
factorizations and 703 exchanges as well as redundant-edge deletion.
All 20 targeted unit tests pass; the seven general Lean theorems report no
axiom dependencies. The full Apple Metal-dependent test suite was not rerun
on Linux; previous runs exposed the absent Metal backend.
