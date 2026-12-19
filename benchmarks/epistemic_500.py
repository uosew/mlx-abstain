"""Fixed-seed independent synthetic problems, independent reference oracles.

500 distinct typed problems across predetermined strata. Not open-ended LLM
questions, real-world independent evidence, or an accuracy claim outside scope.
"""
import argparse
from collections import Counter
import hashlib
import itertools
import json
import math
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import random
import time
import numpy as np
from scipy.stats import beta
from mlx_abstain.epistemic import CertifiedEpistemicEngine, canonical, fraction_object

SEED=20261218


def split_rng(i,attempt=0):
    return random.Random(int(hashlib.sha256(f"{SEED}:{i}:{attempt}".encode()).hexdigest(),16))


def make_case(i,r):
    if i<100:
        op=["add_eq","mul_eq","gcd_eq","mod_eq","le"][i%5]
        a=r.randint(0,1000);b=r.randint(1,1000)
        v={"add_eq":lambda:a+b,"mul_eq":lambda:a*b,"gcd_eq":lambda:math.gcd(a,b),
           "mod_eq":lambda:a%b,"le":lambda:a*b}[op]()
        c=v if r.random()<.5 else (v-1 if v>0 and r.random()<.5 else v+1)
        return dict(kind="arithmetic",op=op,a=a,b=b,c=c)
    if i<150:
        # Some high-certainty models, others broad. Exact 98% example fixed.
        if i==100:return dict(kind="partition",weights=[980,10,7,3])
        k=r.randint(2,7)
        w=[r.randint(1,100) for _ in range(k)]
        if i%2==0:w[0]*=100
        return dict(kind="partition",weights=w)
    if i<200:return dict(kind="urn",good=r.randint(2,30),bad=r.randint(2,30))
    if i<250:return dict(kind="independent_pair",**{k:r.randint(1,100) for k in ("good1","bad1","good2","bad2")})
    if i<300:
        s=r.randint(3,12)
        return dict(kind="dice",sides=s,threshold=r.randint(4,2*s+1))
    if i<350:return dict(kind="conditional",joint_weights=[r.randint(1,1000) for _ in range(4)])
    if i<450:
        # Exact boundary stress: choose a sample size either side of the
        # minimum zero-error sample size. No test labels used to tune policy.
        rn,rd=r.choice([(1,100),(2,100),(3,100),(5,100),(1,20),(1,10),(1,50)])
        an,ad=r.choice([(1,20),(1,100),(1,10),(1,50)])
        boundary=math.ceil(math.log(an/ad)/math.log1p(-rn/rd))
        n=max(1,boundary+r.randint(-20,25))
        p=dict(kind="zero_failure_audit",n=n,errors=0,risk_num=rn,risk_den=rd,
               alpha_num=an,alpha_den=ad,iid_attested=True,frozen_attested=True,
               prespecified_attested=True,labels_attested=True)
        if i==350:p.update(n=148,risk_num=2,risk_den=100,alpha_num=5,alpha_den=100)
        if i==351:p.update(n=149,risk_num=2,risk_den=100,alpha_num=5,alpha_den=100)
        if i>410 and i%2==0:p["errors"]=r.randint(1,min(3,p["n"]))
        elif i>430:p[r.choice(["iid_attested","frozen_attested","prespecified_attested","labels_attested"])]=False
        return p
    # Deliberately malformed/underdetermined — expect fail-closed, not a proof.
    j=i%5
    if j==0:return dict(kind="partition",weights=[0,r.randint(1,9999)])
    if j==1:return dict(kind="arithmetic",op="mod_eq",a=r.randint(1,9999),b=0,c=1)
    if j==2:return dict(kind="unsupported",claim=f"unknown empirical fact {r.getrandbits(64)}")
    if j==3:return dict(kind="dice",sides=3,threshold=r.randint(9,9999))
    return dict(kind="arithmetic",op=f"invalid_{r.getrandbits(64)}",a=1,b=2,c=3)


