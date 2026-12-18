"""Fresh paired benchmark; archive and configuration frozen before holdout."""
from pathlib import Path
import argparse, json, random, time
from collections import defaultdict
from mlx_abstain.meta_evolution import Policy, ExactSearch, canonical, digest, verify
from mlx_abstain.rule_synthesis import discover, SynthesizedSearch, Rule
from benchmarks.meta_evolution_100 import FAMILIES, TRAIN_FAMILIES, rand_problem, BUDGET

POLICY=Policy("hybrid","hybrid","single","include",1)
SEEDS={"train":2026121804,"validation":2026121805,"holdout":2026121806}
CONFIGS=(2,4,12)

def evaluate(tasks,rules=None,weighted=False):
    rows=[]
    for p in tasks:
        start=time.perf_counter()
        solver=ExactSearch(p,POLICY,BUDGET) if rules is None else SynthesizedSearch.create(p,POLICY,BUDGET,rules,weighted=weighted)
        r=solver.run()
        r["verified"]=verify(p,r)["exact"]
        r.update(name=p.name,family=p.family,end_to_end_seconds=time.perf_counter()-start)
        rows.append(r)
    return rows

def objective(rows):
    return sum(r["verified"] for r in rows),-sum(r["work"] for r in rows)

def summary(rows):
    return {"exact":sum(r["verified"] for r in rows),"count":len(rows),
            "work":sum(r["work"] for r in rows),"seconds":sum(r["end_to_end_seconds"] for r in rows),
            "nodes":sum(r["nodes"] for r in rows),"rule_uses":sum(r.get("rules_used",0) for r in rows),
            "instances_with_rules":sum(r.get("rules_used",0)>0 for r in rows),
            "instances_with_matches":sum(r.get("rules_instantiated",0)>0 for r in rows),
            "distinct_used":sorted(set().union(*(set(r.get("applied_ids",[])) for r in rows)))}

def dump(path,obj):
    path.write_text(canonical(obj)+"\n")

def main(out,weighted=False):
    out.mkdir(exist_ok=False,parents=True)
    splits={}
    seen=set()
    seeds=dict(SEEDS)
    if weighted: seeds["holdout"]=2026121807
    for split,seed in seeds.items():
        rng=random.Random(seed)
        tasks=[rand_problem(f,rng,f"{split}:{f}:{i}") for f in (FAMILIES if split=="holdout" else TRAIN_FAMILIES)
               for i in range({"train":5,"validation":3,"holdout":20}[split])]
        for p in tasks:
            assert p.fingerprint not in seen; seen.add(p.fingerprint)
        splits[split]=tasks
        dump(out/f"{split}.json",[p.payload() for p in tasks])
    dump(out/"protocol.json",{"seeds":seeds,"weighted":weighted,"budget":BUDGET,"archive_sizes":CONFIGS,
         "selection":"maximize validation exact, then minimize validation charged work; no holdout tuning",
         "splits":{k:digest([p.payload() for p in v]) for k,v in splits.items()},
         "baseline":POLICY.id, "scope":"synthetic unseen instances; set packing family withheld"})
    rules,discovery=discover(splits["train"])
    dump(out/"discovery.json",discovery)
    print("discovery",len(rules),discovery["distinct_nonredundant_rules"],flush=True)
    validation={}
    baseline=evaluate(splits["validation"])
    validation["baseline"]=summary(baseline)
    for k in CONFIGS:
        v=evaluate(splits["validation"],rules[:k],weighted)
        validation[str(k)]=summary(v)
        print("validation",k,validation[str(k)],flush=True)
    size=max(CONFIGS,key=lambda k:(validation[str(k)]["exact"],-validation[str(k)]["work"],-k))
    frozen={"rules":[r.payload() for r in rules[:size]],"selected_size":size,"validation":validation,
            "discovery_hash":digest(discovery)}
    dump(out/"frozen_archive.json",frozen)
    print("frozen",size,digest(frozen),flush=True)
    rules=[Rule.parse(d) for d in frozen["rules"]]
    all_a=[];all_b=[]
    for f in FAMILIES:
        tasks=[p for p in splits["holdout"] if p.family==f]
        a=evaluate(tasks); b=evaluate(tasks,rules,weighted)
        all_a+=a;all_b+=b
        print(f,summary(a),summary(b),flush=True)
        dump(out/"baseline_proofs.json",all_a);dump(out/"synthesized_proofs.json",all_b)
    for a,b in zip(all_a,all_b):
        if a["verified"] and b["verified"]: assert a["lower"]==b["lower"]
    report={"baseline":summary(all_a),"synthesis":summary(all_b),
        "families":{f:{"baseline":summary([r for r in all_a if r["family"]==f]),
                        "synthesis":summary([r for r in all_b if r["family"]==f])} for f in FAMILIES},
        "newly_solved":sum(b["verified"] and not a["verified"] for a,b in zip(all_a,all_b)),
        "lost":sum(a["verified"] and not b["verified"] for a,b in zip(all_a,all_b)),
        "archive_hash":digest(frozen)}
    dump(out/"report.json",report)
    print(json.dumps(report,indent=2),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);p.add_argument("--weighted",action="store_true");a=p.parse_args();main(a.out,a.weighted)
