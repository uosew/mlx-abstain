"""Optional proposal-policy pilot: same CPU LLM, same solver, with/without
archive. Not a direct-solve comparison, not a 7B or frontier evaluation.
Freeze both suggestions before any holdout access."""
from __future__ import annotations
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import time
from mlx_abstain.meta_evolution import Archive, GRAMMAR, Policy, digest
from .meta_evolution_100 import load_split, evaluated, stats, pair

def propose(out, model_path, mode):
    from llama_cpp import Llama
    if (out/"holdout_result.json").exists():raise RuntimeError("model proposals must precede holdout results")
    if mode=="archive":
        locked=json.loads((out/"champion.json").read_text())
        archive=Archive(out/"archive.jsonl")
        if archive.records[-1]["hash"]!=locked["archive_hash"]:raise ValueError("archive changed")
        policies={r["id"]:r["policy"] for r in archive.records if r["kind"]=="candidate"}
        evidence=[{"policy":policies[r["id"]],"validation_score":r["score"]}
                  for r in archive.records if r["kind"]=="validation"]
        evidence.sort(key=lambda r:r["validation_score"],reverse=True)
        context="Training-only archive evidence (score = [number solved, negative work, negative nodes]): "+json.dumps(evidence[:5],separators=(",",":"))
    else:
        context="No historical performance data is supplied."
    schema={"type":"object","properties":{k:{"enum":list(v)} for k,v in GRAMMAR.items()},
            "required":list(GRAMMAR),"additionalProperties":False}
    message=("Select ONE global typed exact-search policy for positive-weight forbidden hyperedge problems. "
             "Goal: solve many new tasks within a fixed deterministic work budget; minimize work second. "
             "Branch choices: degree=active constraints; pair=pair-conflicts; weight=largest weight; "
             "cost=conflict per weight; hybrid=degree plus pair bias; minimum=lowest degree. "
             "Bound sum=remaining weight, disjoint=disjoint edge deductions, clique=pair clique packing, "
             "hybrid=cliques then disjoint edges; dual=overlapping edge deductions limited by weights. Greed single=one initial ordering, multi=four orderings, swap=local refill; incremental and incremental_multi check only incident constraints for one or four orderings. "
             "Direction decides branch order; frequency decides how often to compute bound. "
             "Choose only values permitted by the schema. Return JSON only. "+context)
    dst=out/f"llm_{mode}_locked.json"
    if dst.exists():raise FileExistsError(dst)
    t0=time.perf_counter()
    model=Llama(model_path=str(model_path),n_ctx=4096,n_threads=3,n_batch=256,verbose=False,seed=17)
    loaded=time.perf_counter()
    raw=model.create_chat_completion(messages=[{"role":"system","content":"You propose an algorithm policy, never a proof."},{"role":"user","content":message}],
           response_format={"type":"json_object","schema":schema},temperature=0,max_tokens=160,seed=17)
    text=raw["choices"][0]["message"]["content"]
    p=None;error=None
    try:p=Policy(**json.loads(text))
    except Exception as e:error=str(e)
    h=sha256()
    with model_path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    rec={"mode":mode,"model":model_path.name,"model_sha256":h.hexdigest(),
         "policy":asdict(p) if p else None,"policy_id":p.id if p else None,
         "status":"VALID_POLICY" if p else "ABSTAIN_INVALID_POLICY","error":error,
         "raw":text,"usage":raw.get("usage"),"load_seconds":loaded-t0,
         "proposal_seconds":time.perf_counter()-loaded,"prompt_hash":digest(message)}
    dst.write_text(json.dumps(rec,indent=2)+"\n")
    print(rec,flush=True)

def evaluate(out):
    locked={mode:json.loads((out/f"llm_{mode}_locked.json").read_text()) for mode in ("no_archive","archive")}
    tasks=load_split(out,"holdout")
    rs={};summary={}
    for mode,c in locked.items():
        if c["policy"] is None:summary[mode]={"n":len(tasks),"exact":0,"abstain":len(tasks),"reason":"invalid model proposal"};continue
        p=Policy(**c["policy"])
        if p.id!=c["policy_id"]:raise ValueError("policy mismatch")
        rows=evaluated(p,tasks,keep=True)
        (out/f"llm_{mode}_proofs.json").write_text(json.dumps(rows,separators=(",",":"))+"\n")
        rs[mode]=rows;summary[mode]=stats(rows)
        print(mode,summary[mode],flush=True)
    summary["paired"]=pair(rs["no_archive"],rs["archive"]) if len(rs)==2 else None
    summary["proposals"]=locked
    summary["scope"]="Same 1.5B model selects a global policy, identical CPU search tools and 100 fixed tasks; no direct model-alone reasoning benchmark."
    (out/"llm_pilot.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["no_archive","archive","evaluate"])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--model",type=Path)
    a=p.parse_args()
    if a.stage=="evaluate":evaluate(a.out)
    else:
        if a.model is None:p.error("--model is required")
        propose(a.out,a.model,a.stage)