def cases():
    ps=[];seen=set()
    for i in range(500):
        attempt=0
        while True:
            p=make_case(i,split_rng(i,attempt));key=canonical(p)
            if key not in seen:break
            attempt+=1
        seen.add(key);ps.append(p)
    return ps


def oracle(p,i):
    # Independent reference, including enumeration rather than model mass
    # formulas for urn, dice, and independent pair; probability via Fraction.
    if i>=450:return ("ABSTAIN",None)
    k=p["kind"]
    if k=="arithmetic":
        a,b,c=p["a"],p["b"],p["c"]
        # gcd by trial divisors gives an independent small-integer oracle.
        gcd=lambda:max(x for x in range(1,b+1) if b%x==0 and a%x==0)
        v={"add_eq":lambda:sum((a,b))==c,"mul_eq":lambda:sum([a]*b)==c,
           "gcd_eq":lambda:gcd()==c,"mod_eq":lambda:divmod(a,b)[1]==c,
           "le":lambda:sum([a]*b)<=c}[p["op"]]()
        return ("PROVEN_TRUE" if v else "PROVEN_FALSE",None)
    if k=="zero_failure_audit":
        if p["errors"] or not all(p[x] for x in ("iid_attested","frozen_attested","prespecified_attested","labels_attested")):
            return ("ABSTAIN",None)
        # Exact rational oracle uses iterative multiplication, not integer
        # cross-multiplication expression emitted by the compiler.
        null_good=1-Fraction(p["risk_num"],p["risk_den"])
        q=math.prod(itertools.repeat(null_good,p["n"]))
        return ("STATISTICAL_GUARANTEE" if q<=Fraction(p["alpha_num"],p["alpha_den"]) else "ABSTAIN",q)
    if k=="partition":
        w=p["weights"];pr=[Fraction(v,sum(w)) for v in w]
    elif k=="urn":
        balls=[1]*p["good"]+[0]*p["bad"]
        cnt=Counter(2-(a+b) for a,b in itertools.permutations(balls,2))
        pr=[Fraction(cnt[i],sum(cnt.values())) for i in range(3)]
    elif k=="independent_pair":
        a=[1]*p["good1"]+[0]*p["bad1"];b=[1]*p["good2"]+[0]*p["bad2"]
        cnt=Counter((0 if x else 2)+(0 if y else 1) for x,y in itertools.product(a,b))
        pr=[Fraction(cnt[i],sum(cnt.values())) for i in range(4)]
    elif k=="dice":
        scores=[sum(x) for x in itertools.product(range(1,p["sides"]+1),repeat=2)]
        t=p["threshold"];pr=[Fraction(sum(s>=t for s in scores),len(scores)),
                             Fraction(scores.count(t-1),len(scores)),Fraction(sum(s<t-1 for s in scores),len(scores))]
    elif k=="conditional":
        w=p["joint_weights"];joint=[Fraction(v,sum(w)) for v in w];e=joint[0]+joint[1]
        pr=[joint[0]/e,joint[1]/e]
    else:raise AssertionError(k)
    return ("EXACT_PROBABILITY",pr)


def monte_carlo():
    # Entirely separate simulation, not training data or evidence of any real
    # model's IID behavior. Each row independent binomial sample of n trials.
    rng=np.random.default_rng(SEED+1);n=149;N=200000
    probabilities=[Fraction(1,100),Fraction(2,100),Fraction(3,100),Fraction(5,100),Fraction(1,10)]
    out=[]
    for p in probabilities:
        zeros=int((rng.binomial(n,float(p),size=N)==0).sum())
        exact=(1-p)**n
        # simultaneous 99% descriptive CP intervals (Bonferroni across rows; not Lean-certified)
        tail=.01/(2*len(probabilities))
        lo=0. if zeros==0 else float(beta.ppf(tail,zeros,N-zeros+1))
        hi=1. if zeros==N else float(beta.ppf(1-tail,zeros+1,N-zeros))
        out.append(dict(true_error=fraction_object(p),audit_n=n,repeated_audits=N,zero_failures=zeros,
            observed_rate=zeros/N,exact_rate=fraction_object(exact),exact_rate_decimal=float(exact),
            simultaneous_99_interval=[lo,hi],exact_inside_interval=lo<=float(exact)<=hi,
            true_null=p>=Fraction(2,100),theoretical_false_certification_at_most_5=bool(exact<=Fraction(5,100)) if p>=Fraction(2,100) else None))
    # For exact 98% / 95% the boundary is n=149 (n=148 fails).
    return {"protocol":"synthetic IID Bernoulli audit; exact probability computed from stipulated distribution; CI descriptive only",
            "rows":out,"n148_exact":float(Fraction(98,100)**148),"n149_exact":float(Fraction(98,100)**149)}


