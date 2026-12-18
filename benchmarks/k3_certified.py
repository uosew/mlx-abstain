"""Reproducible typed K3 audit: generated moduli and optional H24 snapshot.

Synthetic instances are distinct, not IID measurements of truth. Real
solver rows are checked independently but their claimed maxima are not
treated as formal upper bounds. The kernel proves each bound.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import random
import time

from mlx_abstain.epistemic import CertifiedEpistemicEngine, canonical
from mlx_abstain.living_brain import read_snapshot

SEED=20261218

def synthetic():
    r=random.Random(SEED)
    ns=list(range(1,65))
    ns+=r.sample(list(range(65,1800,2)),236)
    ns+=r.sample(list(range(66,2500,2)),100)
    ns+=r.sample([n for n in range(65,3000,2) if n%3==0 and n%9 and n not in ns],64)
    rows=[dict(kind="k3_bounds",n=n) for n in ns]
    rows.extend(dict(kind="k3_restricted_nine",n=9*h) for h in r.sample(list(range(1,200,2)),36))
    assert len(rows)==len(set(map(canonical,rows)))==500
    return rows

def valid_bits(n, xs):
    if len(set(xs))!=len(xs) or any(type(x) is not int or not 0<=x<n for x in xs):return False
    m=sum(1<<x for x in xs); full=(1<<n)-1
    for y in xs:
        t=3*y%n
        shifted=((m<<t)|(m>>(n-t)))&full
        if shifted&m:return False
    return True

def oracle(p):
    n=p["n"]
    if p["kind"]=="k3_restricted_nine":
        return 2*(n//9),[x for x in range(n) if x%9 in (1,2)]
    if n%2==0:return n//2,list(range(1,n,2))
    choices=[(n//d*((d+3)//5),d) for d in range(1,n+1) if n%d==0 and d%3]
    if n%9==0:choices.append((2*(n//9),9))
    m,d=max(choices,key=lambda p:p[0])
    if d==9:A={1,2}
    else:
        L=(d+3)//5
        t=next(t for t in range(d) if (3*t)%d==L)
        A={(t+i)%d for i in range(L)}
    return m,[x for x in range(n) if x%d in A]

def exact_small(n, restricted=False):
    domain=[x for x in range(n) if not restricted or x%3]
    for m in range(len(domain),-1,-1):
        for xs in itertools.combinations(domain,m):
            if valid_bits(n,xs):return m
    raise AssertionError("empty set must be feasible")

def run(lean,out,db=None,batch_size=128):
    out.mkdir(parents=True,exist_ok=False)
    synt=synthetic()
    actual=[]; pending=None
    if db is not None:
        raw,pending=read_snapshot(db)
        actual=[x for x in raw if (x["a"],x["b"],x["c"])==(1,3,0)]
    allp={canonical(p):p for p in synt+[dict(kind="k3_bounds",n=x["n"]) for x in actual]}
    results={}
    engine=CertifiedEpistemicEngine(lean,timeout=240)
    t0=time.monotonic()
    keys=list(allp)
    for i in range(0,len(keys),batch_size):
        ids=keys[i:i+batch_size]
        rr=engine.assess_many([allp[k] for k in ids],source_path=out/f"batch_{i//batch_size:02}.lean",
                               audit_path=out/f"batch_{i//batch_size:02}.audit.json")
        results.update(zip(ids,rr))
        print(f"kernel {min(i+batch_size,len(keys))}/{len(keys)}",flush=True)
    rec=[]
    for p in synt:
        d=results[canonical(p)]
        lb,w=oracle(p)
        ok=d.get("lean_verified",False) and d.get("lower_bound")==lb and len(w)==lb and valid_bits(p["n"],w)
        brute=exact_small(p["n"],p["kind"]=="k3_restricted_nine") if p["n"]<=14 else None
        if brute is not None:ok=ok and lb<=brute<=d["upper_bound"]
        if p["kind"]=="k3_restricted_nine":ok=ok and all(x%3 for x in w) and d["upper_bound"]==lb
        rec.append(dict(problem=p,result=d,oracle_lower=lb,oracle_witness_valid=valid_bits(p["n"],w),
                        exhaustive_maximum=brute,match=bool(ok)))
    observed=[]
    for x in actual:
        d=results[canonical(dict(kind="k3_bounds",n=x["n"]))]
        valid=valid_bits(x["n"],x["witness"]) and len(x["witness"])==x["claimed_max"]
        ok=valid and d.get("lean_verified",False) and d["lower_bound"]<=x["claimed_max"]<=d["upper_bound"]
        observed.append(dict(source=x,result=d,valid_witness=valid,inside_certified_interval=bool(ok),
                             formula_matches_solver=x["claimed_max"]==d.get("lower_bound")))
    def stats(rr):
        return dict(Counter(x["result"]["status"] for x in rr))
    s=dict(seed=SEED,synthetic_count=len(rec),synthetic_matches=sum(x["match"] for x in rec),
           synthetic_status_counts=stats(rec),small_exhaustive_cases=sum(x["exhaustive_maximum"] is not None for x in rec),
           real_k3_rows=len(observed),real_valid_witnesses=sum(x["valid_witness"] for x in observed),
           real_inside_certified_interval=sum(x["inside_certified_interval"] for x in observed),
           real_formula_matches_solver=sum(x["formula_matches_solver"] for x in observed),
           real_status_counts=stats(observed),h24_pending_total_excluded=pending,
           distinct_kernel_problems=len(keys),kernel_verified=sum(d["lean_verified"] for d in results.values()),
           elapsed_seconds=time.monotonic()-t0,universal_upper_formula_proven=False,
           note="A formal interval is not a probability; H24 solver rows are adaptive, not IID.")
    for name,obj in [("synthetic.json",rec),("h24_private.json",observed)]:
        raw=json.dumps(obj,indent=2).encode()+b"\n";(out/name).write_bytes(raw)
        s[name+"_sha256"]=hashlib.sha256(raw).hexdigest()
    (out/"summary.json").write_text(json.dumps(s,indent=2)+"\n")
    print(json.dumps(s,indent=2),flush=True)
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--lean",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--db",type=Path)
    p.add_argument("--batch-size",type=int,default=128)
    a=p.parse_args();s=run(a.lean,a.out,a.db,a.batch_size)
    if s["synthetic_matches"]!=500 or s["kernel_verified"]!=s["distinct_kernel_problems"]:raise SystemExit(1)
