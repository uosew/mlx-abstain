# K3 formal theory audit — 2026-12-18

Let μ(n) be the largest size of a subset of Z/nZ with no solution
x+3y=z (coordinates may repeat). Let F(n) be n/2 for even n; for odd n,
the maximum of (n/d) floor((d+3)/5) over positive divisors d of n
coprime to 3, and 2n/9 if 9 divides n. This is the existing Living
Brain conjecture, not a claim of mathematical priority.

## Lean 4.19.0 results (Std, no Mathlib)

- `k3_formula_lower`: for every n>0 there exists an admissible set
  of size F(n). This proves the **entire lower half** of the
  conjecture, not its equality. The base construction is an interval
  of length L=floor((d+3)/5) translated by t with 3t=L mod d; lift
  by inverse image along reduction modulo d. The residues 1,2 modulo
  9 give the additional candidate.
- `k3_crt_exact`: for d>0 coprime to 3, μ(3d)=3μ(d).
  Each fibre modulo 3 projects injectively into mod d and is
  admissible; lifting gives equality.
- `k3_odd_floor`: for n odd, μ(n) ≤ floor((n−1)/3).
  The three sets A, −2A, 4A are disjoint, and omit 0.
- `k3_restricted_nine_exact`: for odd n divisible by 9, among
  admissible sets excluding every multiple of 3 the exact maximum is
  2n/9. In particular anything larger must contain a multiple of 3.
  This is **not** the maximum over unrestricted sets.
- `k3_even_exact`: μ(n)=n/2 for positive even n.

The 40 new audited lemmas/theorems use only standard Lean axioms
propext, Quot.sound and Classical.choice. No sorry or native_decide.
The typed engine verifies compiled proofs in the actual kernel and
fails closed on unavailable or unsuccessful verification. Examples:

| n | certified lower | certified upper |
|---:|---:|---:|
| 21 | 6 | 6 |
| 27 | 6 | 8 |
| 63 | 18 | 20 |
| 131 | 26 | 43 |
| 655 | 131 | 218 |

For n=63 excluding multiples of 3 the exact maximum is 14, not 18.

## Benchmark

Run from the repo root:

```sh
python -m benchmarks.k3_certified --lean /path/to/lean --out new-audit-dir
# Optional: --db /path/to/modular_hunt.db
EPISTEMIC_LEAN=/path/to/lean python -m pytest -q tests/test_k3_certified.py tests/test_living_brain.py tests/test_epistemic.py
```

500 distinct generated cases with fixed seed 20261218: 139 exact
unrestricted maxima, 325 rigorous intervals, 36 exact restricted maxima.
All 500 matched an independently constructed lower witness and bound
checks. For 14 small moduli a separate exhaustive search was also used.

516 direct K3 rows from a read-only H24 snapshot: each source witness
verified independently, each reported maximum lay inside the certified
interval and equalled F(n); 317 exact maxima independently certified
by this symbolic theory, 199 intervals only. Neither external solver
flags nor adaptive H24 rows imply formal upper bounds.

879 distinct typed problems across the two sets after deduplication:
879 successful kernel checks, 186.3s for proof batching plus audit.
20 targeted regression tests passed. See the [aggregate
results](results/k3_certified_summary.json). Private H24 rows and
full proof batches are not published in the repository.

## Limits

The remaining target is μ(n) ≤ F(n) in general for odd n. The 500
generated problems are distinct, not IID measurements of an unknown
truth rate. No percentage probability is assigned to the conjecture;
matching finite rows cannot prove a universal statement. An interval
is a valid proof of partial knowledge rather than an exact answer.
A proof of the upper bound or an independently checked counterexample
is required to settle the conjecture.
