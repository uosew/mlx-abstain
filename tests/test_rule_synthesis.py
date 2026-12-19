import copy
import random
from itertools import combinations
import pytest
from mlx_abstain.meta_evolution import Problem, Policy, verify
from mlx_abstain.rule_synthesis import (
    Rule, discover, independent_rule_check, fractional_witness,
    SynthesizedSearch, instantiate, exact_cardinality,
)

def cycle():
    return Problem("test","graph",(1,)*5,((0,1),(0,4),(1,2),(2,3),(3,4)))

def test_synthesizes_nonredundant_rule_and_roundtrip():
    p=cycle()
    rules,report=discover([p],samples=100,limit=4)
    assert report["distinct_nonredundant_rules"]>=1
    r=rules[0]
    assert r.n==5 and r.rhs==2 and r.witness==(1,2)
    assert Rule.parse(r.payload())==r
    with pytest.raises(ValueError):
        independent_rule_check(r.n,r.edges,1)
    assert instantiate(r,p,lambda _:None)

def test_rule_certificate_and_tampering():
    p=cycle()
    rule=discover([p],samples=100)[0][0]
    r=SynthesizedSearch.create(p,Policy("hybrid","hybrid","single"),100000,[rule]).run()
    assert verify(p,r)["exact"] and r["lower"]==2
    assert r["rules_used"]
    broken=copy.deepcopy(r)
    g=broken["certificate"][1][0]
    assert g[0]=="rule"
    g[2]=1
    with pytest.raises(ValueError): verify(p,broken)
    broken=copy.deepcopy(r);broken["certificate"][1][0][4]+=1
    with pytest.raises(ValueError): verify(p,broken)

def test_exhaustive_checker_matches_generator():
    rng=random.Random(384)
    for n in range(3,8):
        for _ in range(10):
            e=tuple(e for k in (2,3) for e in combinations(range(n),k) if rng.random()<.2)
            if not e: continue
            rhs=exact_cardinality(n,e)
            independent_rule_check(n,e,rhs)
            with pytest.raises(ValueError): independent_rule_check(n,e,rhs-1)

def test_no_false_premises():
    p=cycle()
    r=SynthesizedSearch.create(p,Policy("hybrid","hybrid","single"),100000,discover([p],samples=100)[0]).run()
    r["certificate"][1][0][3]=(3,5,12,24,17)
    with pytest.raises(ValueError): verify(p,r)

def test_weighted_rule_certificate():
    p=Problem("weighted","graph",(5,4,3,2,1),cycle().edges)
    rules=discover([p],samples=100)[0]
    r=SynthesizedSearch.create(p,Policy("hybrid","hybrid","single"),100000,rules,weighted=True).run()
    assert verify(p,r)["exact"] and r["lower"]==8
    # A direct proof with a weighted deduction valid for all Boolean assignments.
    proof={"problem":p.fingerprint,"status":"EXACT","lower":8,"witness":[0,2],
           "certificate":["bound",[["rule_weighted",31,2,[3,17,6,12,24],7]]]}
    assert verify(p,proof)["exact"]
    proof["certificate"][1][0][4]=8
    with pytest.raises(ValueError): verify(p,proof)

def test_promotion_gate():
    from mlx_abstain.rule_synthesis import promotion_gate, load_frozen_rules
    r=discover([cycle()],samples=100)[0][0]
    b={"count":10,"exact":9,"work":100}
    archive={"rules":[r.payload()],"selected_size":1,
             "validation":{"baseline":b,"1":{"count":10,"exact":9,"work":101}}}
    assert load_frozen_rules(archive)==()
    assert load_frozen_rules(archive,experimental=True)==(r,)
    assert promotion_gate(b,{"count":10,"exact":9,"work":99})
    assert not promotion_gate(b,{"count":10,"exact":8,"work":1})
