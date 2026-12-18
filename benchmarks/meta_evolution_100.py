"""Frozen-archive Meta-Evolution experiment; 100 held-out generated tasks."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import random
import statistics
import time
from collections import defaultdict
from mlx_abstain.meta_evolution import (
    Archive, BASELINE, STRONG_BASELINE, GRAMMAR, Policy, Problem, ExactSearch,
    canonical, digest, mutate, combine, verify, reusable_policies,
)

FAMILIES = ("modular_equations","integer_equations","weighted_graphs",
            "uniform_hypergraphs","set_packing")
TRAIN_FAMILIES = FAMILIES[:4]
SEEDS={"train": 19860311,"validation": 20250319,"holdout": 2026121803}
BUDGET=1_200_000
V1_GRAMMAR={k:tuple(v) for k,v in GRAMMAR.items()}
V1_GRAMMAR["bound"]=("sum","disjoint","clique","hybrid")
V1_GRAMMAR["greed"]=("single","multi","swap")

def mutate_v1(p,rng):
    d=asdict(p);k=rng.choice(tuple(V1_GRAMMAR));d[k]=rng.choice([v for v in V1_GRAMMAR[k] if v!=d[k]])
    return Policy(**d)
# Fixed before running the holdout. No adaptive threshold choice.
RUBRIC={"certified_coverage":40,"worst_family_coverage":20,
        "paired_weak_improvement":20,"strong_baseline_work_reduction":10,
        "verification_and_archive":10}
PROTOCOL={"version":1,"seed":SEEDS,"families":FAMILIES,"train_families":TRAIN_FAMILIES,
          "train_per_family":5,"validation_per_family":3,"holdout_per_family":20,
          "work_budget":BUDGET,"generations":6,"offspring":6,"elite":3,
          "rubric":RUBRIC,"strong_reduction_full_credit":0.30,
          "notes":"Synthetic unseen instances, not research novelty or IID samples. Set packing withheld as a family. Frozen equal abstract work allowance, also report wall time."}

def rand_problem(family, rng, name):
    if family=="modular_equations":
        n=rng.choice([29,31,33,35,37,39,41,43,45,47,49])
        k=rng.choice([2,3,4,5,6,7,8,9]);c=rng.randrange(n)
        edges={tuple(sorted({x,y,(x+k*y+c)%n})) for x in range(n) for y in range(n)}
        weights=tuple(rng.randint(1,8) for _ in range(n))
    elif family=="integer_equations":
        n=rng.randint(28,43);k=rng.choice([2,3,4,5,7]);c=rng.choice([0,0,1,-1,2])
        vals=sorted(rng.sample([j for j in range(-65,66) if j],n))
        I={x:i for i,x in enumerate(vals)}
        edges={tuple(sorted({I[x],I[y],I[x+k*y+c]})) for x in vals for y in vals if x+k*y+c in I}
        weights=tuple(rng.randint(1,10) for _ in vals)
    elif family=="weighted_graphs":
        n=rng.randint(30,46);q=rng.uniform(.09,.26)
        edges={(i,j) for i in range(n) for j in range(i+1,n) if rng.random()<q}
        weights=tuple(rng.randint(1,12) for _ in range(n))
    elif family=="uniform_hypergraphs":
        n=rng.randint(27,39);target=rng.randint(n*2,n*4);edges=set()
        while len(edges)<target:
            edges.add(tuple(sorted(rng.sample(range(n),rng.choice([3,3,3,4])))))
        weights=tuple(rng.randint(1,10) for _ in range(n))
    elif family=="set_packing":
        n=rng.randint(32,45);m=rng.randint(18,30)
        sets=[set(rng.sample(range(m),rng.randint(2,5))) for _ in range(n)]
        edges={(i,j) for i in range(n) for j in range(i+1,n) if sets[i]&sets[j]}
        weights=tuple(rng.randint(1,12) for _ in range(n))
    else: raise ValueError(family)
    return Problem(name,family,weights,tuple(sorted(edges)))

def freeze(out):
    out.mkdir(parents=True,exist_ok=False)
    seen=set(); manifest={}
    for split in ("train","validation","holdout"):
        rng=random.Random(SEEDS[split]);rows=[]
        count=PROTOCOL[f"{split}_per_family"]
        for family in FAMILIES if split=="holdout" else TRAIN_FAMILIES:
            for i in range(count):
                while True:
                    p=rand_problem(family,rng,f"{split}:{family}:{i}")
                    if p.fingerprint not in seen:break
                seen.add(p.fingerprint);rows.append(p.payload())
        path=out/f"{split}.json";path.write_text(canonical(rows)+"\n")
        manifest[split]={"count":len(rows),"hash":digest(rows)}
    frozen={"protocol":PROTOCOL,"splits":manifest}
    (out/"protocol.json").write_text(json.dumps(frozen,indent=2)+"\n")
    return frozen

def load_split(out,split):
    frozen=json.loads((out/"protocol.json").read_text())
    rows=json.loads((out/f"{split}.json").read_text())
    if digest(rows)!=frozen["splits"][split]["hash"]:raise ValueError("split tampered")
    return [Problem.parse(x) for x in rows]

def evaluated(policy, tasks, budget=BUDGET, keep=False):
    rows=[]
    for p in tasks:
        t0=time.perf_counter()
        selected=policy(p) if callable(policy) else policy
        r=ExactSearch(p,selected,budget,certificate=True).run()
        t1=time.perf_counter()
        audited=verify(p,r)
        r["verification_seconds"]=time.perf_counter()-t1
        r["end_to_end_seconds"]=time.perf_counter()-t0
        r["verified"]=audited["exact"]
        r["checked_nodes"]=audited["checked_nodes"]
        r["name"]=p.name;r["family"]=p.family
        if not keep:r.pop("certificate",None)
        rows.append(r)
    return rows

def objective(rows,budget=BUDGET):
    # First exact coverage, then normalized deterministic work, then nodes.
    return (sum(r["verified"] for r in rows),
            -sum(r["work"] if r["verified"] else budget for r in rows),
            -sum(r["nodes"] for r in rows))

def train(out, seed_archive=None):
    tasks=load_split(out,"train");valid=load_split(out,"validation")
    path=out/"archive.jsonl"
    if path.exists():raise FileExistsError("use a new run directory; archive is immutable")
    archive=Archive(path);rng=random.Random(38491)
    policies={}; scores={}; seen=set()
    initial=[BASELINE,STRONG_BASELINE]
    for _ in range(4):initial.append(Policy(**{k:rng.choice(v) for k,v in V1_GRAMMAR.items()}))
    def visit(p,gen,parents,operator):
        if p.id in seen:return
        seen.add(p.id);policies[p.id]=p
        rows=evaluated(p,tasks);s=objective(rows);scores[p.id]=s
        archive.append({"kind":"candidate","generation":gen,"policy":asdict(p),
                        "id":p.id,"parents":parents,"operator":operator,
                        "score":s,"train":rows,
                        "train_hash":digest([x.fingerprint for x in tasks])})
    for p in initial:visit(p,0,[],"seed")
    if seed_archive is not None:
        old=Archive(seed_archive)
        if not old.records:raise ValueError("empty source archive")
        archive.append({"kind":"seed_import","source_head":old.records[-1]["hash"],"source_count":len(old.records)})
        for p in reusable_policies(old):visit(p,0,[p.id],"archive_import")
    for g in range(1,PROTOCOL["generations"]+1):
        elite=sorted(scores,key=lambda i:(scores[i],i),reverse=True)[:PROTOCOL["elite"]]
        for j in range(PROTOCOL["offspring"]):
            for _ in range(100):
                a=rng.choice(elite)
                if j%3==0:
                    b=rng.choice(elite);p=combine(policies[a],policies[b],rng)
                    parents=[a,b];op="recombine"
                    if p.id in seen:p=mutate_v1(p,rng);op="recombine_mutate"
                else:p=mutate_v1(policies[a],rng);parents=[a];op="mutate"
                if p.id not in seen:break
            visit(p,g,parents,op)
        top=max(scores,key=lambda i:(scores[i],i))
        print(f"generation {g}: {len(scores)} policies, train best {scores[top]}",flush=True)
    # Choose only on validation, from a finite shortlist frozen by training.
    shortlist=list(dict.fromkeys([BASELINE.id,STRONG_BASELINE.id]+
                   sorted(scores,key=lambda i:(scores[i],i),reverse=True)[:8]))
    vrows={}
    for i in shortlist:
        r=evaluated(policies[i],valid);vrows[i]=r
        archive.append({"kind":"validation","id":i,"score":objective(r),"rows":r})
    champion=max(shortlist,key=lambda i:(objective(vrows[i]),i))
    # No family router: a single globally selected policy transfers to a new family.
    frozen={"id":champion,"policy":asdict(policies[champion]),
            "train_score":scores[champion],"validation_score":objective(vrows[champion]),
            "archive_hash":archive.records[-1]["hash"],"shortlist":shortlist}
    (out/"champion.json").write_text(json.dumps(frozen,indent=2)+"\n")
    print("LOCKED CHAMPION",frozen,flush=True)
    return frozen

def extend(out):
    """Second development phase: new grammar primitives, no holdout access."""
    tasks=load_split(out,"train");valid=load_split(out,"validation")
    locked=json.loads((out/"champion.json").read_text())
    archive=Archive(out/"archive.jsonl")
    if archive.records[-1]["hash"]!=locked["archive_hash"] or (out/"holdout_result.json").exists():
        raise ValueError("invalid extension state")
    if (out/"champion_stage1.json").exists():raise FileExistsError("extension already started")
    (out/"champion_stage1.json").write_text(json.dumps(locked,indent=2)+"\n")
    archive.append({"kind":"protocol_amendment","reason":"Training-only development of two additional primitives: incident-local greedy feasibility and overlapping weighted dual edge packing. No holdout read; budget, score and holdout unchanged.",
                    "new_primitives":{"greed":["incremental","incremental_multi"],"bound":["dual"]},
                    "candidate_limit":18,"validation_selection":"global best across frozen phase-1 validation and phase-2 shortlist"})
    R=[r for r in archive.records if r["kind"]=="candidate"]
    policies={r["id"]:Policy(**r["policy"]) for r in R};scores={r["id"]:tuple(r["score"]) for r in R}
    rng=random.Random(27451)
    elite=sorted(scores,key=lambda i:(scores[i],i),reverse=True)[:3]
    new=[]
    def visit(p,parents,operator,g):
        if p.id in scores:return
        rows=evaluated(p,tasks);score=objective(rows)
        policies[p.id]=p;scores[p.id]=score;new.append(p.id)
        archive.append({"kind":"candidate","generation":g,"policy":asdict(p),"id":p.id,
                        "parents":parents,"operator":operator,"score":score,"train":rows,
                        "train_hash":digest([x.fingerprint for x in tasks])})
    for i in elite:
        d=asdict(policies[i])
        for gf,bf in [("incremental",d["bound"]),("incremental_multi",d["bound"]),("incremental","dual"),("incremental_multi","dual")]:
            visit(Policy(**dict(d,greed=gf,bound=bf)),[i],"primitive_invention",7)
    for j in range(18-len(new)):
        for _ in range(100):
            top=sorted(scores,key=lambda i:(scores[i],i),reverse=True)[:4]
            i=rng.choice(top);p=mutate(policies[i],rng)
            if p.id not in scores:break
        visit(p,[i],"mutate",8)
    print("Phase 2 candidate count",len(new),"train best",max(scores.values()),flush=True)
    oldval={r["id"]:r for r in archive.records if r["kind"]=="validation"}
    shortlist=sorted(new,key=lambda i:(scores[i],i),reverse=True)[:8]
    for i in shortlist:
        rows=evaluated(policies[i],valid)
        archive.append({"kind":"validation","id":i,"score":objective(rows),"rows":rows})
    vr=[r for r in archive.records if r["kind"]=="validation"]
    winner=max(vr,key=lambda r:(tuple(r["score"]),r["id"]));i=winner["id"]
    frozen={"id":i,"policy":asdict(policies[i]),"train_score":scores[i],
            "validation_score":winner["score"],"archive_hash":archive.records[-1]["hash"],
            "shortlist":list(oldval)+shortlist}
    (out/"champion.json").write_text(json.dumps(frozen,indent=2)+"\n")
    print("FINAL LOCKED CHAMPION",frozen,flush=True)
    return frozen

def route_feature(p: Problem, key: str):
    if key=="n":return len(p.weights)
    if key=="pair_fraction":return sum(len(e)==2 for e in p.edges)/max(1,len(p.edges))
    if key=="edges_per_vertex":return len(p.edges)/len(p.weights)
    raise ValueError(key)

def make_router(rule):
    left=Policy(**rule["left"]);right=Policy(**rule["right"])
    return lambda p: left if route_feature(p,rule["feature"])<=rule["threshold"] else right

def route(out):
    """Finite third-phase composition: train decision stumps, validate once."""
    if (out/"holdout_result.json").exists():raise ValueError("too late to compose")
    locked=json.loads((out/"champion.json").read_text())
    archive=Archive(out/"archive.jsonl")
    if archive.records[-1]["hash"]!=locked["archive_hash"]:raise ValueError("archive mismatch")
    if (out/"champion_global.json").exists():raise FileExistsError("router already attempted")
    (out/"champion_global.json").write_text(json.dumps(locked,indent=2)+"\n")
    train_tasks=load_split(out,"train");valid_tasks=load_split(out,"validation")
    T={r["id"]:r for r in archive.records if r["kind"]=="candidate"}
    V={r["id"]:r for r in archive.records if r["kind"]=="validation"}
    base=tuple(locked["validation_score"])
    archive.append({"kind":"protocol_amendment","reason":"Training-only composition of three decision stumps and comparison on existing validation; no holdout access; rubric and budgets unchanged.","features":["n","pair_fraction","edges_per_vertex"],"pool":sorted(V)})
    candidates=[]
    for feature in ["n","pair_fraction","edges_per_vertex"]:
        threshold=statistics.median(route_feature(p,feature) for p in train_tasks)
        idx=[[j for j,p in enumerate(train_tasks) if (route_feature(p,feature)<=threshold)==b] for b in (True,False)]
        if any(not a for a in idx):continue
        ids=[max(V,key=lambda i:(objective([T[i]["train"][j] for j in js]),i)) for js in idx]
        rule={"feature":feature,"threshold":threshold,"left":T[ids[0]]["policy"],"right":T[ids[1]]["policy"]}
        train_rows=[T[ids[0 if route_feature(p,feature)<=threshold else 1]]["train"][j] for j,p in enumerate(train_tasks)]
        val_rows=[V[ids[0 if route_feature(p,feature)<=threshold else 1]]["rows"][j] for j,p in enumerate(valid_tasks)]
        rec={"kind":"router_candidate","id":digest(rule)[:16],"rule":rule,"parents":ids,
             "train_score":objective(train_rows),"validation_score":objective(val_rows)}
        archive.append(rec);candidates.append(rec)
        print("router",rec,flush=True)
    best=max(candidates,key=lambda r:(tuple(r["validation_score"]),r["id"])) if candidates else None
    if best and tuple(best["validation_score"])>base:
        locked={"id":best["id"],"router":best["rule"],"train_score":best["train_score"],"validation_score":best["validation_score"],"shortlist":locked["shortlist"]}
    archive.append({"kind":"final_selection","selected_id":locked["id"],"validation_score":locked["validation_score"],"router_selected":"router" in locked})
    locked["archive_hash"]=archive.records[-1]["hash"]
    (out/"champion.json").write_text(json.dumps(locked,indent=2)+"\n")
    print("FINAL COMPOSITION LOCK",locked,flush=True)
    return locked

def independent_milp(tasks, time_limit=5):
    """External optimisation oracle; not used in training or selection."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import lil_matrix
    out=[]
    for p in tasks:
        n=len(p.weights);A=lil_matrix((len(p.edges),n))
        for j,e in enumerate(p.edges):A[j,list(e)]=1
        r=milp(-np.array(p.weights,dtype=float),integrality=np.ones(n),bounds=Bounds(0,1),
               constraints=LinearConstraint(A.tocsr(),0,[len(e)-1 for e in p.edges]),
               options={"time_limit":time_limit,"mip_rel_gap":0.0})
        if r.status==0 and r.x is not None:
            xs={i for i,x in enumerate(r.x) if x>.5};v=sum(p.weights[i] for i in xs)
            if any(set(e)<=xs for e in p.edges) or not math.isclose(v,-r.fun,abs_tol=1e-5):
                raise ValueError("oracle invalid witness")
            out.append({"name":p.name,"status":"optimal","value":v,"witness":sorted(xs)})
        else:out.append({"name":p.name,"status":"unresolved","value":None})
    return out

