"""Model-independent evolution of exact weighted conflict-search algorithms.

Policies are data, not executable generated code. Every exact answer has a
replayable certificate; interrupted searches abstain. No MLX device needed.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from pathlib import Path
import math
import random
import time
from typing import Iterable


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj) -> str:
    return sha256(canonical(obj).encode()).hexdigest()


def bits(mask: int):
    while mask:
        b = mask & -mask
        yield b.bit_length() - 1
        mask ^= b


@dataclass(frozen=True)
class Problem:
    name: str
    family: str
    weights: tuple[int, ...]
    edges: tuple[tuple[int, ...], ...]

    def __post_init__(self):
        if not self.weights or any(type(w) is not int or w <= 0 for w in self.weights):
            raise ValueError("positive integer weights required")
        n = len(self.weights)
        if any(not e or tuple(sorted(set(e))) != e or
               any(type(i) is not int or not 0 <= i < n for i in e) for e in self.edges):
            raise ValueError("canonical nonempty edges required")
        if tuple(sorted(set(self.edges))) != self.edges:
            raise ValueError("canonical edge list required")

    @property
    def fingerprint(self):
        return digest({"weights": self.weights, "edges": self.edges})

    def payload(self):
        return asdict(self)

    @staticmethod
    def parse(d):
        return Problem(d["name"], d["family"], tuple(d["weights"]),
                       tuple(tuple(e) for e in d["edges"]))


@dataclass(frozen=True)
class Policy:
    branch: str = "degree"
    bound: str = "sum"
    greed: str = "single"
    direction: str = "include"
    frequency: int = 1

    def __post_init__(self):
        for k, options in GRAMMAR.items():
            if getattr(self, k) not in options:
                raise ValueError(f"invalid policy {k}")

    @property
    def id(self):
        return digest(asdict(self))[:16]


GRAMMAR = {
    "branch": ("degree", "pair", "weight", "cost", "hybrid", "minimum"),
    "bound": ("sum", "disjoint", "clique", "hybrid", "dual"),
    "greed": ("single", "multi", "swap", "incremental", "incremental_multi"),
    "direction": ("include", "exclude"),
    "frequency": (1, 2, 4),
}
BASELINE = Policy()
STRONG_BASELINE = Policy("hybrid", "hybrid", "multi", "include", 1)


def mutate(p: Policy, rng: random.Random) -> Policy:
    d = asdict(p)
    key = rng.choice(tuple(GRAMMAR))
    d[key] = rng.choice([v for v in GRAMMAR[key] if v != d[key]])
    return Policy(**d)


def combine(a: Policy, b: Policy, rng: random.Random) -> Policy:
    return Policy(**{k: rng.choice((getattr(a, k), getattr(b, k))) for k in GRAMMAR})


class Exhausted(Exception):
    pass


class ExactSearch:
    def __init__(self, problem: Problem, policy: Policy, budget: int, *, certificate=True):
        if type(budget) is not int or budget <= 0:
            raise ValueError("positive integer budget required")
        self.p, self.policy, self.budget = problem, policy, budget
        self.w = problem.weights
        self.n = len(self.w)
        self.full = (1 << self.n) - 1
        self.original = tuple(sum(1 << i for i in e) for e in problem.edges)
        self.incident = tuple(tuple(e for e in self.original if e & (1<<i)) for i in range(self.n))
        self.work = self.nodes = 0
        self.best = 0
        self.witness = 0
        self.want_cert = certificate

    def charge(self, n=1):
        self.work += n
        if self.work > self.budget:
            self.work = self.budget
            raise Exhausted

    def weight(self, m):
        self.charge(m.bit_count())
        return sum(self.w[i] for i in bits(m))

    def feasible(self, m):
        self.charge(len(self.original))
        return not any(e & m == e for e in self.original)

    def degrees(self, es):
        deg = [0] * self.n
        pairs = [0] * self.n
        self.charge(sum(e.bit_count() for e in es))
        for e in es:
            for i in bits(e):
                deg[i] += 1
                pairs[i] += e.bit_count() == 2
        return deg, pairs

    def consider(self, mask, score):
        if score > self.best:
            self.best, self.witness = score, mask

    def seed(self):
        deg, pairs = self.degrees(self.original)
        variants = [lambda i: (self.w[i]/(1+deg[i]), self.w[i], -i)]
        if self.policy.greed in ("multi", "swap", "incremental_multi"):
            variants.extend([lambda i: (self.w[i], -deg[i], -i),
                             lambda i: (-pairs[i], -deg[i], self.w[i], -i),
                             lambda i: (self.w[i]/(1+pairs[i]), -deg[i], -i)])
        for rank in variants:
            m = 0
            self.charge(self.n * max(1, math.ceil(math.log2(max(2, self.n)))))
            for i in sorted(range(self.n), key=rank, reverse=True):
                trial = m | (1 << i)
                if self.policy.greed in ("incremental","incremental_multi"):
                    # m is already feasible, so only newly incident edges can fail.
                    self.charge(len(self.incident[i]))
                    ok = not any(e & trial == e for e in self.incident[i])
                else:
                    ok = self.feasible(trial)
                if ok: m = trial
            self.consider(m, self.weight(m))
        if self.policy.greed == "swap":
            # Safe deterministic one-out / greedy re-fill local search.
            for i in tuple(bits(self.witness)):
                m = self.witness & ~(1 << i)
                for j in sorted(range(self.n), key=variants[0], reverse=True):
                    if not (m >> j & 1) and self.feasible(m | (1 << j)):
                        m |= 1 << j
                self.consider(m, self.weight(m))

    def residual(self, es, b, take):
        self.charge(len(es))
        if take:
            return tuple(e & ~b for e in es)
        return tuple(e for e in es if not e & b)

    def groups(self, es, r, depth):
        """Return upper-bound deductions with disjoint clique/edge groups."""
        mode = self.policy.bound
        if mode == "sum" or depth % self.policy.frequency:
            return ()
        groups = []
        free = r
        if mode == "dual":
            capacity = list(self.w)
            self.charge(len(es))
            ordered = []
            for e in es:
                self.charge(e.bit_count())
                ordered.append((min(self.w[i] for i in bits(e)), -e.bit_count(), e))
            self.charge(len(ordered)*max(1,math.ceil(math.log2(max(2,len(ordered))))))
            for _, _, e in sorted(ordered,reverse=True):
                vs=list(bits(e));self.charge(len(vs))
                a=min(capacity[i] for i in vs)
                if a:
                    groups.append(("dual",e,a))
                    for i in vs:capacity[i]-=a
            return tuple(groups)
        if mode in ("clique", "hybrid"):
            adj = [0] * self.n
            self.charge(len(es))
            for e in es:
                if e.bit_count() == 2:
                    i, j = bits(e)
                    adj[i] |= 1 << j
                    adj[j] |= 1 << i
            while free:
                self.charge(free.bit_count())
                i = max(bits(free), key=lambda x: ((adj[x] & free).bit_count(), self.w[x], -x))
                g = 1 << i
                possible = adj[i] & free
                while possible:
                    self.charge(possible.bit_count())
                    j = max(bits(possible), key=lambda x: ((adj[x] & possible).bit_count(), self.w[x], -x))
                    g |= 1 << j
                    possible &= adj[j]
                if g.bit_count() > 1:
                    groups.append(("clique", g))
                free &= ~g
            free = r
            for _, g in groups:
                free &= ~g
        if mode in ("disjoint", "hybrid"):
            # Greedy weighted set-packing of residual forbidden edges.
            eligible = []
            self.charge(len(es))
            for e in es:
                if e and e & free == e and e.bit_count() >= 2:
                    self.charge(e.bit_count())
                    eligible.append((min(self.w[i] for i in bits(e)), e))
            self.charge(len(eligible) * max(1, math.ceil(math.log2(max(2, len(eligible))))))
            for _, e in sorted(eligible, reverse=True):
                if e & free == e:
                    groups.append(("edge", e))
                    free &= ~e
        return tuple(groups)

    def visit(self, s, r, score, es, depth=0):
        self.nodes += 1
        self.charge()
        forced = 0
        self.charge(len(es))
        for e in es:
            if not e:
                return ["conflict"]
            if e & (e-1) == 0:
                forced |= e
        if forced:
            r &= ~forced
            self.charge(len(es))
            es = tuple(e for e in es if not e & forced)
        self.consider(s, score)
        # Vertices absent from residual constraints are always safe to add.
        active = 0
        self.charge(len(es))
        for e in es: active |= e
        isolated = r & ~active
        if isolated:
            s |= isolated
            r &= ~isolated
            score += self.weight(isolated)
            self.consider(s, score)
        cap = score + self.weight(r)
        groups = ()
        if cap > self.best and r:
            groups = self.groups(es, r, depth)
            for group in groups:
                typ,g=group[:2]
                if typ=="dual":
                    cap-=group[2]
                elif typ in ("rule","rule_weighted"):
                    cap-=group[4]
                else:
                    self.charge(g.bit_count())
                    ws = [self.w[i] for i in bits(g)]
                    cap -= (sum(ws)-max(ws)) if typ == "clique" else min(ws)
        if cap <= self.best or not r:
            tree = ["bound", [list(g) for g in groups]]
        else:
            deg, pair = self.degrees(es)
            p = self.policy.branch
            def rank(i):
                w, d, q = self.w[i], deg[i], pair[i]
                if p == "degree": return d, w, -i
                if p == "pair": return q, d, w, -i
                if p == "weight": return w, q, d, -i
                if p == "cost": return (d+2*q)/(1+w), d, -i
                if p == "minimum": return -d, w, -i
                return d+3*q, w, -i
            self.charge(r.bit_count())
            i = max(bits(r), key=rank)
            b = 1 << i
            if self.policy.direction == "include":
                a = self.visit(s|b, r^b, score+self.w[i], self.residual(es,b,True), depth+1)
                z = self.visit(s, r^b, score, self.residual(es,b,False), depth+1)
            else:
                z = self.visit(s, r^b, score, self.residual(es,b,False), depth+1)
                a = self.visit(s|b, r^b, score+self.w[i], self.residual(es,b,True), depth+1)
            tree = ["split", i, a, z]
        if isolated: tree = ["add_isolated", isolated, tree]
        if forced: tree = ["force", forced, tree]
        return tree

    def run(self):
        start = time.perf_counter()
        tree = None
        try:
            self.seed()
            tree = self.visit(0, self.full, 0, self.original)
        except Exhausted:
            pass
        out = {"problem": self.p.fingerprint, "policy": self.policy.id,
               "status": "EXACT" if tree is not None else "ABSTAIN",
               "lower": self.best, "witness": list(bits(self.witness)),
               "work": self.work, "nodes": self.nodes,
               "seconds": time.perf_counter()-start}
        if self.want_cert and tree is not None: out["certificate"] = tree
        return out



def _contains_residual_premise(allowed, residual, index):
    """Set-based implication query; independently enumerate small subsets."""
    if len(allowed)<=6:
        from itertools import combinations
        return any(frozenset(s) in index for k in range(len(allowed)+1)
                   for s in combinations(allowed,k))
    return any(f<=allowed for f in residual)


def verify(problem: Problem, result: dict, *, require_certificate=True):
    """Independent set-based checker; no search engine logic is trusted.

    An isolated-add rule is dominance (not a forced membership claim).
    It preserves the optimum since all weights are positive.
    """
    if result.get("problem") != problem.fingerprint:
        raise ValueError("problem mismatch")
    w = problem.weights
    n = len(w)
    U = set(range(n))
    E = [set(e) for e in problem.edges]
    witness = result["witness"]
    A = set(witness)
    if (type(result["lower"]) is not int or result["lower"]<0 or
        any(type(i) is not int for i in witness) or len(witness) != len(A) or not A <= U or
        any(e <= A for e in E) or sum(w[i] for i in A) != result["lower"]):
        raise ValueError("invalid lower witness")
    if result["status"] == "ABSTAIN":
        if "certificate" in result: raise ValueError("unexpected certificate on abstention")
        return {"exact": False, "checked_nodes": 0}
    if result["status"] != "EXACT" or "certificate" not in result:
        if not require_certificate and result["status"] == "EXACT":
            return {"exact": False,"checked_nodes": 0}
        raise ValueError("exact result needs a certificate")
    target = result["lower"]
    stack = [(set(), U, result["certificate"])]
    count = 0
    while stack:
        yes, rem, node = stack.pop()
        count += 1
        if not isinstance(node, (tuple,list)) or not node:
            raise ValueError("malformed certificate")
        residual = [e-yes for e in E if e <= yes|rem]
        typ = node[0]
        if typ == "conflict":
            if len(node)!=1 or set() not in residual: raise ValueError("false conflict")
        elif typ == "force":
            _, mask, child = node
            F = set(bits(mask)) if type(mask) is int and mask > 0 else set()
            if not F or not F <= rem or any({i} not in residual for i in F):
                raise ValueError("false force")
            stack.append((yes, rem-F, child))
        elif typ == "add_isolated":
            _, mask, child = node
            I = set(bits(mask)) if type(mask) is int and mask > 0 else set()
            if not I or not I <= rem:
                raise ValueError("false isolated dominance")
            # A normalized residual may omit supersets. An incident edge is
            # harmless only if an unaffected residual premise implies it.
            incident=[e for e in residual if e&I]
            if incident:
                index={frozenset(e) for e in residual}
                if any(not _contains_residual_premise(e-I,residual,index) for e in incident):
                    raise ValueError("false isolated dominance")
            stack.append((yes|I, rem-I, child))
        elif typ == "factor":
            _, mask, parts = node
            I=set(bits(mask)) if type(mask) is int and mask>=0 else None
            if I is None or not I<=rem or not isinstance(parts,(list,tuple)) or len(parts)<2:
                raise ValueError("invalid factorization")
            covered=set(I);premises=[];cap=sum(w[i] for i in yes|I)
            for vertices, result in parts:
                V=set(vertices)
                if (not V or len(V)!=len(vertices) or any(type(i) is not int for i in vertices)
                    or sorted(V)!=list(vertices) or not V<=rem or V&covered):
                    raise ValueError("invalid factor partition")
                covered|=V
                local=[e for e in residual if e<=V]
                # Independently canonicalize to the minimal antichain; the
                # search may have omitted only redundant supersets.
                local=sorted({tuple(sorted(e)) for e in local if not any(f<e for f in local)})
                idx={v:i for i,v in enumerate(vertices)}
                p=Problem("component",problem.family,tuple(w[i] for i in vertices),
                          tuple(sorted(tuple(idx[i] for i in e) for e in local)))
                audited=verify(p,result)
                if not audited["exact"]:raise ValueError("uncertified factor")
                count+=audited["checked_nodes"]
                cap+=result["lower"];premises.extend(map(set,local))
            if covered!=rem or any(not any(f<=e for f in premises) for e in residual):
                raise ValueError("crossing factor constraint")
            if cap>target:raise ValueError("insufficient factor bound")
        elif typ == "exchange":
            _, u, v, child = node
            if (type(u) is not int or type(v) is not int or u==v or
                u not in rem or v not in rem or w[v]<w[u] or {u,v} not in residual):
                raise ValueError("invalid exchange")
            # Any feasible solution containing u can substitute v for u.
            # Check against unnormalized original residual premises.
            index={frozenset(e) for e in residual}
            for e in residual:
                if v in e and u not in e:
                    preimage=(e-{v})|{u}
                    if not _contains_residual_premise(preimage,residual,index):
                        raise ValueError("false exchange preimage")
            stack.append((yes,rem-{u},child))
        elif typ == "split":
            _, i, a, z = node
            if type(i) is not int or i not in rem: raise ValueError("invalid split")
            stack.extend([(yes|{i}, rem-{i}, a),(yes,rem-{i},z)])
        elif typ == "bound":
            _, groups = node
            cap = sum(w[i] for i in yes|rem)
            used = set()
            dual=any(g[0]=="dual" for g in groups)
            if dual and any(g[0]!="dual" for g in groups):raise ValueError("mixed incompatible bounds")
            capacity={i:w[i] for i in rem}
            for group in groups:
                typ,mask=group[:2]
                G = set(bits(mask)) if type(mask) is int and mask > 0 else set()
                if typ=="dual":
                    if len(group)!=3 or type(group[2]) is not int or group[2]<=0 or G not in residual or not G<=rem:
                        raise ValueError("false fractional packing")
                    a=group[2]
                    for i in G:
                        capacity[i]-=a
                        if capacity[i]<0:raise ValueError("dual capacity exceeded")
                    cap-=a
                    continue
                if len(G)<2 or not G<=rem or G&used: raise ValueError("invalid packing")
                used |= G
                if typ == "clique":
                    if any({i,j} not in residual for i in G for j in G if i<j):
                        raise ValueError("false clique")
                    cap -= sum(w[i] for i in G)-max(w[i] for i in G)
                elif typ in ("rule","rule_weighted"):
                    from .rule_synthesis import independent_rule_check, MAX_VERTICES
                    if len(group)!=5 or len(G)>MAX_VERTICES:
                        raise ValueError("malformed synthesized bound")
                    _, _, rhs, masks, loss = group
                    if not isinstance(masks,(list,tuple)) or not masks or any(type(m) is not int or m<=0 for m in masks):
                        raise ValueError("malformed synthesized premises")
                    premises=[set(bits(m)) for m in masks]
                    if any(e not in residual or not e<=G for e in premises):
                        raise ValueError("false synthesized premise")
                    index={v:i for i,v in enumerate(sorted(G))}
                    independent_rule_check(len(G),[tuple(index[i] for i in e) for e in premises],rhs)
                    if typ == "rule_weighted":
                        from itertools import combinations
                        optimum=max(sum(w[i] for i in subset)
                                    for k in range(len(G)+1) for subset in combinations(sorted(G),k)
                                    if not any(e<=set(subset) for e in premises))
                        expected=sum(w[i] for i in G)-optimum
                    else:
                        expected=sum(sorted(w[i] for i in G)[:len(G)-rhs])
                    if type(loss) is not int or loss!=expected:
                        raise ValueError("false synthesized deduction")
                    cap-=loss
                elif typ == "edge":
                    if G not in residual: raise ValueError("false edge packing")
                    cap -= min(w[i] for i in G)
                else: raise ValueError("unknown group")
            if cap>target: raise ValueError("insufficient bound")
        else:
            raise ValueError("unknown certificate node")
    return {"exact": True,"checked_nodes": count}


class Archive:
    """Append-only, hash-linked algorithm record. No holdout feedback."""
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.records = []
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                r = json.loads(line)
                expected = self.records[-1]["hash"] if self.records else None
                if r["prev"] != expected or digest({k:v for k,v in r.items() if k!="hash"}) != r["hash"]:
                    raise ValueError("broken archive chain")
                self.records.append(r)
    def append(self, data):
        if "hash" in data or "prev" in data: raise ValueError("reserved archive fields")
        row = dict(data, prev=self.records[-1]["hash"] if self.records else None)
        row["hash"] = digest(row)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(canonical(row)+"\n")
            f.flush()
        self.records.append(row)
        return row

def reusable_policies(archive: Archive, limit=3) -> tuple[Policy, ...]:
    """Recover typed strategies selected by previous development scores only.

    This enables later runs to start from a retained skill rather than zero.
    Never reads held-out test outcomes. The caller must use a genuinely
    fresh holdout to measure cumulative generalization.
    """
    if type(limit) is not int or limit<=0:raise ValueError("positive seed limit")
    candidates={}
    scores={}
    for row in archive.records:
        if row.get("kind")=="candidate":
            pol=Policy(**row["policy"])
            if pol.id!=row["id"]:raise ValueError("policy id mismatch")
            candidates[pol.id]=pol
        elif row.get("kind")=="validation" and row["id"] in candidates:
            scores[row["id"]]=tuple(row["score"])
    return tuple(candidates[i] for i in sorted(scores,key=lambda i:(scores[i],i),reverse=True)[:limit])
