import os
from pathlib import Path
import shutil
import subprocess
import pytest
from mlx_abstain import CertifiedEpistemicEngine
from mlx_abstain.epistemic import propose, canonical, digest

LEAN=os.environ.get("EPISTEMIC_LEAN") or shutil.which("lean")
requires_lean=pytest.mark.skipif(not LEAN,reason="Lean 4.19.0 not installed")


def audit(n=149,**kw):
    p=dict(kind="zero_failure_audit",n=n,errors=0,risk_num=2,risk_den=100,
           alpha_num=5,alpha_den=100,iid_attested=True,frozen_attested=True,
           prespecified_attested=True,labels_attested=True)
    p.update(kw);return p


def test_no_lean_no_certification():
    g=CertifiedEpistemicEngine("/nonexistent/lean")
    x=g.assess(dict(kind="arithmetic",op="add_eq",a=2,b=2,c=4))
    assert x["status"]=="ABSTAIN" and not x["lean_verified"]


def test_unmodeled_and_injection_rejected():
    assert propose(dict(kind="real world",claim="all future events")).decision["status"]=="ABSTAIN"
    p=dict(kind="arithmetic",op="add_eq",a="2\naxiom false : False",b=2,c=4)
    assert propose(p).theorem is None
    assert propose(dict(kind="partition",weights=[0,5])).theorem is None
    assert propose(dict(kind="partition",weights=[True,5])).theorem is None


def test_assumptions_no_certificate():
    for k in ("iid_attested","frozen_attested","prespecified_attested","labels_attested"):
        pr=propose(audit(**{k:False}));assert pr.theorem is None
    assert propose(audit(errors=1)).theorem is None


@requires_lean
def test_exact_partition_and_alternatives():
    g=CertifiedEpistemicEngine(LEAN)
    x=g.assess(dict(kind="partition",weights=[980,10,7,3]))
    assert x["lean_verified"] and x["status"]=="EXACT_PROBABILITY"
    assert x["probability"]=={"numerator":49,"denominator":50}
    assert x["residual"]=={"numerator":1,"denominator":50}
    assert [a["mass"] for a in x["categories"]]==[980,10,7,3]


@requires_lean
def test_true_false_risk_boundary(tmp_path):
    g=CertifiedEpistemicEngine(LEAN)
    rows=g.assess_many([dict(kind="arithmetic",op="gcd_eq",a=12,b=9,c=3),
                         dict(kind="arithmetic",op="mul_eq",a=6,b=7,c=41),
                         audit(148),audit(149)],source_path=tmp_path/"proof.lean",audit_path=tmp_path/"audit.json")
    assert [x["status"] for x in rows]==["PROVEN_TRUE","PROVEN_FALSE","ABSTAIN","STATISTICAL_GUARANTEE"]
    assert all(x["lean_verified"] for x in rows)
    # Tampering with a theorem on a closed arithmetic claim must fail the kernel.
    s=(tmp_path/"proof.lean").read_text().replace("theorem case_0000 : (Nat.gcd 12 9 = 3)","theorem case_0000 : (Nat.gcd 12 9 = 4)")
    assert s!=(tmp_path/"proof.lean").read_text()
    f=tmp_path/"tamper.lean";f.write_text(s)
    r=subprocess.run([str(Path(LEAN).resolve()),str(f)],capture_output=True,text=True,timeout=60)
    assert r.returncode!=0


@requires_lean
def test_tampering_semantics_rejected():
    g=CertifiedEpistemicEngine(LEAN)
    p=dict(kind="partition",weights=[98,1,1])
    r=g.assess(p)
    assert g.recheck(p,r)
    r["probability"]={"numerator":99,"denominator":100}
    # Rehashing a forged result does not make it certified.
    r["certificate"]["decision_sha256"]=digest(canonical({k:v for k,v in r.items() if k!="certificate"}))
    assert not g.recheck(p,r)


@requires_lean
def test_kernel_audit_rejects_sorry(monkeypatch):
    import mlx_abstain.epistemic as e
    original=e.propose
    def malicious_compiler(p):
        pr=original(p)
        pr.theorem="theorem {name} : False := by sorry"
        return pr
    monkeypatch.setattr(e,"propose",malicious_compiler)
    r=e.CertifiedEpistemicEngine(LEAN).assess(dict(kind="arithmetic",op="add_eq",a=1,b=1,c=2))
    assert r["status"]=="ABSTAIN" and not r["lean_verified"]


@requires_lean
def test_audit_adapter_fixed_gate():
    g=CertifiedEpistemicEngine(LEAN)
    attest=dict(iid_attested=True,frozen_attested=True,prespecified_attested=True,labels_attested=True)
    r=g.audit_gate([True]*149+[False]*20,[True]*149+[False]*20,**attest)
    assert r["status"]=="STATISTICAL_GUARANTEE" and r["observed_n"]==149
    assert r["total_rows"]==169
    assert g.audit_gate([True]*149,[True]*148+[False],**attest)["status"]=="ABSTAIN"


@requires_lean
def test_gate_audit_binding():
    g=CertifiedEpistemicEngine(LEAN)
    flags=dict(iid_attested=True,frozen_attested=True,prespecified_attested=True,labels_attested=True)
    accepted=[True]*149+[False]
    correct=[True]*149+[False]
    r=g.audit_gate(accepted,correct,**flags)
    assert g.recheck_gate_audit(accepted,correct,r,**flags)
    assert not g.recheck_gate_audit(accepted,[True]*150,r,**flags)
