# Living Brain — proof-carrying rule synthesis

## What changed

Unlike the existing policy grammar, the new engine **generates a mathematical
inequality itself**. It samples connected local forbidden-set structures from
training problems; enumerates all Boolean assignments to synthesize the tight
cardinality RHS; canonicalizes isomorphic premises; and rejects rules unless a
rational point satisfies the local edge and clique inequalities but violates the
new inequality. This is a local nonredundancy witness, not a global novelty claim.
No cycle, graph motif, or resulting RHS is hard-coded into discovery.

A separate set-based verifier checks all forbidden subsets above the proposed
RHS. Every use in exact search carries its instantiated premises, RHS and
deduction, which the independent certificate checker validates against the
actual residual state. The weighted variant synthesizes a tight local weighted
bound by exhaustive enumeration and independently checks the deduction.

The learned structures are persistent, content-addressed, model-independent
rules. A generic injective embedding matcher transfers them to unseen problems.
The bound is experimental and opt-in. The promotion gate
`load_frozen_rules(archive)` returns no rules unless the chosen candidate
beats the frozen baseline on independent validation (coverage first, work
second); `experimental=True` allows research replay. No default policy
or prior benchmark behavior is changed.

## Experiment

- 20 training instances, 12 separate validation instances; 1,951 candidate
  structures checked, 19 distinct nonredundant local inequalities discovered.
- 19/19 generated Lean 4.19.0 theorems kernel-checked; all report no axioms.
  This verifies the unweighted universal local Boolean inequalities, not
  the whole Python interpreter or a global optimization theorem.
- 12 rules ranked for possible deployment, top 2 selected on validation.
  Set packing withheld as a family in training and validation.
- Two independent 100-instance synthetic holdouts with different seeds; no
  holdout tuning within each experiment. The second method was designed after
  seeing the first experiment's negative outcome.
- Same champion policy and 1,200,000 abstract-work budget per solve. Work is
  an instrumented proxy, not identical CPU operations; end-to-end wall time
  also reported. Training/discovery is a separate offline cost.
- All EXACT answers independently checked; disagreements with the baseline
  on jointly exact cases: zero. Abstention is not counted as exact.

| Method | Baseline exact | Synthesis exact | Baseline work | Synthesis work | Baseline nodes | Synthesis nodes |
|---|---:|---:|---:|---:|---:|---:|
| Cardinality | 95/100 | 94/100 | 26,133,992 | 26,996,158 | 27,986 | 27,869 |
| Weighted | 86/100 | 86/100 | 30,764,187 | 31,807,711 | 33,842 | 33,403 |

The cardinality variant used rules 83 times on 19 instances; the weighted
variant 260 times on 34 instances. No additional problem was solved; the
cardinality variant lost one baseline solution at the fixed budget. On the
validation split, baseline solved 10/12 using 4,260,036 work; cardinality solved
10/12 using 4,340,949, weighted 10/12 using 4,384,733. Both fail promotion.
Thus rule creation and verification are demonstrated, **net solver self-
improvement is not**. The different holdouts must not be used to compare the
two absolute exact counts directly. The second has a harder modular sample.

Example discovered rule: if no selected subset contains any of {0,1,2},
{1,3,4}, {2,3,4}, at most three of the five Boolean variables can be true.
The uniform rational assignment 2/3 obeys each old triple constraint and all
local pair-clique constraints, but violates the synthesized bound 3.
Another generated rule is the familiar five-cycle inequality; this is
independent rediscovery, not a new mathematical theorem.

## Reproduction

```bash
python -m benchmarks.rule_synthesis_100 /tmp/lb-cardinality
python -m benchmarks.rule_synthesis_100 /tmp/lb-weighted --weighted
python -m benchmarks.rule_synthesis_lean /tmp/lb-cardinality/frozen_archive.json /tmp/lb-rules.lean
lean /tmp/lb-rules.lean
lean results/rule_synthesis/all_discovered_rules.lean
python -m pytest -q tests/test_rule_synthesis.py tests/test_meta_evolution.py
```

The generated theorem file and frozen archives are in
`results/rule_synthesis/`. The full benchmark artifacts include proof trees.
Scope: finite local inequalities of at most 7 variables in one optimization
domain; no arbitrary program synthesis, unrestricted algorithm discovery,
claim of global mathematical novelty, or comparison against LLMs. Next:
counterexample-guided synthesis of branching transformations and decompositions,
amortized matching, and validation across more independent problem families.
