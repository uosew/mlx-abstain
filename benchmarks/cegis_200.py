"""CEGIS semantic feedback, schedule development, sealed 200-task benchmark."""
from dataclasses import asdict
from pathlib import Path
import argparse, json, random, time
from mlx_abstain.meta_evolution import ExactSearch, Problem, canonical, digest, verify
from mlx_abstain.cegis import CEGISSearch, Schedule, discover_program, verify_program
from benchmarks.meta_evolution_100 import FAMILIES, TRAIN_FAMILIES, rand_problem,BUDGET
from benchmarks.rule_synthesis_100 import POLICY

SEEDS={"train":2026121808,"validation":2026121809,"holdout":2026121810}
SCHEDULES=(Schedule("root","root","root"),Schedule("always","root","root"),
           Schedule("always","always","never"),Schedule("always","always","sparse"),
           Schedule("root","always","sparse"),Schedule("always","always","always"),
           Schedule("never","always","sparse"))
# Fixed BEFORE opening the final holdout. This is an engineering index, not
# a calibrated probability. 95 requires high coverage and sizeable gains.
RUBRIC={"certified_coverage":40,"paired_work_win_fraction":20,
        "work_reduction_at_25_percent":25,"worst_family_coverage":10,
        "proof_and_replay":5}

def dump(p,v):p.write_text(canonical(v)+"\n")

def evaluate(tasks,program=None,schedule=None):
    rows=[]
    for p in tasks:
        start=time.perf_counter()
        solver=ExactSearch(p,POLICY,BUDGET) if schedule is None else CEGISSearch(p,POLICY,BUDGET,program,schedule)
        r=solver.run();r["verified"]=verify(p,r)["exact"]
        r.update(name=p.name,family=p.family,end_to_end_seconds=time.perf_counter()-start)
        rows.append(r)
    return rows

def summary(rows):
    return {"exact":sum(r["verified"] for r in rows),"count":len(rows),
            "work":sum(r["work"] for r in rows),"nodes":sum(r["nodes"] for r in rows),
            "seconds":sum(r["end_to_end_seconds"] for r in rows),
            **{k:sum(r.get(k,0) for r in rows) for k in ("removed_edges","exchanges","factors","normalizations")}}

def objective(s):return (s["exact"],-s["work"])

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    splits={};seen=set()
    for split,seed in SEEDS.items():
        rng=random.Random(seed)
        tasks=[rand_problem(f,rng,f"{split}:{f}:{i}") for f in (FAMILIES if split=="holdout" else TRAIN_FAMILIES)
               for i in range({"train":5,"validation":6,"holdout":40}[split])]
        for p in tasks:
            assert p.fingerprint not in seen;seen.add(p.fingerprint)
        splits[split]=tasks;dump(out/f"{split}.json",[p.payload() for p in tasks])
    protocol={"seeds":SEEDS,"budget":BUDGET,"schedules":[asdict(s) for s in SCHEDULES],"rubric":RUBRIC,
              "split_hashes":{k:digest([p.payload() for p in v]) for k,v in splits.items()},
              "selection":"training top three by certified coverage/work; independent validation selects champion, promotion iff better than baseline",
              "scope":"synthetic unseen instances, set packing withheld from development; unchanged baseline champion"}
    dump(out/"protocol.json",protocol)
    program=discover_program();verify_program(program);dump(out/"program.json",program)
    print("synthesis",[(k,len(v["iterations"]),v["checked_cases"]) for k,v in program.items() if k!="id"],flush=True)
    training={"baseline":summary(evaluate(splits["train"]))}
    for i,s in enumerate(SCHEDULES):
        training[str(i)]=summary(evaluate(splits["train"],program,s))
        print("train",i,training[str(i)],flush=True)
    finalists=sorted(range(len(SCHEDULES)),key=lambda i:objective(training[str(i)]),reverse=True)[:3]
    validation={"baseline":summary(evaluate(splits["validation"]))}
    for i in finalists:
        validation[str(i)]=summary(evaluate(splits["validation"],program,SCHEDULES[i]))
        print("validation",i,validation[str(i)],flush=True)
    selected=max(finalists,key=lambda i:objective(validation[str(i)]))
    promoted=objective(validation[str(selected)])>objective(validation["baseline"])
    frozen={"program_id":program["id"],"schedule":asdict(SCHEDULES[selected]),"selected":selected,"promotion_on_validation":promoted,
            "training":training,"validation":validation,"protocol_hash":digest(protocol)}
    dump(out/"frozen.json",frozen);print("frozen",selected,promoted,digest(frozen),flush=True)
    # Candidate measured even if offline validation rejects promotion.
    a=[];b=[]
    for f in FAMILIES:
        tasks=[p for p in splits["holdout"] if p.family==f]
        a+=evaluate(tasks);b+=evaluate(tasks,program,SCHEDULES[selected])
        print(f,summary(a[-40:]),summary(b[-40:]),flush=True)
        dump(out/"baseline_proofs.json",a);dump(out/"cegis_proofs.json",b)
    for x,y in zip(a,b):
        if x["verified"] and y["verified"]:assert x["lower"]==y["lower"]
    aa,bb=summary(a),summary(b)
    fam={f:{"baseline":summary([r for r in a if r["family"]==f]),
            "cegis":summary([r for r in b if r["family"]==f])} for f in FAMILIES}
    wins=sum(y["verified"] and (not x["verified"] or y["work"]<x["work"]) for x,y in zip(a,b))
    losses=sum(x["verified"] and (not y["verified"] or x["work"]<y["work"]) for x,y in zip(a,b))
    reduction=1-bb["work"]/aa["work"]
    parts={"certified_coverage":40*bb["exact"]/200,"paired_work_win_fraction":20*wins/200,
           "work_reduction_at_25_percent":25*max(0,min(1,reduction/.25)),
           "worst_family_coverage":10*min(v["cegis"]["exact"]/40 for v in fam.values()),
           "proof_and_replay":5}
    report={"baseline":aa,"cegis":bb,"families":fam,"paired_wins":wins,"paired_losses":losses,
            "newly_solved":sum(y["verified"] and not x["verified"] for x,y in zip(a,b)),
            "lost":sum(x["verified"] and not y["verified"] for x,y in zip(a,b)),
            "work_reduction":reduction,"engineering_index":sum(parts.values()),"index_components":parts,
            "frozen_hash":digest(frozen),"promotion_validation":promoted}
    dump(out/"report.json",report);print(json.dumps(report,indent=2),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);main(p.parse_args().out)
