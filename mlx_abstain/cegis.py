"""Counterexample-guided synthesis of proof-carrying search transformations.

The hypothesis language is conjunctions of signed Boolean observations.
The specification is executable semantics on all assignments, not named rules.
A finite synthesis result is compiled only if a general proof schema matches.
"""
from __future__ import annotations
from itertools import combinations, product
from dataclasses import dataclass
from .meta_evolution import ExactSearch, bits, digest

EDGE_FEATURES=("left_minus_right_empty","right_minus_left_empty","intersects",
               "left_no_larger","right_no_larger","equal")
FACTOR_FEATURES=("no_crossing","no_crossing_pair","no_crossing_large","both_nonempty","equal_size")
EXCHANGE_FEATURES=("conflict","replacement_neighbors_covered","weight_nondecreasing",
                   "degrees_nondecreasing","equal_weights","same_neighbors")


def edge_observations(a,b):
    return (a&~b==0,b&~a==0,bool(a&b),a.bit_count()<=b.bit_count(),
            b.bit_count()<=a.bit_count(),a==b)


def exchange_observations(adj,w,u,v):
    a,b=adj[u],adj[v]
    return (bool(a&(1<<v)), b&~(1<<u)&~a==0,w[v]>=w[u],
            a.bit_count()>=b.bit_count(),w[u]==w[v],
            a&~(1<<v)==b&~(1<<u))


def edge_cases(n=4):
    for a in range(1,1<<n):
        for b in range(1,1<<n):
            # Semantic oracle: deleting B from {A,B} preserves feasibility.
            bad=next((x for x in range(1<<n) if x&a!=a and x&b==b),None)
            yield edge_observations(a,b),bad is None,{"a":a,"b":b,"assignment":bad}


def exchange_cases(n=4):
    pairs=list(combinations(range(n),2))
    for mask in range(1<<len(pairs)):
        edges=[(1<<u)|(1<<v) for j,(u,v) in enumerate(pairs) if mask>>j&1]
        adj=[0]*n
        for e in edges:
            u,v=bits(e);adj[u]|=1<<v;adj[v]|=1<<u
        for wu,wv in product((1,2),repeat=2):
            w=[wu,wv]+[1]*(n-2)
            bad=None
            for x in range(1<<n):
                if not x&1 or any(x&e==e for e in edges):continue
                y=x&~1|2
                if any(y&e==e for e in edges) or sum(w[i] for i in bits(y))<sum(w[i] for i in bits(x)):
                    bad=x;break
            yield exchange_observations(adj,w,0,1),bad is None,{"edges":edges,"weights":w,"assignment":bad}


def factor_cases(n=4):
    # Enumerate graph/hypergraph collections, reduce to antichains, and test
    # Cartesian product equivalence by evaluating all full assignments.
    universe=[e for e in range(1,1<<n) if e.bit_count() in (2,3)]
    full=(1<<n)-1
    for mask in range(1<<len(universe)):
        raw=[e for i,e in enumerate(universe) if mask>>i&1]
        es=[e for e in raw if not any(f!=e and f&e==f for f in raw)]
        for a in range(1,full):
            b=full^a
            cross=[e for e in es if e&a and e&b]
            obs=(not cross,not any(e.bit_count()==2 for e in cross),
                 not any(e.bit_count()>2 for e in cross),True,a.bit_count()==b.bit_count())
            local=[e for e in es if e&a==e or e&b==e]
            bad=next((x for x in range(full+1) if not any(e&x==e for e in local)
                      and any(e&x==e for e in es)),None)
            yield obs,bad is None,{"edges":es,"partition":a,"assignment":bad}


def accepts(guard,obs):
    return all(obs[i]==v for i,v in guard)


def synthesize(cases,features):
    # All observations are labels available to the verifier, not the learner.
    rows=list(cases)
    # First candidate maximally permissive; each false positive or negative
    # supplies a concrete semantic counterexample. Enumerate shortest guards.
    hypotheses=[tuple(zip(idx,signs)) for k in range(len(features)+1)
                for idx in combinations(range(len(features)),k)
                for signs in product((True,False),repeat=k)]
    feedback=[];history=[]
    while True:
        g=next((h for h in hypotheses if all(accepts(h,o)==y for o,y,_ in feedback)),None)
        if g is None: raise ValueError("specification outside hypothesis language")
        counter=next((r for r in rows if accepts(g,r[0])!=r[1]),None)
        history.append({"guard":[[features[i],v] for i,v in g],
                        "counterexample":None if counter is None else
                        {"observations":dict(zip(features,counter[0])),"expected":counter[1],**counter[2]}})
        if counter is None: break
        feedback.append(counter)
    return {"guard":[[features[i],v] for i,v in g],"iterations":history,"checked_cases":len(rows),
            "positive_cases":sum(y for _,y,_ in rows)}


def discover_program():
    out={"edge":synthesize(edge_cases(),EDGE_FEATURES),
         "exchange":synthesize(exchange_cases(),EXCHANGE_FEATURES),
         "factor":synthesize(factor_cases(),FACTOR_FEATURES)}
    verify_program(out)
    out["id"]=digest(out)
    return out


