"""Read-only Living Brain H24 SQLite adapter for the Certified Epistemic Engine.

The database's "verified" flag means a solver result, not a Lean theorem.
This module never writes into H24 or treats agreement as an IID sample.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import time

from .epistemic import CertifiedEpistemicEngine, canonical, digest

def read_snapshot(path: Path) -> tuple[list[dict], int]:
    """Consistent read transaction; do not touch the live writer or its tables."""
    uri=path.resolve().as_uri()+"?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        rows=[dict(n=n,a=a,b=b,c=c,claimed_max=m,witness=json.loads(w))
              for n,a,b,c,m,w in db.execute(
                  "SELECT n,a,b,c,max_size,witness_json FROM results WHERE verified=1 ORDER BY n,a,b,c")]
        pending=db.execute("SELECT COUNT(*) FROM pending").fetchone()[0]
    return rows,pending

def witness_valid(row: dict) -> bool:
    try:
        n,a,b,c,m=(row[x] for x in ("n","a","b","c","claimed_max"))
        xs=row["witness"]
        if not (all(type(v) is int for v in (n,a,b,c,m)) and n>0 and
                isinstance(xs,list) and all(type(v) is int and 0<=v<n for v in xs)
                and len(xs)==m and len(set(xs))==m):
            return False
        # Independently validate recorded witness as an ordinary calculation.
        A=set(xs)
        return all((a*x+b*y+c)%n not in A for x in A for y in A)
    except (TypeError, KeyError, ValueError):
        return False

def typed_candidate(row: dict, max_witness: int = 22, *, k3_theory: bool = False) -> dict | None:
    n,a,b,c,m=(row[x] for x in ("n","a","b","c","claimed_max"))
    xs=row["witness"]
    a,b,c=a%n,b%n,c%n
    if k3_theory and (row["a"],row["b"],row["c"])==(1,3,0):
        return dict(kind="k3_bounds",n=n)
    if a==1 and n%2==0 and b%2==1 and c%2==0:
        return dict(kind="modular_parity",n=n,b=b,c=c,claimed_max=m)
    if len(xs)<=max_witness:
        return dict(kind="modular_candidate",n=n,a=a,b=b,c=c,claimed_max=m,witness=xs)
    return None

def k3_prediction(n: int) -> int:
    """Current H24 LEGGIMI.md conjecture, not a theorem."""
    if n%2==0:
        return n//2
    return max([2*(n//9) if n%9==0 else 0]+[
        (n//d)*((d+3)//5) for d in range(1,n+1) if n%d==0 and d%3!=0])

def audit_k3(records: list[dict]) -> dict:
    """Refute a conjectured maximum only with kernel-checked evidence."""
    counts=Counter()
    counterexamples=[]
    for r in records:
        x=r["source"]; d=r["result"]
        if (x["a"],x["b"],x["c"])!=(1,3,0):continue
        n=x["n"]; predicted=k3_prediction(n)
        if d["lean_verified"] and d["status"]=="PROVEN_EXACT_MAXIMUM":
            state="exact_match" if d["lower_bound"]==predicted else "formal_counterexample"
        elif d["lean_verified"] and (d.get("lower_bound",0)>predicted or
                                    (d.get("upper_bound") is not None and d["upper_bound"]<predicted)):
            state="formal_counterexample"
        elif not r["python_witness_valid"]:
            state="invalid_evidence"
        elif x["claimed_max"]>predicted:
            state="candidate_counterexample_requires_proof"
        elif x["claimed_max"]==predicted:
            state="computational_agreement_not_proof"
        else:
            state="unresolved"
        counts[state]+=1
        if "counterexample" in state:counterexamples.append(dict(n=n,predicted=predicted,state=state))
    return dict(counts=dict(counts),counterexamples=counterexamples,
                universal_status="ABSTAIN",probability_of_truth=None,
                reason="Finite adaptive research results do not prove an unbounded conjecture or supply IID truth trials.")


def assess_database(db: Path, engine: CertifiedEpistemicEngine, output: Path, *,
                    max_witness: int = 22, batch_size: int = 64, k3_theory: bool = False) -> dict:
    if not 0<=max_witness<=128 or not 1<=batch_size<=1000:
        raise ValueError("invalid batch or witness resource limit")
    if output.exists():
        raise FileExistsError("choose a new output directory; no overwrite")
    rows,pending=read_snapshot(db)
    output.mkdir(parents=True)
    # Freeze input before the first expensive proof; H24 may keep appending.
    (output/"snapshot.json").write_text(json.dumps({"rows":rows,"pending_excluded":pending,
                                                     "source_snapshot_sha256":digest(canonical(rows))},indent=2)+"\n")
    records=[]; jobs={"k3_theory":[],"parity":[],"witness":[]}
    start=time.monotonic()
    for i,row in enumerate(rows):
        ok=witness_valid(row)
        p=typed_candidate(row,max_witness,k3_theory=k3_theory) if ok else None
        r=dict(index=i,source=row,python_witness_valid=ok,typed_problem=p,
               result={"status":"ABSTAIN","lean_verified":False,
                       "reason":"invalid stored row" if not ok else ("awaiting formal verification" if p else "witness exceeds configured kernel budget")})
        records.append(r)
        if p:jobs["k3_theory" if p["kind"]=="k3_bounds" else "parity" if p["kind"]=="modular_parity" else "witness"].append((i,p))
    def checkpoint():
        target=output/"records.partial.json"
        tmp=output/"records.partial.tmp"
        tmp.write_text(json.dumps(records,indent=2)+"\n")
        tmp.replace(target)
    checkpoint()
    def run_group(batch, label: str):
        result=engine.assess_many([p for _,p in batch],source_path=output/f"{label}.lean",
                                  audit_path=output/f"{label}.audit.json")
        # A failed batch never certifies any of its members. Optionally bisect to
        # isolate expensive cases; failed attempts remain preserved.
        if len(batch)>1 and any(x["status"]=="ABSTAIN" and
                               x.get("reason")=="formal verification unavailable or failed" for x in result):
            mid=len(batch)//2
            run_group(batch[:mid],label+"_a")
            run_group(batch[mid:],label+"_b")
        else:
            for (i,p),d in zip(batch,result):records[i]["result"]=d
            checkpoint()
    for group,items in jobs.items():
        for j in range(0,len(items),batch_size):
            label=f"{group}_{j//batch_size:03d}"
            run_group(items[j:j+batch_size],label)
            print(f"{label}: {min(j+batch_size,len(items))}/{len(items)}",flush=True)
    summary=dict(rows=len(rows),pending_excluded=pending,source_snapshot_sha256=digest(canonical(rows)),
                 python_witness_valid=sum(r["python_witness_valid"] for r in records),
                 status_counts=dict(Counter(r["result"]["status"] for r in records)),
                 exact_claim_agrees=sum(r["result"]["status"]=="PROVEN_EXACT_MAXIMUM" and r["result"]["lower_bound"]==r["source"]["claimed_max"] for r in records),
                 exact_claim_disagrees=sum(r["result"]["status"]=="PROVEN_EXACT_MAXIMUM" and r["result"]["lower_bound"]!=r["source"]["claimed_max"] for r in records),
                 k3_theory_enabled=k3_theory,
                 lean_verified=sum(r["result"]["lean_verified"] for r in records),
                 by_family={},max_witness=max_witness,elapsed_seconds=time.monotonic()-start,
                 iid_audit=False,scope="finite snapshot; no probability of a universal conjecture",
                 k3_conjecture=audit_k3(records))
    for b in sorted(set(r["source"]["b"] for r in records)):
        summary["by_family"][str(b)]=dict(Counter(r["result"]["status"] for r in records if r["source"]["b"]==b))
    (output/"records.json").write_text(json.dumps(records,indent=2)+"\n")
    summary["records_sha256"]=hashlib.sha256((output/"records.json").read_bytes()).hexdigest()
    (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (output/"records.partial.json").unlink()
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True,type=Path)
    p.add_argument("--lean",required=True)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--max-witness",type=int,default=22)
    p.add_argument("--batch-size",type=int,default=64)
    p.add_argument("--timeout",type=float,default=120)
    p.add_argument("--k3-theory",action="store_true",help="use universal K3 interval and CRT certificates for K3 rows")
    a=p.parse_args()
    print(json.dumps(assess_database(a.db,CertifiedEpistemicEngine(a.lean,timeout=a.timeout),a.output,
                                    max_witness=a.max_witness,batch_size=a.batch_size,k3_theory=a.k3_theory),indent=2))

if __name__=="__main__":
    main()
