import os
import sqlite3
import json
from pathlib import Path
from itertools import combinations

import pytest

from mlx_abstain.epistemic import CertifiedEpistemicEngine, propose
from mlx_abstain.living_brain import assess_database, read_snapshot

LEAN=os.environ.get("EPISTEMIC_LEAN")
def candidate(n,b,w,m,a=1,c=0):
    return dict(kind="modular_candidate",n=n,a=a%n,b=b%n,c=c%n,witness=w,claimed_max=m)

def parity(n,b,m,c=0):
    return dict(kind="modular_parity",n=n,b=b%n,c=c%n,claimed_max=m)

@pytest.fixture
def engine():
    if not LEAN:pytest.skip("set EPISTEMIC_LEAN to pinned Lean 4.19.0")
    return CertifiedEpistemicEngine(LEAN,timeout=180)

def test_unsupported_and_invalid_inputs():
    assert propose(parity(9,3,4)).decision["status"]=="ABSTAIN"
    assert propose(parity(10,4,5)).decision["status"]=="ABSTAIN"
    assert propose(parity(10,3,5,1)).decision["status"]=="ABSTAIN"
    assert propose(candidate(7,3,[3,3],2)).decision["status"]=="INVALID_WITNESS"
    assert propose(candidate(7,3,[7],1)).decision["status"]=="INVALID_WITNESS"
    assert propose(candidate(7,3,["3"],1)).decision["status"]=="ABSTAIN"
    assert propose({"kind":"universal_modular_conjecture","k":3}).decision["status"]=="ABSTAIN"

def test_parity_family_and_large_moduli(engine):
    ps=[parity(2,1,1),parity(100,3,50),parity(10000,5,5000),
        parity(1224,3,611),parity(80,7,40,2)]
    rs=engine.assess_many(ps)
    assert all(r["lean_verified"] and r["status"]=="PROVEN_EXACT_MAXIMUM" for r in rs)
    assert [r["claim_correct"] for r in rs]==[True,True,True,False,True]

def test_counterexample_and_no_overclaim(engine):
    w=[3,4,10,11,17,18]
    ps=[candidate(21,3,w,4),candidate(21,3,w,6),candidate(21,3,w,7),
        candidate(21,3,[0],1),candidate(21,3,[3,3],2)]
    rs=engine.assess_many(ps)
    assert [r["status"] for r in rs]==["REFUTED_UPPER_BOUND","PROVEN_LOWER_BOUND","PROVEN_LOWER_BOUND",
                                       "INVALID_WITNESS","INVALID_WITNESS"]
    assert all(r["lean_verified"] for r in rs)
    assert rs[1]["upper_bound"] is None and rs[2]["claim_correct"] is None
    assert engine.recheck(ps[0],rs[0])
    rs[0]["lower_bound"]=999
    assert not engine.recheck(ps[0],rs[0])

def test_small_exhaustive_independent_oracle(engine):
    ps=[]
    for n in range(1,10):
        for k in (2,3,4,5):
            best=[]
            for size in range(n,0,-1):
                found=next((list(w) for w in combinations(range(n),size)
                            if all((x+k*y)%n not in w for x in w for y in w)),None)
                if found is not None:
                    best=found;break
            ps.append(candidate(n,k,best,len(best)))
    rs=engine.assess_many(ps)
    assert len(rs)==36
    assert all(r["status"]=="PROVEN_EXACT_MAXIMUM" and r["claim_correct"] and r["lean_verified"] for r in rs)

def test_no_kernel_never_certifies():
    r=CertifiedEpistemicEngine("/nonexistent/lean").assess(parity(100,3,50))
    assert r["status"]=="ABSTAIN" and not r["lean_verified"]

def test_read_only_h24_bridge(tmp_path,engine):
    db=tmp_path/"hunt.db"
    with sqlite3.connect(db) as c:
        c.executescript("CREATE TABLE results(n,a,b,c,max_size,witness_json,verified);CREATE TABLE pending(n);")
        c.execute("INSERT INTO results VALUES(21,1,3,0,6,?,1)",(json.dumps([3,4,10,11,17,18]),))
        c.execute("INSERT INTO results VALUES(100,1,3,0,50,?,1)",(json.dumps(list(range(1,100,2))),))
        c.execute("INSERT INTO results VALUES(7,1,3,0,1,'[0]',1)")
        c.execute("INSERT INTO pending VALUES(91)")
    before=db.read_bytes()
    s=assess_database(db,engine,tmp_path/"out")
    assert s["rows"]==3 and s["pending_excluded"]==1 and s["python_witness_valid"]==2
    assert s["status_counts"]=={"ABSTAIN":1,"PROVEN_LOWER_BOUND":1,"PROVEN_EXACT_MAXIMUM":1}
    assert before==db.read_bytes()
    with pytest.raises(FileExistsError):assess_database(db,engine,tmp_path/"out")

def test_conjecture_audit_never_extrapolates():
    from mlx_abstain.living_brain import audit_k3,k3_prediction
    assert k3_prediction(21)==6 and k3_prediction(33)==6
    row=dict(source=dict(n=21,a=1,b=3,c=0,claimed_max=6),
             python_witness_valid=True,result=dict(status="PROVEN_LOWER_BOUND",lean_verified=True,lower_bound=6))
    summary=audit_k3([row])
    assert summary["counts"]=={"computational_agreement_not_proof":1}
    assert summary["universal_status"]=="ABSTAIN" and summary["probability_of_truth"] is None