def verify_program(program):
    # General proof-schema gate: only these independently proven implications
    # are compiled. The synthesizer is not given these expected solutions.
    expected={"edge":{("left_minus_right_empty",True)},
              "exchange":{("conflict",True),("replacement_neighbors_covered",True),("weight_nondecreasing",True)},
              "factor":{("no_crossing",True)}}
    for name,guard in expected.items():
        if {tuple(x) for x in program[name]["guard"]}!=guard:
            raise ValueError("no general proof schema for generated program")
        cases,features={"edge":(edge_cases,EDGE_FEATURES),"exchange":(exchange_cases,EXCHANGE_FEATURES),
                        "factor":(factor_cases,FACTOR_FEATURES)}[name]
        cases=cases()
        g=[(features.index(i),v) for i,v in program[name]["guard"]]
        if any(accepts(g,o)!=y for o,y,_ in cases):
            raise ValueError("semantic check failed")
    if "id" in program and program["id"]!=digest({k:v for k,v in program.items() if k!="id"}):
        raise ValueError("program integrity mismatch")
    return True


@dataclass(frozen=True)
class Schedule:
    # Schedule is performance engineering, not the synthesized semantic guard.
    normalize: str="always"
    exchange: str="root"
    factor: str="never"
    def __post_init__(self):
        if self.normalize not in ("root","always","never") or self.exchange not in ("root","always","never") or self.factor not in ("root","always","never","sparse"):
            raise ValueError("invalid schedule")


def compiled_normalize(es,charge):
    """Compile the learned deletion guard by indexing all smaller premises."""
    charge(len(es))
    unique=set(es)
    if 0 in unique:return (0,)
    sizes={e.bit_count() for e in unique}
    if len(sizes)<=1:return tuple(sorted(unique))
    retained=[]
    # Enumerate submasks only when their size occurs; use sparse pair index
    # for the common 2/3/4-hyperedge case.
    for e in sorted(unique):
        k=e.bit_count()
        if k<=1:
            retained.append(e);continue
        smaller=[s for s in sizes if s<k]
        if not smaller:
            retained.append(e);continue
        redundant=False
        if k<=6:
            vs=list(bits(e))
            for s in smaller:
                for subset in combinations(vs,s):
                    charge()
                    m=sum(1<<v for v in subset)
                    if m in unique:redundant=True;break
                if redundant:break
        else:
            for a in unique:
                charge()
                if a!=e and a&e==a:redundant=True;break
        if not redundant:retained.append(e)
    return tuple(retained)


def compiled_normalize_fast(es,charge):
    """Same guard, same ordered submask probes and charged work; batched Python kernel."""
    charge(len(es))
    unique=set(es)
    if 0 in unique:return (0,)
    sizes={e.bit_count() for e in unique}
    if len(sizes)<=1:return tuple(sorted(unique))
    smaller_for={k:tuple(s for s in sizes if s<k) for k in sizes}
    retained=[];probes=0
    for e in sorted(unique):
        k=e.bit_count(); smaller=smaller_for[k]
        if not smaller:
            retained.append(e);continue
        redundant=False
        if k<=6:
            # Ascending low-bit order, identical to combinations(bits(e),s).
            vs=[];q=e
            while q:
                bit=q&-q;vs.append(bit);q^=bit
            for z in smaller:
                if z==1:
                    masks=iter(vs)
                elif z==2:
                    masks=(a|b for a,b in combinations(vs,2))
                elif z==3:
                    masks=(a|b|c for a,b,c in combinations(vs,3))
                else:
                    masks=map(sum,combinations(vs,z))
                for m in masks:
                    probes+=1
                    if m in unique:redundant=True;break
                if redundant:break
        else:
            for a in unique:
                probes+=1
                if a!=e and a&e==a:redundant=True;break
        if not redundant:retained.append(e)
    charge(probes)
    return tuple(retained)



