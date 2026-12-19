"""Audit saved certificates, then compare equivalent compiler on SAME inputs.
No new holdout and no schedule tuning: all charged work and witnesses must match.
"""
import argparse,json,time
from pathlib import Path
from mlx_abstain.meta_evolution import Problem,ExactSearch,verify,canonical
from mlx_abstain.cegis import CEGISSearch,Schedule,verify_program,load_champion
from benchmarks.rule_synthesis_100 import POLICY
from benchmarks.meta_evolution_100 import BUDGET
from benchmarks.cegis_200 import summary

def main(folder):
    load=lambda name:json.loads((folder/name).read_text())
    program=load("program.json");verify_program(program);frozen=load("frozen.json")
    schedule=Schedule(**frozen["schedule"]);old=load("cegis_proofs.json");base=load("baseline_proofs.json")
    tasks=[Problem.parse(p) for p in load("holdout.json")]
    # Verify both stored archives without running either search.
    for p,a,b in zip(tasks,base,old):
        for r in (a,b):
            assert verify(p,r)["exact"]==r["verified"]
    rows_a=[];rows_b=[]
    for p,a,b in zip(tasks,base,old):
        # Paired alternating baseline and fast implementation.
        for reference,fast,rows in ((a,False,rows_a),(b,True,rows_b)):
            start=time.perf_counter()
            solver=CEGISSearch(p,POLICY,BUDGET,program,schedule,fast=True) if fast else ExactSearch(p,POLICY,BUDGET)
            r=solver.run();r["verified"]=verify(p,r)["exact"]
            r.update(name=p.name,family=p.family,end_to_end_seconds=time.perf_counter()-start)
            assert all(r[k]==reference[k] for k in ("status","lower","witness","work","nodes","verified"))
            assert canonical(r.get("certificate"))==canonical(reference.get("certificate"))
            rows.append(r)
        if len(rows_a)%40==0:
            print(len(rows_a),summary(rows_a[-40:]),summary(rows_b[-40:]),flush=True)
    rep={"baseline":summary(rows_a),"cegis":summary(rows_b),"identical_outputs_and_charged_work":400,
         "same_holdout_not_new":True,"note":"Equivalence and timing replay on already-opened holdout, not independent evidence."}
    (folder/"timing_replay.json").write_text(canonical(rep)+"\n")
    print(rep,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);main(p.parse_args().folder)