def stats(rows):
    by=defaultdict(list)
    for r in rows:by[r["family"]].append(r)
    return {"n":len(rows),"exact":sum(r["verified"] for r in rows),
            "abstain":sum(not r["verified"] for r in rows),
            "total_work":sum(r["work"] for r in rows),"total_nodes":sum(r["nodes"] for r in rows),
            "seconds":sum(r["seconds"] for r in rows),
            "end_to_end_seconds":sum(r.get("end_to_end_seconds",r["seconds"]) for r in rows),
            "verification_seconds":sum(r.get("verification_seconds",0) for r in rows),
            "by_family":{k:{"n":len(v),"exact":sum(r["verified"] for r in v),
                            "work":sum(r["work"] for r in v),"seconds":sum(r["seconds"] for r in v)}
                         for k,v in by.items()}}

def pair(a,b):
    # b is candidate, a reference. Unsolved counts as full budget.
    def cost(r):return r["work"] if r["verified"] else BUDGET
    wins=sum((y["verified"] and not x["verified"]) or
             (y["verified"]==x["verified"] and cost(y)<cost(x)) for x,y in zip(a,b))
    losses=sum((x["verified"] and not y["verified"]) or
               (y["verified"]==x["verified"] and cost(y)>cost(x)) for x,y in zip(a,b))
    return {"wins":wins,"ties":len(a)-wins-losses,"losses":losses,
            "solved_only_candidate":sum(y["verified"] and not x["verified"] for x,y in zip(a,b)),
            "solved_only_reference":sum(x["verified"] and not y["verified"] for x,y in zip(a,b)),
            "work_reduction":1-sum(map(cost,b))/sum(map(cost,a))}
