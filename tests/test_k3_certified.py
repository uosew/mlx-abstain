import os
from pathlib import Path
import pytest
from mlx_abstain.epistemic import CertifiedEpistemicEngine, propose
from mlx_abstain.living_brain import typed_candidate, k3_prediction, audit_k3

LEAN=os.environ.get("EPISTEMIC_LEAN")
def test_k3_typed_boundary():
    for p in ({"kind":"k3_bounds","n":0},{"kind":"k3_bounds","n":True},
              {"kind":"k3_bounds","n":"9"},{"kind":"k3_restricted_nine","n":18},
              {"kind":"k3_restricted_nine","n":7},{"kind":"k3_bounds","n":9,"proof":"sorry"}):
        assert propose(p).decision["status"]=="ABSTAIN"
    row=dict(n=655,a=1,b=3,c=0,witness=[],claimed_max=131)
    assert typed_candidate(row,k3_theory=True)=={"kind":"k3_bounds","n":655}
    assert propose({"kind":"k3_bounds","n":655}).decision["lower_bound"]==131

@pytest.mark.skipif(not LEAN,reason="pinned Lean required")
def test_k3_symbolic_certificates(tmp_path):
    e=CertifiedEpistemicEngine(LEAN,timeout=240)
    ns=[1,3,5,7,9,15,21,27,63,131,655,2_000_000,999_999_999]
    ps=[dict(kind="k3_bounds",n=n) for n in ns]+[dict(kind="k3_restricted_nine",n=63)]
    rs=e.assess_many(ps,source_path=tmp_path/"proof.lean",audit_path=tmp_path/"audit.json")
    assert all(r["lean_verified"] for r in rs)
    assert [r["lower_bound"] for r in rs[:11]]==[k3_prediction(n) for n in ns[:11]]
    assert all(r["status"]=="PROVEN_EXACT_MAXIMUM" for r in rs[:7])
    assert rs[7]["status"]=="PROVEN_BOUNDS"
    assert (rs[10]["lower_bound"],rs[10]["upper_bound"])==(131,218)
    assert rs[-1]["status"]=="PROVEN_RESTRICTED_MAXIMUM" and rs[-1]["lower_bound"]==14
    assert rs[8]["lower_bound"]==18  # restricted 14 is NOT the unrestricted maximum.
    import json
    a=json.loads((tmp_path/"audit.json").read_text())
    assert a["verified"] and "k3_formula_lower" in a["axiom_audit"] and "k3_crt_exact" in a["axiom_audit"]

def test_missing_kernel_fails_closed():
    r=CertifiedEpistemicEngine("/nonexistent/lean").assess({"kind":"k3_bounds","n":655})
    assert r["status"]=="ABSTAIN" and not r["lean_verified"]

def test_no_extrapolation():
    row=dict(source=dict(n=655,a=1,b=3,c=0,claimed_max=131),python_witness_valid=True,
             result=dict(status="PROVEN_BOUNDS",lean_verified=True,lower_bound=131,upper_bound=218))
    x=audit_k3([row])
    assert x["universal_status"]=="ABSTAIN" and x["probability_of_truth"] is None
