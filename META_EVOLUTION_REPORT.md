# Living Brain Meta-Evolution Engine — initial sealed experiment

## Scope and implementation

A reusable typed policy grammar controls branching, greedy construction,
upper bounds, branch direction and bound frequency for exact maximum-weight
forbidden-hyperedge search. The framework mutates and recombines candidate
algorithms, checks exact certificates independently, records lineage and
scores in a hash-linked append-only archive, and selects a policy using
development data only. It also exposes import of retained development
policies for future runs. The import mechanism has a unit test; cumulative
cross-run gains have not yet been benchmarked.

The engine is algorithmic, not unrestricted program synthesis. All
primitives are implemented by us. The engine autonomously searches their
combinations and can choose to retain or reject them. It does not invent
arbitrary new code. It can run without an LLM.

## Protocol

Frozen before the holdout:
- 20 training instances and 12 validation instances in four families.
- 100 distinct held-out instances, 20 per family: modular equations,
  integer equations, weighted graphs, uniform hypergraphs and set packing.
  Set packing is absent from both training and validation.
- Seeded generated instances, new to this run (not claims of mathematical
  novelty). All 132 structural hashes distinct.
- Fixed per-task 1,200,000 deterministic abstract work units for every
  arm. This counts edge scans, bit operations, and approximate sorting
  work; these units are not measured CPU cycles or elapsed time.
- Fixed rubric and frozen test file digest in protocol.json.
- Two fixed baselines: simple degree + sum bound, and stronger hybrid
  branching + clique/disjoint bounds + multistart greedy.
- Six evolutionary generations, 42 policies. Before opening the holdout,
  a documented development-only extension added 18 candidates with new
  incremental greedy and overlapping edge-capacity bound primitives, and
  three trained decision-stump router candidates. Final global selection
  rejected the new policies/routers on validation; 60 policies in archive.
  No test-time algorithm adaptation.
- Independent set-based certificate checker, plus an external SciPy/HiGHS
  MILP oracle called only after prediction. Verification checks actual
  witness feasibility and exact upper-bound search tree. Budget exhaustion
  is ABSTAIN: a valid lower witness, not an asserted maximum.
- The model-independent benchmark, not an LLM comparison, determines the
  score. A separate local 1.5B policy-proposal pilot was locked before
  evaluation.

## 100-problem results

| Arm | Exact | Abstain | Work | Search seconds |
|---|---:|---:|---:|---:|
| Simple baseline | 81 | 19 | 40,834,082 | 10.44 |
| Strong fixed baseline | 89 | 11 | 28,175,844 | 6.73 |
| Evolved policy | 91 | 9 | 26,175,524 | 7.86 |

The evolved policy uses hybrid branching and bound, single constructive
seed, inclusion first, bound frequency 1. It reduces abstract work
by 35.90% vs the simple reference and 7.10% vs the strong reference.
It is faster in measured search time than the simple reference, but
slower than the strong one. Timing excludes initial construction of
the search object and independent proof verification. No equal-cost
hardware superiority is claimed.

Paired evolved vs simple: 87 wins, 9 ties, 4 losses, 10 additional
solved cases and zero previously solved cases lost. Vs strong: 78
wins, 9 ties, 13 losses, 2 additional exact cases and zero solved
cases lost. Wins/losses compare exact status first, then abstract
work under the same cap.

| Family | Simple exact | Strong exact | Evolved exact |
|---|---:|---:|---:|
| Modular equations | 6/20 | 9/20 | 11/20 |
| Integer equations | 19/20 | 20/20 | 20/20 |
| Weighted graphs | 20/20 | 20/20 | 20/20 |
| Uniform hypergraphs | 16/20 | 20/20 | 20/20 |
| Set packing (withheld family) | 20/20 | 20/20 | 20/20 |

The original independent oracle resolved 99/100 within five seconds per
instance. A supplemental audit retried the single timeout with a 60-second
cap, resolving it in 5.34 seconds. All 100 oracle outcomes then agreed
with every asserted exact result in all five arms, and no reported lower
witness exceeded the independently obtained optimum. This does not turn
the nine evolved abstentions into successes. The solver-reported optimum
is independent computational corroboration, not a Lean proof.

## Engineering score (frozen rubric; not a standard score)

| Component | Points |
|---|---:|
| Certified coverage (40 × 0.91) | 36.40/40 |
| Worst family coverage (20 × 0.55) | 11.00/20 |
| Paired simple-reference improvement (ties half credit) | 18.30/20 |
| Strong-reference work reduction (30% for full credit) | 2.37/10 |
| Independent verification and archive | 10.00/10 |
| Total after supplemental oracle check | **78.07/100** |

The initial score was 68.07 because the oracle timeout withheld the
verification component. No policy, work cap, criterion or search result
was changed in the supplemental audit. **The requested 95/100 was not
achieved.** 91% exact coverage and a 78.07 engineering score are distinct.

## Real small-model pilot

Qwen2.5 1.5B Instruct GGUF Q4_K_M was executed on CPU, model SHA-256
6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e.
One global policy proposal with no archive and one with development
archive summary; same typed solver, same 100 tasks, same search work cap,
temperature 0, maximum 160 generated tokens. These are policy selection
trials, not direct model-alone reasoning trials.

| Proposal arm | Exact | Abstain | Work |
|---|---:|---:|---:|
| Qwen without archive | 81 | 19 | 40,834,082 |
| Qwen with archive | 84 | 16 | 32,717,698 |

The no-archive proposal exactly reproduces the simple baseline. The
archive proposal selects disjoint-edge bounds. Compared with no
archive: 57 wins, 15 ties, 28 losses, four newly solved and one lost
exact case; 19.88% less abstract search work. Prompt/completion token
counts 197/34 vs 437/23; the archive has more context, so total model
cost is not equalized. The model-independent evolutionary policy still
outperforms both proposals. No MacBook Air M4 or frontier inference
was available or run. Results do not demonstrate 7B dominance over
a frontier model.

## Reproducibility and formal scope

Run:
```sh
python -m benchmarks.meta_evolution_100 all --out new-meta-run
python -m benchmarks.meta_evolution_100 supplement --out new-meta-run
python -m benchmarks.meta_evolution_100 audit --out new-meta-run
python -m pytest -q tests/test_meta_evolution.py tests/test_k3_template_search.py
lean benchmarks/meta_dual_bound.lean
```

For the model pilot, run `freeze`, `train`, `extend`, `route` separately;
then `benchmarks.meta_evolution_llm_pilot no_archive` and `archive` with
`--out` and `--model` before `test`, then `evaluate`. Use a new directory.
The prior archive can seed a later development run using `--seed-archive`;
a genuinely fresh held-out dataset is necessary to evaluate cumulative gains.

Lean 4.19 verifies the generic weighted-capacity debit lemma used to
justify overlapping forbidden-edge deductions under its hypotheses,
using propext and Quot.sound. The entire general-purpose certificate
checker and all 100 concrete problems are **not** formalized in Lean.
They are independently checked in Python and cross-checked by MILP.
Unit tests include brute-force comparisons on small random instances,
tampered certificates, budget exhaustion, grammar validation, archive
tampering, split commitments and archive policy recovery.

## Next development

The gap is localized: all nine evolved abstentions are weighted modular
problems. Improve modular-specific structural bounds, branch-and-bound
strong propagation, memoization and adaptive proof-search scheduling.
Freeze a new 100-task holdout before evaluating any subsequent version;
do not optimize on this already opened suite. Test retained-archive
versus cold-start discovery across several chronological rounds under
identical budget and models, then run the intended 7B and frontier arms.
