# Living Brain × Certified Epistemic Engine

## Scope and reproducibility

The H24 research pipeline stores computed maxima and witnesses for
`a*x+b*y+c=z (mod n)`, allowing repeated coordinates. Its solver's
verified flag is not a Lean theorem. The new `mlx_abstain.living_brain`
CLI opens a consistent read-only SQLite transaction, independently checks
every stored witness, excludes pending attempts, and emits typed certificates
and their kernel audits in a new directory. No H24 database row is edited
or promoted on the basis of an unverified solver result.

```bash
python -m mlx_abstain.living_brain --db /path/to/modular_hunt.db \
  --lean /path/to/lean-4.19.0/bin/lean --output /new/audit/directory
EPISTEMIC_LEAN=/path/to/lean python -m pytest -q tests/test_living_brain.py tests/test_epistemic.py
```

The previous arithmetic/probability proof source is unchanged; its old
benchmark hashes remain valid. Modular sources are concatenated only for
batches containing modular proofs. No custom axioms, sorry or native_decide
are used; standard Lean axioms are audited. The kernel is pinned to 4.19.0.

## Universal theorem (not just a finite benchmark)

Every nonempty solution-free subset A of Z/nZ for x+b*y+c=z satisfies
|A| ≤ floor(n/2). Fix y∈A. Translating A by b*y+c is injective modulo n
and disjoint from A; both are subsets of the n-element residue set.
The formal proof `modular_half_upper` establishes this using
`shift_injective` and `bounded_nodup_length`.

For n=2r>0, odd b and even c, the r odd residues form an admissible set:
x+b*y+c is even, and reducing modulo an even n preserves parity.
Lean proves existence, cardinality, admissibility and the universal upper
bound in `modular_even_odd_exact` for all natural r,b,c satisfying these
hypotheses. This formalizes an existing elementary mathematical observation,
not a new bibliographic discovery.

For arbitrary coefficients and small n≤9, the type-safe compiler can also
prove an upper bound by exhaustive subset enumeration. The generic
`subsets_complete` lemma proves completeness for canonical increasing lists
(subsets of List.range n); `modular_free_spec` connects the executable
predicate with the forbidden modular equation. A valid witness of size m
alone proves only a lower bound m. An invalid witness refutes that witness,
not the conjecture. A witness above a claimed upper bound formally refutes
the upper bound. Example: n=21, b=3, witness {3,4,10,11,17,18} exceeds the
old conjecture floor((n+3)/5)=4. This counterexample was already recorded
by Living Brain, and is now checked by the kernel.

The existing k=3 conjecture in H24 is audited separately: even n gives n/2;
odd n uses the maximum over divisors d not divisible by 3 of
(n/d)*floor((d+3)/5), together with 2n/9 when 9 divides n. A finite set of
matching cases, even formally certified, does not prove the unbounded odd
family or imply a probability of truth of that conjecture. The adapter
therefore returns ABSTAIN for the universal conjecture and no probability.

## Trust boundaries and privacy

The modular adapter does not accept arbitrary Lean code. All coefficients
in input are normalized modulo n; values, canonicalization, and witnesses
are validated. The bundled Lean source and the pinned executable are
trusted as in the original engine. The configurable witness cutoff is
a resource allocation, not a mathematical limitation; rows over the
cutoff remain uncertified unless covered by the universal parity theorem.
Failed kernel batches are bisected and preserved as failed attempts.
No retry is counted as a proof unless the subsequent kernel run succeeds.

The audit is a retrospective snapshot of an adaptive research process, not
an IID held-out dataset. No real-world statistical guarantee is inferred.
The adapter can be run after each future H24 checkpoint. It does not change
the existing hourly automation schedule or concurrently write to its
database. Raw database rows and the full proof archive remain separate
from the Git repository; only summary results are published here.

## Measured checkpoint — 2026-12-18

The first consistent database view had 1,412 rows. H24 continued to run
while Lean checked the proofs, so the final checkpoint refreshed the
read-only view (1,427 rows) and matched each previously kernel-verified
theorem **byte for byte** against the freshly compiled typed problem.
Every reused source hash and permitted axiom report was checked; no
unchecked or timed-out proof was promoted. The private evidence archive
contains the exact input rows, certificates and successful/failed kernel
logs; the repository contains only the aggregate JSON.

| Family k | Exact maximum | Lower bound only | Abstain |
|---:|---:|---:|---:|
| 2 | 9 | 56 | 191 |
| 3 | 300 | 27 | 173 |
| 4 | 9 | 54 | 172 |
| 5 | 318 | 27 | 91 |
| Total | 636 | 164 | 627 |

All 1,427 recorded witnesses passed independent Python validation; 1,104
pending rows were excluded. There were 800 completed kernel-checked
decisions, and all 636 exact maxima agreed with H24. The 164 lower bounds
are not claims of maximality. For the current k=3 conjecture, 300 exact
maxima agree and another 200 solver-reported maxima agree computationally
(not certified maxima); no counterexample was observed. The universal odd
case remains open in this audit.

The 608 initial parity instances all passed. A 128-case witness batch
timed out, then one 64-case half passed; its other half timed out. The
published checkpoint only uses completed, verified batches. Future audits
now persist the immutable snapshot before checking and atomically update
partial records after each successful or abstained terminal batch, so
interruptions cannot lose the recorded input or turn unfinished cases into
certificates. No changes were made to H24's schedule or database.

Tests: 7 new tests, 9 pre-existing epistemic tests; full repository suite
121 passed, 2 skipped, and 38 pre-existing Apple Metal-dependent failures
on Linux. The two targeted bridge/checkpoint tests were repeated after the
checkpoint persistence change and passed. A wheel build confirmed that both
Lean source files and the bridge are packaged. See
`results/living_brain_audit_summary.json` for hashes and counts.
