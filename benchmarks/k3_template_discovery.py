"""Generate better weights by adversarial column generation.

This proposal stage may use floating point; only the separately checked
integer certificate is accepted. Works without any language model.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import math
import time
from .k3_template_search import BASE, certify, verify

def discover(coefficients, iterations=150, rounding=(100,150,200,300,500,1000)):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, linprog, milp
    from scipy.sparse import lil_matrix
    V=sorted(set(coefficients)); I={v:i for i,v in enumerate(V)}
    if not V or 0 in V:raise ValueError("nonzero integer coefficients required")
    E={tuple(sorted({I[x],I[y],I[x+3*y]})) for x in V for y in V if x+3*y in I}
    E=sorted(e for e in E if len(e)!=3 or not any(tuple(sorted(pair)) in E for pair in [(e[0],e[1]),(e[0],e[2]),(e[1],e[2])]))
    M=lil_matrix((len(E),len(V)))
    for i,e in enumerate(E):M[i,list(e)]=1
    C=LinearConstraint(M.tocsr(),0,[len(e)-1 for e in E])
    sets=list(np.eye(len(V))); hist=[];t0=time.monotonic()
    def solve(w):
        s=milp(-w,integrality=np.ones(len(V)),bounds=Bounds(0,1),constraints=C,
               options={"time_limit":15})
        if s.status!=0:raise RuntimeError("proposal optimizer not solved")
        return np.round(s.x)
    for it in range(iterations):
        A=np.array(sets)
        r=linprog([0]*len(V)+[1],A_ub=np.c_[A,-np.ones(len(A))],b_ub=np.zeros(len(A)),
                  A_eq=[[1]*len(V)+[0]],b_eq=[1],bounds=(0,None),method="highs")
        if not r.success:raise RuntimeError(r.message)
        w=r.x[:-1]; t=r.x[-1];a=solve(w); val=float(w@a)
        hist.append({"iteration":it,"relaxation":float(t),"adversary":val})
        if val<=t+1e-8:break
        sets.append(a)
    proposals=[]
    for scale in rounding:
        integer=np.rint(w*scale).astype(int);a=solve(integer.astype(float))
        target=int(integer@a);W={v:int(k) for v,k in zip(V,integer) if k>0}
        if not W:continue
        proposals.append((target/sum(W.values()),target,W))
    # Floating-point optimisation is only a proposal; exact checking is required.
    failures=[]
    for ratio,target,W in sorted(proposals,key=lambda x:x[0]):
        try: tree,stats=certify(W,target);verify(W,target,tree)
        except ValueError as exc:
            failures.append(str(exc));continue
        return {"weights":sorted(W.items()),"target":target,"ratio":ratio,
                "proposal_iterations":hist,"nodes":stats["nodes"],
                "elapsed_seconds":time.monotonic()-t0,"rejected_proposals":failures},tree
    raise RuntimeError("no certified proposal")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--iterations",type=int,default=150)
    a=p.parse_args()
    result,tree=discover(BASE,a.iterations)
    a.out.write_text(json.dumps({"result":result,"tree":tree},indent=None)+"\n")
    print({k:v for k,v in result.items() if k!="proposal_iterations"})
