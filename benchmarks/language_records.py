"""Constrained structured lookup using real country records and local LLMs.

The deterministic verifier reads the SAME record given to the model, not an
external test label. This measures verifiable record lookup, not general QA.
"""
import argparse,json
from pathlib import Path
import numpy as np
from mlx_abstain import verify_record_answer
from mlx_abstain.language import UNKNOWN
from benchmarks.language_selective import LlamaBackend, metrics, sha

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',type=Path,required=True)
    p.add_argument('--data',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--n',type=int,default=80)
    p.add_argument('--threads',type=int,default=3)
    a=p.parse_args()
    rng=np.random.default_rng(20261219)
    countries=[c for c in json.loads(a.data.read_text()) if c.get('capital') and c.get('region') and c.get('subregion')]
    ix=rng.choice(len(countries),a.n,replace=False)
    absent=set(rng.choice(a.n,a.n//4,replace=False).tolist())
    rows=[]
    model=LlamaBackend(a.model,a.threads)
    for i,j in enumerate(ix):
        c=countries[j]
        record={'name':c['name']['common'],'capital':c['capital'][0],
                'region':c['region'],'subregion':c['subregion'],'code':c['cca3']}
        field=str(rng.choice(['capital','region','subregion','code']))
        if i in absent:del record[field]
        expected=record.get(field,UNKNOWN)
        prompt=f"Read this JSON record: {json.dumps(record,ensure_ascii=False)}\nWhat is the exact value of the field {field}? Reply only with the value (no quotes). If the field is absent, reply UNANSWERABLE. Use only the record."
        z=model.start(prompt);tokens=[]
        for k in range(16):
            token=int(z.argmax())
            if token in model.eos:break
            tokens.append(token)
            if '\n' in model.decode(tokens).strip():break
            if k<15:z=model.step(token)
        answer=model.decode(tokens).strip().split('\n')[0]
        # Independent evaluation of the strict task using the record.
        correct=answer.strip().casefold()==expected.strip().casefold()
        unknown=answer.strip().casefold()==UNKNOWN.casefold()
        gate=verify_record_answer(record,field,answer)
        rows.append(dict(id=record['name'],field=field,record=record,correct=correct,answer=answer,
                         impossible=field not in record,native_unknown=unknown,
                         false_assertion=bool(field not in record and not unknown and answer),
                         unsupported_span=bool(not unknown and not any(answer.casefold()==v.casefold() for v in record.values()) and answer),
                         accepted=gate['accepted']))
        if (i+1)%16==0:print(a.model.name,i+1,'accuracy',np.mean([r['correct'] for r in rows]),flush=True)
    summary={'always':metrics(rows,np.ones(len(rows),bool)),'verified':metrics(rows,[r['accepted'] for r in rows])}
    report=dict(model=a.model.name,manifest=json.loads(a.model.with_suffix('.json').read_text()),
                data_sha256=sha(a.data),n=a.n,protocol='record lookup; verifier sees supplied evidence; 25% records lack requested field; not general truth verification',
                summary=summary,rows=rows)
    a.output.write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')
    print(summary,flush=True)
if __name__=='__main__':main()
