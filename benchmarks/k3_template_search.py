"""Model-independent finite template search for the modular K3 conjecture.

The integer-coefficient template is an upper-bound strategy, not an
exact solution for general n. Integer-weight certificates are exported
to the independently kernel-checked Lean verifier. No solver trust.
"""
from __future__ import annotations
from collections import Counter
import argparse
import json
from pathlib import Path
import math
import time

# Discovered by deleting dispensable elements in an infeasible
# three-colour configuration on [-13,13] minus zero.
SEED_TEMPLATE=(-13,-12,-10,-7,-4,-3,-1,2,3,5,6,8,9,11)
BASE=dict(Counter(k*x for x in SEED_TEMPLATE for k in (1,-2,4)))
# Candidate proposed by LP column generation and rounded to integers.
OPT=dict([(-52,21),(-40,21),(-28,21),(-22,39),(-18,5),(-16,57),
          (-13,25),(-12,25),(-10,64),(-7,61),(-6,11),(-4,80),
          (-3,24),(-1,64),(2,69),(3,18),(5,55),(6,21),(8,71),
          (9,6),(11,43),(12,10),(14,50),(20,45),(24,16),(26,27),
          (32,27),(44,27)])

def certify(weights: dict[int,int], target: int):
    """Exhaustive branch and bound with explicit proof tree, or fail."""
    if not weights or any(type(k) is not int or type(w) is not int or k==0 or w<=0
                          for k,w in weights.items()):raise ValueError("positive integer weights on nonzero integer coefficients required")
    V=sorted(weights);I={v:i for i,v in enumerate(V)};W=[weights[v] for v in V]
    E={}
    for x in V:
        for y in V:
            z=x+3*y
            if z in I:
                e=sum(1<<I[v] for v in set((x,y,z)))
                E[e]=(x,y)
    E=dict(sorted(E.items()))
    full=(1<<len(V))-1;nodes=0;forces=0
    def wt(mask):
        s=0
        while mask:
            b=mask&-mask;mask-=b;s+=W[b.bit_length()-1]
        return s
    def search(S,R,w):
        nonlocal nodes,forces
        nodes+=1
        if w+wt(R)<=target:return ("bound",)
        forced={}
        for e,(x,y) in E.items():
            if e&~(S|R):continue
            a=e&~S
            if not a:return ("conflict",x,y)
            if a&(a-1)==0:forced[a]=(x,y)
        for b in forced:R&=~b
        if w+wt(R)<=target:t=("bound",)
        else:
            if w>target:raise ValueError("target refuted", [v for i,v in enumerate(V) if S>>i&1])
            b=max((1<<i for i in range(len(V)) if (R>>i)&1),
                  key=lambda b:(sum(1 for e in E if e&b and e&~(S|R)==0),W[b.bit_length()-1]))
            t=("split",V[b.bit_length()-1],search(S|b,R^b,w+W[b.bit_length()-1]),search(S,R^b,w))
        for b,(x,y) in reversed(list(forced.items())):
            t=("force",V[b.bit_length()-1],x,y,t);forces+=1
        return t
    t=search(0,full,0)
    return t,dict(nodes=nodes,force_nodes=forces,edges=len(E),coefficient_count=len(V),
                  weight_sum=sum(W),upper=target,ratio=target/sum(W))

def verify(weights,target,tree):
    """Deliberately simple independent set-based checker."""
    stack=[(set(),set(),tree)];nodes=0
    while stack:
        yes,no,t=stack.pop();nodes+=1
        typ=t[0]
        if typ=="bound":
            if len(t)!=1 or sum(w for x,w in weights.items() if x not in no)>target:raise AssertionError("invalid bound leaf")
        elif typ=="conflict":
            _,x,y=t
            if not {x,y,x+3*y}<=yes:raise AssertionError("invalid conflict")
        elif typ=="force":
            _,v,x,y,rest=t
            if not {x,y,x+3*y}<=yes|{v}:raise AssertionError("invalid force")
            stack.append((yes,no|{v},rest))
        elif typ=="split":
            _,v,a,b=t;stack.extend([(yes|{v},no,a),(yes,no|{v},b)])
        else:raise ValueError(typ)
    return nodes