def benchmark(out, oracle=True):
    locked=json.loads((out/"champion.json").read_text());archive=Archive(out/"archive.jsonl")
    if archive.records[-1]["hash"]!=locked["archive_hash"]:raise ValueError("archive changed after lock")
    if "router" in locked:
        if digest(locked["router"])[:16]!=locked["id"]:raise ValueError("router mismatch")
        p=make_router(locked["router"])
    else:
        p=Policy(**locked["policy"])
        if p.id!=locked["id"]:raise ValueError("champion mismatch")
    # Verify the locked choice against the pre-holdout archive.
    vr=[(tuple(r["score"]),r["id"]) for r in archive.records if r["kind"]=="validation"]
    global_best=max(vr)
    rr=[(tuple(r["validation_score"]),r["id"]) for r in archive.records if r["kind"]=="router_candidate"]
    winner=max(rr) if rr and max(rr)[0]>global_best[0] else global_best
    if winner[1]!=locked["id"]:raise ValueError("champion differs from archive winner")
    tasks=load_split(out,"holdout")
    result={}
    if (out/"holdout_result.json").exists():raise FileExistsError("holdout is single-use per run")
    for label,policy in [("baseline",BASELINE),("strong",STRONG_BASELINE),("evolved",p)]:
        rows=evaluated(policy,tasks,keep=True)
        (out/f"{label}_proofs.json").write_text(canonical(rows)+"\n")
        result[label]=rows;print(label,stats(rows),flush=True)
    ext=independent_milp(tasks) if oracle else []
    conflicts=[]
    if oracle:
        (out/"oracle.json").write_text(canonical(ext)+"\n")
        for label,rows in result.items():
            for r,o in zip(rows,ext):
                if o["status"]=="optimal" and (r["lower"]>o["value"] or
                   (r["verified"] and r["lower"]!=o["value"])):
                    conflicts.append({"arm":label,"name":r["name"]})
    a,b,c=(result[k] for k in ("baseline","strong","evolved"))
    s={k:stats(v) for k,v in result.items()}
    pb=pair(a,c);ps=pair(b,c)
    coverage=s["evolved"]["exact"]/len(c)
    worst=min(v["exact"]/v["n"] for v in s["evolved"]["by_family"].values())
    # Explicit engineering rubric, not a scientific universal IQ score.
    components={"certified_coverage":40*coverage,"worst_family_coverage":20*worst,
                "paired_weak_improvement":20*(pb["wins"]+0.5*pb["ties"])/len(c),
                "strong_baseline_work_reduction":10*max(0,min(1,ps["work_reduction"]/0.30)),
                "verification_and_archive":10 if oracle and not conflicts and all(o["status"]=="optimal" for o in ext) else 0}
    summary={"frozen_policy":locked,"arms":s,"vs_baseline":pb,"vs_strong":ps,
             "external_oracle_resolved":sum(o["status"]=="optimal" for o in ext),
             "oracle_conflicts":conflicts,"score_components":components,
             "self_improvement_score":sum(components.values()),"target":95,
             "archive_candidates":sum(r["kind"]=="candidate" for r in archive.records),
             "holdout_hash":digest([t.fingerprint for t in tasks]),
             "notes":"No LLM comparison executed in this experiment; see report. Score is predefined engineering rubric, not an external benchmark standard."}
    (out/"holdout_result.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2),flush=True)
    return summary

def supplement(out, time_limit=60):
    """Retry external oracle timeouts only. Does not rerun or select a policy."""
    result=json.loads((out/"holdout_result.json").read_text())
    old=json.loads((out/"oracle.json").read_text())
    dst=out/"oracle_supplement.json"
    if dst.exists():raise FileExistsError(dst)
    names={r["name"] for r in old if r["status"]!="optimal"}
    rows=independent_milp([p for p in load_split(out,"holdout") if p.name in names],time_limit)
    dst.write_text(json.dumps(rows,indent=2)+"\n")
    return rows

def audit(out):
    """Reconcile all saved arms against the original and supplemental oracles."""
    r=json.loads((out/"holdout_result.json").read_text())
    tasks={t.name:t for t in load_split(out,"holdout")}
    o={x["name"]:x for x in json.loads((out/"oracle.json").read_text())}
    src=out/"oracle_supplement.json"
    if src.exists():
        for x in json.loads(src.read_text()):
            if x["name"] not in o or o[x["name"]]["status"]=="optimal":raise ValueError("invalid supplemental row")
            o[x["name"]]=x
    for name,x in o.items():
        if x["status"]=="optimal":
            p=tasks[name];S=set(x["witness"])
            if not S<=set(range(len(p.weights))) or any(set(e)<=S for e in p.edges) or sum(p.weights[i] for i in S)!=x["value"]:
                raise ValueError("invalid external witness")
    conflicts=[];arms={}
    for label in ["baseline","strong","evolved","llm_no_archive","llm_archive"]:
        fp=out/f"{label}_proofs.json"
        if not fp.exists():continue
        rows=json.loads(fp.read_text())
        if len(rows)!=len(tasks) or {x["name"] for x in rows}!=set(tasks):raise ValueError("wrong task set")
        for x in rows:
            verify(tasks[x["name"]],x)
            y=o[x["name"]]
            if y["status"]=="optimal" and (x["lower"]>y["value"] or (x["verified"] and x["lower"]!=y["value"])):
                conflicts.append((label,x["name"]))
        arms[label]={"exact":sum(x["verified"] for x in rows),"abstain":sum(not x["verified"] for x in rows),"work":sum(x["work"] for x in rows)}
    comp=dict(r["score_components"]);comp["verification_and_archive"]=10 if all(x["status"]=="optimal" for x in o.values()) and not conflicts else 0
    s={"original_score":r["self_improvement_score"],"supplemented_score":sum(comp.values()),
       "score_components":comp,"oracle_resolved":sum(x["status"]=="optimal" for x in o.values()),
       "conflicts_all_arms":conflicts,"arms":arms,
       "note":"No policy changed. Only external oracle unresolved rows retried."}
    (out/"replay_audit.json").write_text(json.dumps(s,indent=2)+"\n")
    print(json.dumps(s,indent=2),flush=True)
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["freeze","train","extend","route","test","supplement","audit","all"])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed-archive",type=Path,help="optional archived development policies for a new run")
    a=p.parse_args()
    if a.stage in ("freeze","all"):print(freeze(a.out),flush=True)
    if a.stage in ("train","all"):train(a.out,a.seed_archive)
    if a.stage in ("extend","all"):extend(a.out)
    if a.stage in ("route","all"):route(a.out)
    if a.stage in ("test","all"):benchmark(a.out)
    if a.stage=="supplement":supplement(a.out)
    if a.stage=="audit":audit(a.out)