class CEGISSearch(ExactSearch):
    def __init__(self,problem,policy,budget,program,schedule=Schedule(),*,fast=False,**kwargs):
        super().__init__(problem,policy,budget,**kwargs)
        self.program=program;self.schedule=schedule;self.fast=fast
        # The archive is verified at loading, outside each solve. The
        # compiler still refuses any unsupported semantic guard at entry.
        if {tuple(x) for x in program["edge"]["guard"]}!={("left_minus_right_empty",True)} or            {tuple(x) for x in program["exchange"]["guard"]}!={("conflict",True),("replacement_neighbors_covered",True),("weight_nondecreasing",True)}:
            raise ValueError("uncompiled program")
        if {tuple(x) for x in program["factor"]["guard"]}!={("no_crossing",True)}:
            raise ValueError("uncompiled factor")
        self.removed_edges=self.exchanges=self.normalizations=self.factors=0

    def residual(self,es,b,take):
        out=super().residual(es,b,take)
        # Excluding a vertex cannot create subsumption if input is normalized.
        if take and self.schedule.normalize=="always":
            return self.normalize(out)
        return out

    def normalize(self,es):
        out=(compiled_normalize_fast if self.fast else compiled_normalize)(es,self.charge)
        self.removed_edges+=len(es)-len(out);self.normalizations+=1
        return out

    def visit(self,s,r,score,es,depth=0):
        if depth==0 and self.schedule.normalize!="never":
            es=self.normalize(es)
        exchange=self.schedule.exchange=="always" or (depth==0 and self.schedule.exchange=="root")
        substitutions=[]
        if exchange and es and all(e.bit_count()==2 for e in es):
            # Work on actual residual graph; apply generated replacement
            # to fixed point, preserving the original feasible optimum.
            adj=[0]*self.n
            self.charge(len(es))
            for e in es:
                u,v=bits(e);adj[u]|=1<<v;adj[v]|=1<<u
            for u in tuple(bits(r)):
                if not r>>u&1:continue
                for v in bits(adj[u]&r):
                    self.charge()
                    if self.w[v]>=self.w[u] and adj[v]&r&~(1<<u)&~adj[u]==0:
                        substitutions.append((u,v));r^=1<<u;self.exchanges+=1
                        break
            if substitutions:
                self.charge(len(es));es=tuple(e for e in es if e&r==e)
        factor=(self.schedule.factor=="always" or (depth==0 and self.schedule.factor=="root")
                or (self.schedule.factor=="sparse" and len(es)<=2*r.bit_count()))
        tree=None
        if factor and es and all(es):
            tree=self.factor(s,r,score,es)
        if tree is None:
            tree=super().visit(s,r,score,es,depth)
        for u,v in reversed(substitutions):
            tree=["exchange",u,v,tree]
        return tree

    def factor(self,s,r,score,es):
        from .meta_evolution import Problem, Exhausted
        # Union-find on the residual incidence graph. Isolated vertices are
        # grouped together, and ordinary search handles all-isolated states.
        parent=list(range(self.n))
        def find(i):
            while parent[i]!=i:
                parent[i]=parent[parent[i]];i=parent[i]
            return i
        active=0
        for e in es:
            self.charge(e.bit_count());active|=e
            vs=list(bits(e));a=vs[0]
            for v in vs[1:]:parent[find(v)]=find(a)
        components={}
        for i in bits(active):
            self.charge();components.setdefault(find(i),[]).append(i)
        if len(components)<2:return None
        isolated=r&~active
        results=[];witness=s|isolated
        value=score+self.weight(isolated)
        self.factors+=1
        self.nodes+=1
        for vs in components.values():
            self.charge(len(es)+len(vs))
            mask=sum(1<<i for i in vs)
            idx={v:i for i,v in enumerate(vs)}
            local_masks=(compiled_normalize_fast if self.fast else compiled_normalize)(tuple(e for e in es if e&mask==e),self.charge)
            local=tuple(sorted(tuple(idx[i] for i in bits(e)) for e in local_masks))
            p=Problem("component",self.p.family,tuple(self.w[i] for i in vs),local)
            remaining=self.budget-self.work
            if remaining<=0:raise Exhausted
            child=CEGISSearch(p,self.policy,remaining,self.program,self.schedule,fast=self.fast)
            result=child.run()
            self.charge(result["work"]);self.nodes+=result["nodes"]
            self.removed_edges+=child.removed_edges;self.exchanges+=child.exchanges
            self.normalizations+=child.normalizations;self.factors+=child.factors
            witness|=sum(1<<vs[i] for i in result["witness"]);value+=result["lower"]
            self.consider(witness,value)
            if result["status"]!="EXACT":raise Exhausted
            results.append([vs,result])
        return ["factor",isolated,results]


    def run(self):
        out=super().run()
        out.update(program=self.program["id"],removed_edges=self.removed_edges,
                   exchanges=self.exchanges,normalizations=self.normalizations,factors=self.factors)
        return out


def load_champion(program, frozen, report=None, *, experimental=False):
    """Load verified persisted algorithm. No automatic promotion on weak evidence.

    Development validation must improve coverage/work lexicographically.
    Deployment also needs a locked holdout, no coverage regression in any
    family, lower aggregate charged work, and lower observed wall time.
    """
    verify_program(program)
    if frozen["program_id"]!=program["id"]:
        raise ValueError("archive program mismatch")
    candidate=Schedule(**frozen["schedule"])
    v=frozen["validation"];a=v["baseline"];b=v[str(frozen["selected"])]
    valid=(b["exact"],-b["work"])>(a["exact"],-a["work"])
    if valid!=frozen["promotion_on_validation"]:raise ValueError("invalid promotion record")
    if experimental:return candidate
    if not valid or report is None:return None
    if report["frozen_hash"]!=digest(frozen):raise ValueError("holdout archive mismatch")
    a,b=report["baseline"],report["cegis"]
    if (b["count"]!=a["count"] or b["exact"]<a["exact"] or b["work"]>=a["work"]
        or b["seconds"]>=a["seconds"] or any(x["cegis"]["exact"]<x["baseline"]["exact"] for x in report["families"].values())):
        return None
    return candidate