def write_report(payload,out):
    records=payload["records"]
    index=[]
    for start in range(0,len(records),50):
        name=f"epistemic_cases_{start:03d}_{min(start+49,len(records)-1):03d}.json"
        data=json.dumps(records[start:start+50],separators=(",",":"),allow_nan=False)+"\n"
        (out/name).write_text(data)
        index.append(dict(file=name,sha256=hashlib.sha256(data.encode()).hexdigest(),n=len(records[start:start+50])))
    summary={k:v for k,v in payload.items() if k!="records"}
    summary["records_files"]=index
    (out/"epistemic_500.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")


def run(lean,out):
    out.mkdir(parents=True,exist_ok=True)
    ps=cases()
    start=time.monotonic()
    engine=CertifiedEpistemicEngine(lean,timeout=600)
    results=engine.assess_many(ps,source_path=out/"epistemic_certificates.lean",audit_path=out/"epistemic_kernel_audit.json")
    runtime=time.monotonic()-start
    records=[]
    for i,(p,result) in enumerate(zip(ps,results)):
        status,value=oracle(p,i)
        ok=result["status"]==status
        if status=="EXACT_PROBABILITY":
            got=[Fraction(v["probability"]["numerator"],v["probability"]["denominator"]) for v in result.get("categories",[])]
            ok &= got==value
            if got:
                ok &= sum(got)==1 and result["probability"]==fraction_object(value[0]) and result["residual"]==fraction_object(1-value[0])
        if value is not None and p["kind"]=="zero_failure_audit":
            ok &= result.get("null_boundary_false_certification")==fraction_object(value)
        if status!="ABSTAIN":ok &= result["lean_verified"]
        if status=="ABSTAIN" and value is not None:ok &= result["lean_verified"] # proved insufficiency
        records.append(dict(index=i,problem=p,expected_status=status,result=result,match=bool(ok)))
    summary=dict(seed=SEED,problems=len(ps),distinct=len(set(map(canonical,ps))),matches=sum(r["match"] for r in records),
                 status_counts=dict(Counter(r["result"]["status"] for r in records)),
                 formally_verified=sum(r["result"]["lean_verified"] for r in records),
                 false_certifications=sum(r["result"]["status"]!="ABSTAIN" and not r["match"] for r in records),
                 runtime_seconds=runtime,by_kind={})
    for k in sorted(set(p["kind"] for p in ps)):
        rows=[r for r in records if r["problem"]["kind"]==k]
        summary["by_kind"][k]=dict(n=len(rows),matches=sum(r["match"] for r in rows),
                                   lean_verified=sum(r["result"]["lean_verified"] for r in rows))
    audit=monte_carlo()
    payload=dict(summary=summary,statistical_simulation=audit,records=records)
    write_report(payload,out)
    print(json.dumps(summary,indent=2),flush=True)
    print("Monte Carlo:",[(float(Fraction(x["true_error"]["numerator"],x["true_error"]["denominator"])),x["observed_rate"],x["exact_rate_decimal"],x["exact_inside_interval"]) for x in audit["rows"]],flush=True)
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--lean",required=True)
    p.add_argument("--output-dir",type=Path,default=Path("results"))
    a=p.parse_args()
    summary=run(a.lean,a.output_dir)
    if summary["matches"]!=500:raise SystemExit(1)
