import copy
import itertools
import json
import random

import pytest

from mlx_abstain.meta_evolution import (
    Archive, BASELINE, STRONG_BASELINE, GRAMMAR, Policy, Problem,
    ExactSearch, mutate, combine, verify,
)


def brute(p):
    best=0
    for m in range(1<<len(p.weights)):
        S={i for i in range(len(p.weights)) if m>>i&1}
        if not any(set(e)<=S for e in p.edges):
            best=max(best,sum(p.weights[i] for i in S))
    return best


def test_random_exact_certificates():
    r=random.Random(9683)
    for k in range(40):
        n=r.randint(3,10)
        es={tuple(sorted(r.sample(range(n),r.randint(1,min(n,4))))) for _ in range(2*n)}
        p=Problem(str(k),"test",tuple(r.randint(1,8) for _ in range(n)),tuple(sorted(es)))
        expected=brute(p)
        variants=[BASELINE,STRONG_BASELINE,Policy(**{a:r.choice(b) for a,b in GRAMMAR.items()})]
        for pol in variants:
            got=ExactSearch(p,pol,300000).run()
            assert got["status"]=="EXACT" and got["lower"]==expected
            assert verify(p,got)["exact"]


def test_resume_archive_and_hash(tmp_path):
    p=tmp_path/"archive.jsonl"
    a=Archive(p)
    a.append({"kind":"seed","policy":BASELINE.id})
    a.append({"kind":"child","policy":STRONG_BASELINE.id})
    assert Archive(p).records==a.records
    rows=p.read_text().splitlines();d=json.loads(rows[0]);d["policy"]="forged"
    rows[0]=json.dumps(d);p.write_text("\n".join(rows)+"\n")
    with pytest.raises(ValueError):Archive(p)


def test_tampering_and_timeout():
    p=Problem("p","f",(3,4,8),((0,1),(1,2)))
    r=ExactSearch(p,STRONG_BASELINE,100000).run()
    assert verify(p,r)["exact"]
    bad=copy.deepcopy(r);bad["certificate"]=["bound",[["clique",7]]]
    with pytest.raises(ValueError):verify(p,bad)
    bad=copy.deepcopy(r);bad["certificate"]=["force",1,["bound",[]]]
    with pytest.raises(ValueError):verify(p,bad)
    bad=copy.deepcopy(r);bad["lower"]+=1
    with pytest.raises(ValueError):verify(p,bad)
    x=ExactSearch(p,BASELINE,1).run()
    assert x["status"]=="ABSTAIN" and not verify(p,x)["exact"]
    assert "certificate" not in x


def test_mutations_are_typed_and_deterministic():
    a=random.Random(21);b=random.Random(21)
    for _ in range(50):
        assert mutate(BASELINE,a)==mutate(BASELINE,b)
        assert combine(BASELINE,STRONG_BASELINE,a)==combine(BASELINE,STRONG_BASELINE,b)
    with pytest.raises(ValueError):Policy(branch="exec()")


def test_cross_split_commitments(tmp_path):
    from benchmarks.meta_evolution_100 import freeze,load_split
    out=tmp_path/"run";freeze(out)
    tr,va,te=[load_split(out,k) for k in ("train","validation","holdout")]
    assert len(te)==100 and len({p.fingerprint for p in tr+va+te})==132
    assert "set_packing" not in {p.family for p in tr+va}
    assert sum(p.family=="set_packing" for p in te)==20
    f=out/"holdout.json";rows=json.loads(f.read_text());rows[0]["weights"][0]+=1
    f.write_text(json.dumps(rows))
    with pytest.raises(ValueError):load_split(out,"holdout")

def test_dual_and_incremental_rules_against_brute():
    r=random.Random(27451)
    for k in range(25):
        n=r.randint(4,10)
        es={tuple(sorted(r.sample(range(n),r.randint(2,min(n,4))))) for _ in range(3*n)}
        p=Problem(str(k),"test",tuple(r.randint(1,8) for _ in range(n)),tuple(sorted(es)))
        pol=Policy("hybrid","dual","incremental_multi","exclude",1)
        got=ExactSearch(p,pol,300000).run()
        assert got["status"]=="EXACT" and got["lower"]==brute(p)
        assert verify(p,got)["exact"]
    p=Problem("p","f",(3,4,8),((0,1),(1,2)))
    r=ExactSearch(p,BASELINE,100000).run()
    bad=copy.deepcopy(r);bad["certificate"]=["bound",[["dual",3,4],["dual",6,4]]]
    with pytest.raises(ValueError):verify(p,bad)

def test_recover_development_policy_only(tmp_path):
    from dataclasses import asdict
    from mlx_abstain.meta_evolution import reusable_policies
    a=Archive(tmp_path/"arc")
    for p in (BASELINE,STRONG_BASELINE):
        a.append({"kind":"candidate","id":p.id,"policy":asdict(p)})
    a.append({"kind":"validation","id":BASELINE.id,"score":[1,-100,-10]})
    a.append({"kind":"validation","id":STRONG_BASELINE.id,"score":[2,-200,-10]})
    a.append({"kind":"holdout","id":BASELINE.id,"score":[100,-1,-1]})
    assert reusable_policies(a,1)==(STRONG_BASELINE,)
