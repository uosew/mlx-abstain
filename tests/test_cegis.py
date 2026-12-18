import copy
from itertools import combinations
import random
import pytest
from mlx_abstain.cegis import (discover_program,verify_program,CEGISSearch,Schedule,compiled_normalize)
from mlx_abstain.meta_evolution import Problem,Policy,verify

def brute(p):
    return max(sum(w for i,w in enumerate(p.weights) if x>>i&1)
               for x in range(1<<len(p.weights)) if all(any(not x>>i&1 for i in e) for e in p.edges))

def test_cegis_semantic_feedback_and_tamper():
    p=discover_program()
    assert verify_program(p)
    assert len(p["exchange"]["iterations"])>1
    assert p["exchange"]["iterations"][-1]["counterexample"] is None
    b=copy.deepcopy(p);b["exchange"]["guard"].pop()
    with pytest.raises(ValueError):verify_program(b)

def test_normalization_preserves_every_assignment():
    es=(3,3,7,9,13,15,12)
    out=compiled_normalize(es,lambda _=1:None)
    assert len(out)<len(es)
    for x in range(16):
        assert any(e&x==e for e in es)==any(e&x==e for e in out)

def test_random_exact_certificates():
    rng=random.Random(9217);pr=discover_program()
    for n in range(3,10):
        for j in range(12):
            es=tuple(sorted(e for k in ((2,) if j%2 else (1,2,3)) for e in combinations(range(n),k) if rng.random()<.16))
            p=Problem("test","mix",tuple(rng.randint(1,7) for _ in range(n)),es)
            r=CEGISSearch(p,Policy("hybrid","hybrid","single"),150000,pr,Schedule("always","always","always")).run()
            assert r["lower"]==brute(p) and verify(p,r)["exact"]

def test_exchange_certificate_tamper():
    p=Problem("path","graph",(1,2,3),((0,1),(1,2)))
    out={"problem":p.fingerprint,"status":"EXACT","lower":4,"witness":[0,2],
         "certificate":["exchange",0,1,["bound",[]]]}
    with pytest.raises(ValueError):verify(p,out)

def test_factor_certificate_and_crossing_guard():
    p=Problem("two","graph",(1,2,3,4,5),((0,1),(2,3)))
    r=CEGISSearch(p,Policy("hybrid","hybrid","single"),150000,discover_program(),Schedule("always","never","always")).run()
    assert r["factors"] and r["lower"]==11 and verify(p,r)["exact"]
    assert r["certificate"][0]=="factor"
    bad=copy.deepcopy(r);bad["certificate"][1]=0
    with pytest.raises(ValueError):verify(p,bad)
    crossing=Problem("two","graph",p.weights,tuple(sorted(p.edges+((1,3),))))
    bad=copy.deepcopy(r);bad["problem"]=crossing.fingerprint
    with pytest.raises(ValueError):verify(crossing,bad)

def test_archive_rejects_runtime_regression():
    from mlx_abstain.cegis import load_champion
    from mlx_abstain.meta_evolution import digest
    p=discover_program()
    f={"program_id":p["id"],"schedule":{"normalize":"always","exchange":"always","factor":"never"},
       "selected":0,"promotion_on_validation":True,
       "validation":{"baseline":{"exact":10,"work":100},"0":{"exact":10,"work":99}}}
    assert load_champion(p,f) is None
    assert load_champion(p,f,experimental=True)==Schedule("always","always","never")
    a={"count":20,"exact":19,"work":200,"seconds":2}
    b={"count":20,"exact":19,"work":190,"seconds":3}
    report={"baseline":a,"cegis":b,"families":{"x":{"baseline":a,"cegis":b}},"frozen_hash":digest(f)}
    assert load_champion(p,f,report) is None
    b["seconds"]=1
    assert load_champion(p,f,report)==Schedule("always","always","never")

def test_fast_kernel_equivalence_and_charges():
    from mlx_abstain.cegis import compiled_normalize_fast
    rng=random.Random(92173)
    for n in range(2,12):
        for j in range(50):
            es=tuple(rng.randrange(1,1<<n) for _ in range(rng.randint(1,70)))
            costs=[0,0]
            def charge(i):
                def add(n=1):costs[i]+=n
                return add
            assert compiled_normalize(es,charge(0))==compiled_normalize_fast(es,charge(1))
            assert costs[0]==costs[1]
