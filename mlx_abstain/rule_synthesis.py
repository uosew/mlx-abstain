"""Proof-carrying synthesis of reusable local inequalities for forbidden sets.

The generator enumerates Boolean assignments, not a catalog of named bounds.
A rule is a finite hypergraph plus a synthesized cardinality inequality. The
independent search checker re-enumerates its actual premises at every use.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, permutations, product
import random

from .meta_evolution import bits, digest

MAX_VERTICES = 7


def canonical_edges(edges, n):
    # Canonicalize over permutations within invariant degree classes.
    classes = {}
    for i in range(n):
        sig = tuple(sum(i in e and len(e) == k for e in edges) for k in range(2, n+1))
        classes.setdefault(sig, []).append(i)
    best = None
    for blocks in product(*(permutations(v) for _, v in sorted(classes.items()))):
        order = [i for block in blocks for i in block]
        mapping = {i:j for j,i in enumerate(order)}
        transformed = tuple(sorted(tuple(sorted(mapping[i] for i in e)) for e in edges))
        if best is None or transformed < best:
            best = transformed
    return best


def exact_cardinality(n, edges):
    masks = tuple(sum(1 << i for i in e) for e in edges)
    return max(a.bit_count() for a in range(1 << n)
               if all(a & e != e for e in masks))


def independent_rule_check(n, edges, rhs):
    """Separate set-based exhaustive checker; never calls the synthesizer."""
    if type(n) is not int or not 2 <= n <= MAX_VERTICES or type(rhs) is not int or not 0 <= rhs < n:
        raise ValueError("invalid rule domain")
    E = [frozenset(e) for e in edges]
    if not E or any(len(e)<2 or not e <= set(range(n)) for e in E):
        raise ValueError("invalid premises")
    for k in range(rhs+1, n+1):
        for selected in combinations(range(n), k):
            if all(not e <= set(selected) for e in E):
                raise ValueError("counterexample to synthesized inequality")
    return True


def fractional_witness(n, edges, rhs):
    """Uniform rational point violating the cut, satisfying local edge/clique bounds."""
    E = set(edges)
    max_clique = max((len(s) for k in range(2,n+1)
                      for s in combinations(range(n),k)
                      if all(e in E for e in combinations(s,2))), default=1)
    t = min([Fraction(1,max_clique)] + [Fraction(len(e)-1,len(e)) for e in edges])
    return (t.numerator,t.denominator) if n*t > rhs else None


@dataclass(frozen=True)
class Rule:
    n: int
    edges: tuple
    rhs: int
    witness: tuple

    @property
    def id(self):
        return digest(self.payload())[:20]

    def payload(self):
        return {"n":self.n,"edges":self.edges,"rhs":self.rhs,"witness":self.witness}

    @staticmethod
    def parse(d):
        r = Rule(d["n"],tuple(tuple(e) for e in d["edges"]),d["rhs"],tuple(d["witness"]))
        independent_rule_check(r.n,r.edges,r.rhs)
        if fractional_witness(r.n,r.edges,r.rhs) != r.witness:
            raise ValueError("invalid novelty witness")
        return r


def discover(problems, seed=38107, samples=250, limit=12):
    """Generate premise sets from training graphs, synthesize RHS, archive distinct rules."""
    rng = random.Random(seed)
    found = {}
    counts = {}
    checked = 0
    for p in problems:
        n = len(p.weights)
        edges = [e for e in p.edges if len(e)>=2]
        adj = [set() for _ in range(n)]
        for e in edges:
            for i in e:
                adj[i].update(set(e)-{i})
        for _ in range(samples):
            size = rng.randint(4,MAX_VERTICES)
            S = {rng.randrange(n)}
            while len(S)<size:
                frontier = sorted(set.union(*(adj[i] for i in S))-S)
                if not frontier: break
                S.add(rng.choice(frontier))
            if len(S)!=size: continue
            mp = {v:i for i,v in enumerate(sorted(S))}
            E = tuple(sorted(tuple(mp[i] for i in e) for e in edges if set(e)<=S))
            if not E or len(set().union(*map(set,E)))!=size: continue
            rhs = exact_cardinality(size,E)
            checked += 1
            witness = fractional_witness(size,E,rhs)
            if witness is None: continue
            E = canonical_edges(E,size)
            rule = Rule(size,E,rhs,witness)
            independent_rule_check(size,E,rhs)
            found[rule.id]=rule
            counts[rule.id]=counts.get(rule.id,0)+1
    # Prefer frequent transferable and compact constraints, not a named structure.
    ranked = sorted(found.values(), key=lambda r:(-counts[r.id],r.n,len(r.edges),r.id))
    return ranked[:limit], {"candidates_checked":checked,"distinct_nonredundant_rules":len(found),
                            "occurrences":counts,"all_rules":[r.payload() for r in ranked]}


def instantiate(rule, problem, charge, step_limit=2200, match_limit=24):
    """Generic injective hypergraph embedding search; no special-case motifs."""
    available = {frozenset(e) for e in problem.edges}
    by_size = {}
    adj = [set() for _ in problem.weights]
    for e in available:
        if len(e)<2: continue
        by_size.setdefault(len(e),set()).update(e)
        for i in e: adj[i].update(e-{i})
    local_adj = [set() for _ in range(rule.n)]
    incident = [[] for _ in range(rule.n)]
    for e in rule.edges:
        for i in e:
            local_adj[i].update(set(e)-{i})
            incident[i].append(e)
    order = []
    remaining = set(range(rule.n))
    while remaining:
        i=max(remaining,key=lambda i:(len(local_adj[i]&set(order)),len(incident[i]),-i))
        order.append(i);remaining.remove(i)
    mapping = {}
    seen = set()
    hits = []
    steps = 0

    def visit():
        nonlocal steps
        if steps>=step_limit or len(hits)>=match_limit: return
        if len(mapping)==rule.n:
            mask=sum(1<<j for j in mapping.values())
            if mask not in seen:
                premises=tuple(sorted(sum(1<<mapping[i] for i in e) for e in rule.edges))
                ws=sorted(problem.weights[i] for i in mapping.values())
                hits.append(("rule",mask,rule.rhs,premises,sum(ws[:rule.n-rule.rhs])))
                seen.add(mask)
            return
        i=order[len(mapping)]
        options=set(range(len(problem.weights)))-set(mapping.values())
        for e in incident[i]: options &= by_size.get(len(e),set())
        for j in local_adj[i]&mapping.keys(): options &= adj[mapping[j]]
        for v in sorted(options):
            if steps>=step_limit or len(hits)>=match_limit: break
            steps+=1;charge(1+len(incident[i]))
            mapping[i]=v
            if all(not all(j in mapping for j in e) or frozenset(mapping[j] for j in e) in available
                   for e in incident[i]):
                visit()
            del mapping[i]
    visit()
    return hits


class SynthesizedSearch:
    """Factory preserving all old policies; adds a learned bound option."""
    @staticmethod
    def create(problem, policy, budget, rules, *, weighted=False, **kwargs):
        from .meta_evolution import ExactSearch
        class Search(ExactSearch):
            def __init__(self):
                super().__init__(problem,policy,budget,**kwargs)
                self.matches=None
                self.rules_used=0
                self.rules_instantiated=0
                self.applied_ids=set()

            def groups(self, es, r, depth):
                old=super().groups(es,r,depth)
                if depth % self.policy.frequency: return old
                if self.matches is None:
                    records={}
                    for rule in rules:
                        self.charge(len(problem.edges))
                        for g in instantiate(rule,problem,self.charge):
                            key=g[1],g[2]
                            if key not in records: records[key]=(g,rule.id)
                    if weighted:
                        enriched=[]
                        for g,rid in records.values():
                            _,mask,rhs,premises,_=g
                            vertices=list(bits(mask))
                            local={v:i for i,v in enumerate(vertices)}
                            em=[sum(1<<local[i] for i in bits(e)) for e in premises]
                            ws=[self.w[i] for i in vertices]
                            self.charge((1<<len(ws))*(len(em)+len(ws)))
                            optimum=max(sum(ws[i] for i in bits(a)) for a in range(1<<len(ws))
                                        if all(a&e!=e for e in em))
                            loss=sum(ws)-optimum
                            enriched.append((("rule_weighted",mask,rhs,premises,loss),rid))
                        self.matches=sorted(enriched,key=lambda x:(-x[0][4],x[0][1]))[:16]
                    else:
                        self.matches=sorted(records.values(),key=lambda x:(-x[0][4],x[0][1]))
                    self.rules_instantiated=len(self.matches)
                if not self.matches: return old
                # All original premises remain valid when all their vertices remain.
                # Compare two valid disjoint packings; never choose a weaker bound.
                free=r
                added=[]
                ids=[]
                for g,rid in self.matches:
                    self.charge()
                    if g[1]&free==g[1]:
                        added.append(g);ids.append(rid);free &= ~g[1]
                if not added: return old
                def loss(g):
                    if g[0] in ("rule","rule_weighted"): return g[4]
                    self.charge(g[1].bit_count())
                    ws=[self.w[i] for i in bits(g[1])]
                    return sum(ws)-max(ws) if g[0]=="clique" else min(ws)
                if weighted:
                    # Each insertion must pay for all displaced old groups.
                    alternative=list(old)
                    ids=[];accepted=[]
                    for g,rid in self.matches:
                        self.charge()
                        if g[1]&r!=g[1] or any(g[1]&h[1] for h in accepted): continue
                        displaced=[h for h in alternative if h[1]&g[1]]
                        self.charge(len(alternative))
                        if loss(g)>sum(map(loss,displaced)):
                            alternative=[h for h in alternative if not h[1]&g[1]]+[g]
                            accepted.append(g);ids.append(rid)
                    added=accepted
                    alternative=tuple(alternative)
                else:
                    alternative=tuple(added)+tuple(g for g in old if g[1]&free==g[1])
                if added and sum(map(loss,alternative)) > sum(map(loss,old)):
                    self.rules_used+=len(added);self.applied_ids.update(ids)
                    return alternative
                return old

            def run(self):
                out=super().run()
                out.update(rules_instantiated=self.rules_instantiated,rules_used=self.rules_used,
                           applied_ids=sorted(self.applied_ids))
                return out
        if policy.bound not in ("hybrid","clique","disjoint","sum"):
            raise ValueError("synthesis requires a disjoint packing policy")
        return Search()


def promotion_gate(baseline, candidate):
    """Conservative automatic promotion on an independent validation split.

    Never trade certified coverage for lower cost. At tied coverage, require a
    strict reduction of charged work. Wall-clock cost must still be audited.
    """
    if baseline["count"] != candidate["count"] or not baseline["count"]:
        raise ValueError("unmatched validation summaries")
    return (candidate["exact"],-candidate["work"]) > (baseline["exact"],-baseline["work"])


def load_frozen_rules(archive, *, experimental=False):
    """Load independently checked rules; abstain from deployment if not promoted."""
    rules=tuple(Rule.parse(row) for row in archive["rules"])
    validation=archive["validation"]
    selected=validation[str(archive["selected_size"])]
    if not experimental and not promotion_gate(validation["baseline"],selected):
        return ()
    return rules