def lean_term(t):
    typ=t[0]
    if typ=="bound":return "Cert.bound"
    if typ=="conflict":return f"Cert.conflict ({t[1]}) ({t[2]})"
    if typ=="force":return f"Cert.force ({t[1]}) ({t[2]}) ({t[3]}) ({lean_term(t[4])})"
    if typ=="split":return f"Cert.split ({t[1]}) ({lean_term(t[2])}) ({lean_term(t[3])})"
    raise ValueError(typ)

def chunked_proof(name, weights, target, tree, core, chunk=100):
    """Emit small independent kernel computations, composing them by rewrites."""
    code=[core,"namespace K3Search","set_option maxRecDepth 8192",
          "set_option maxHeartbeats 0"]
    tag=f"{name}Weights"
    code.append(f"def {tag} : List (Int × Nat) := ["+", ".join(f"(({x}), {w})" for x,w in sorted(weights.items()))+"]")
    def count(t):
        if t[0]=="split":return 1+count(t[2])+count(t[3])
        if t[0]=="force":return 1+count(t[4])
        return 1
    def lst(xs):return "["+", ".join(f"({x})" for x in xs)+"]"
    serial=0
    def go(t,ys,ns):
        nonlocal serial
        i=serial;serial+=1
        nm=f"{name}Tree{i}"; th=f"{name}Checked{i}"
        args=f"{tag} {target} {lst(ys)} {lst(ns)}"
        if count(t)<=chunk:
            code.extend([f"def {nm} : Cert := {lean_term(t)}",
                         f"theorem {th} : check {args} {nm} = true := by decide"])
        elif t[0]=="split":
            _,v,a,b=t; an,ah=go(a,[v]+ys,ns);bn,bh=go(b,ys,[v]+ns)
            code.extend([f"def {nm} : Cert := Cert.split ({v}) {an} {bn}",
                         f"theorem {th} : check {args} {nm} = true := by",
                         f"  change (check {tag} {target} {lst([v]+ys)} {lst(ns)} {an} && check {tag} {target} {lst(ys)} {lst([v]+ns)} {bn}) = true",
                         f"  rw [{ah}, {bh}]","  rfl"])
        elif t[0]=="force":
            _,v,x,y,rest=t;rn,rh=go(rest,ys,[v]+ns)
            code.extend([f"def {nm} : Cert := Cert.force ({v}) ({x}) ({y}) {rn}",
                         f"theorem {th} : check {args} {nm} = true := by",
                         f"  change (({lst(ys)}.contains ({x}) || ({x} : Int) == ({v})) && ({lst(ys)}.contains ({y}) || ({y} : Int) == ({v})) && ({lst(ys)}.contains (({x})+3*({y})) || (({x} : Int)+3*({y})) == ({v})) && check {tag} {target} {lst(ys)} {lst([v]+ns)} {rn}) = true",
                         f"  rw [{rh}]","  decide"])
        else:raise AssertionError(t)
        return nm,th
    root,proof=go(tree,[],[])
    code.extend([f"theorem {name}Upper (f : Int → Bool) (hf : eqFree f) : mass {tag} f ≤ {target} :=",
                 f"  certified {tag} {target} {root} {proof} f hf",
                 f"#print axioms {name}Upper","end K3Search"])
    return "\n".join(code)+"\n"

def mod_bound(n,weights,target):
    """If every coefficient is a unit, double counting gives this universal bound."""
    if n<=0 or any(math.gcd(n,x)!=1 for x in weights):return None
    return target*(n-1)//sum(weights.values())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    summary={}
    core=Path(__file__).with_name("k3_certificate_core.lean").read_text()
    for name,W,M in [("baseline",BASE,13),("optimized",OPT,298)]:
        t0=time.monotonic();tree,stats=certify(W,M);stats["independent_checker_nodes"]=verify(W,M,tree)
        stats["seconds"]=time.monotonic()-t0
        stats["weights"]=sorted(W.items())
        (a.out/f"{name}.json").write_text(json.dumps({"weights":sorted(W.items()),"target":M,"tree":tree})+"\n")
        (a.out/f"{name}.lean").write_text(chunked_proof(name,W,M,tree,core))
        summary[name]=stats
    (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps({k:{a:b for a,b in v.items() if a!="weights"} for k,v in summary.items()},indent=2))
if __name__=="__main__":main()
