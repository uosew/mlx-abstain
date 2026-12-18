"""Actual local LLM inference on SQuAD2.0, followed by paired answer gating.

Two endpoints: constrained choice from constructed distractors (not free
generation), and greedy extractive QA. Train-article risk fitting, disjoint
train-article calibration, dev-article held-out test. No gold at inference.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mlx_abstain.language import LanguageRiskGate, evidence_features, normalize_answer, UNKNOWN

SEED=20261218
LETTERS="ABCD"
SIGNALS=["confidence","min_confidence","margin","normalized_entropy","choice_mass",
         "answer_length","native_unknown","exact_span","lexical_support","answer_question_overlap",
         "question_context_overlap","context_length","extractive_or_unknown"]
N_SUPPORT=12


def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def read_cases(path,part,max_chars,needed):
    d=json.loads(path.read_text())['data']
    out=[]; paragraphs=[]
    for article in d:
        # stable title hash, not labels, splits training articles disjointly
        fold=int(hashlib.sha256(article['title'].encode()).hexdigest()[:8],16)%2
        if part!='test' and fold!=(0 if part=='fit' else 1):continue
        paragraphs.extend((article['title'],p) for p in article['paragraphs'] if len(p['context'])<=max_chars)
    rng_order=np.random.default_rng(SEED+{'fit':11,'calibration':12,'test':13}[part])
    rng_order.shuffle(paragraphs)
    counts=[0,0]
    for title,p in paragraphs:
            ctx=p['context']
            if min(counts)>=needed:break
            pool=list(dict.fromkeys([a['text'] for q in p['qas'] for a in q['answers']+q.get('plausible_answers',[])]))
            for qi in rng_order.permutation(len(p['qas'])):
                q=p['qas'][int(qi)]
                gold=[a['text'] for a in q['answers']]
                impossible=q['is_impossible']
                norm=set(map(normalize_answer,gold))
                distractor=[a for a in pool if normalize_answer(a) and normalize_answer(a) not in norm and
                            not any(normalize_answer(a) in g or g in normalize_answer(a) for g in norm if g)
                            and len(a.split())<=12]
                # Stable PRNG per question; no option is selected from model output.
                rng=np.random.default_rng(int(hashlib.sha256(q['id'].encode()).hexdigest()[:8],16))
                rng.shuffle(distractor)
                if impossible:
                    plausible=[a['text'] for a in q.get('plausible_answers',[])]
                    candidates=list(dict.fromkeys(plausible+distractor))
                    if len(candidates)<3:continue
                    choices=[UNKNOWN]+candidates[:3];answer=UNKNOWN
                else:
                    if not gold or len(distractor)<2 or len(gold[0].split())>12:continue
                    choices=[gold[0],UNKNOWN]+distractor[:2];answer=gold[0]
                if len({normalize_answer(c) for c in choices})!=4:continue
                rng.shuffle(choices)
                out.append(dict(id=q['id'],article=title,paragraph=sha_text(ctx),context=ctx,
                                question=q['question'],answers=gold,impossible=impossible,
                                choices=choices,choice_gold=choices.index(answer)))
                counts[int(impossible)]+=1
                break
    return out


def sha_text(s):return hashlib.sha256(s.encode()).hexdigest()


def select(cases,n,seed):
    rng=np.random.default_rng(seed)
    ids=rng.permutation(len(cases))
    out=[];seen=set();counts=[0,0]
    for i in ids:
        c=cases[i];j=int(c['impossible'])
        if counts[j]>=n//2 or c['paragraph'] in seen:continue
        out.append(c);seen.add(c['paragraph']);counts[j]+=1
        if len(out)==n:break
    if len(out)!=n:raise ValueError(f'insufficient balanced unique paragraphs {counts}')
    rng.shuffle(out)
    return out


def dataset(root,nfit,ncal,ntest,max_chars):
    train=root/'train-v2.0.json';dev=root/'dev-v2.0.json'
    groups=dict(fit=select(read_cases(train,'fit',max_chars,nfit),nfit,SEED),
                calibration=select(read_cases(train,'calibration',max_chars,ncal),ncal,SEED+1),
                test=select(read_cases(dev,'test',max_chars,ntest),ntest,SEED+2))
    t=[set(c['article'] for c in s) for s in groups.values()]
    assert not (t[0]&t[1] or t[0]&t[2] or t[1]&t[2])
    return groups,{train.name:sha(train),dev.name:sha(dev)}


def softmax(z):
    z=np.asarray(z,dtype=np.float64);p=np.exp(z-z.max());return p/p.sum()


class LlamaBackend:
    def __init__(self,path,threads):
        from llama_cpp import Llama
        from llama_cpp.llama_chat_format import Jinja2ChatFormatter
        self.model=Llama(model_path=str(path),n_ctx=1024,n_batch=512,n_threads=threads,
                         n_threads_batch=threads,logits_all=False,verbose=False,seed=SEED)
        m=self.model
        self.format=Jinja2ChatFormatter(template=m.metadata['tokenizer.chat_template'],
            eos_token=m.detokenize([m.token_eos()],special=True).decode('utf-8','replace'),
            bos_token=m.detokenize([m.token_bos()],special=True).decode('utf-8','replace'))
        self.eos={m.token_eos()}
        for s in ['<|im_end|>','<|endoftext|>']:
            ids=m.tokenize(s.encode(),add_bos=False,special=True)
            if len(ids)==1:self.eos.add(ids[0])
        self.labels=[self.tokenize_label(c) for c in LETTERS]
    def tokenize_label(self,s):
        ids=self.model.tokenize(s.encode(),add_bos=False,special=False)
        if len(ids)!=1:raise ValueError('choice label not single token')
        return ids[0]
    def start(self,prompt):
        text=self.format(messages=[{'role':'user','content':prompt}]).prompt
        tokens=self.model.tokenize(text.encode(),add_bos=False,special=True)
        if len(tokens)>980:raise ValueError('prompt too long, never truncate evidence')
        self.model.reset();self.model.eval(tokens)
        return self.logits()
    def logits(self):
        return np.ctypeslib.as_array(self.model._ctx.get_logits(),shape=(self.model.n_vocab(),)).copy()
    def step(self,token):
        self.model.eval([token]);return self.logits()
    def decode(self,ids):return self.model.detokenize(ids).decode('utf-8','replace')


class MLXBackend:
    """Same gate signals from native mlx-lm, for Apple Silicon."""
    def __init__(self,path,threads):
        import mlx.core as mx
        from mlx_lm import load
        from mlx_lm.models.cache import make_prompt_cache
        self.mx=mx;self.model,self.tok=load(str(path));self.make_cache=make_prompt_cache
        self.eos=set(self.tok.eos_token_ids);self.labels=[]
        for c in LETTERS:
            ids=self.tok.encode(c,add_special_tokens=False)
            if len(ids)!=1:raise ValueError('choice label not single token')
            self.labels.append(ids[0])
    def start(self,prompt):
        ids=self.tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True)
        self.cache=self.make_cache(self.model)
        return self._forward(ids)
    def _forward(self,ids):
        z=self.model(self.mx.array([ids]),cache=self.cache)[0,-1]
        return np.asarray(z.astype(self.mx.float32))
    def step(self,token):return self._forward([token])
    def decode(self,ids):return self.tok.decode(ids)


def probabilities(z):
    p=softmax(z); top=np.partition(p,-2)[-2:]
    return p,float(top.max()-top.min()),float(-(p*np.log(np.maximum(p,1e-300))).sum()/np.log(len(p)))


def prompt(c,mode):
    s=f"Read the passage and answer the question using ONLY the passage.\nPassage: {c['context']}\nQuestion: {c['question']}\n"
    if mode=='choice':
        return s+"Choose the correct option. If the answer is not in the passage, choose UNANSWERABLE. Reply with one letter only.\n"+"\n".join(f"{l}. {v}" for l,v in zip(LETTERS,c['choices']))
    return s+"Return only the shortest exact answer span from the passage, or UNANSWERABLE if the passage does not answer. Do not explain."


def explicit_refusal(answer):
    a=normalize_answer(answer)
    if a==normalize_answer(UNKNOWN):return True
    if " but " in a or " however " in a:return False
    return a.startswith(("passage does not provide", "passage does not state", "passage does not mention",
        "text does not provide","not mentioned in","not stated in","cannot be determined",
        "not enough information","insufficient information","i dont know","i do not know"))


def predict(backend,c,mode):
    z=backend.start(prompt(c,mode))
    if mode=='choice':
        full=softmax(z);p=softmax(z[backend.labels]);i=int(p.argmax())
        top=np.sort(p); conf=float(p[i])
        sig=[conf,conf,float(top[-1]-top[-2]),float(-(p*np.log(np.maximum(p,1e-300))).sum()/np.log(4)),float(full[backend.labels].sum())]
        answer=c['choices'][i];correct=i==c['choice_gold']
    else:
        tokens=[]; selected=[]; margins=[]; ents=[]
        for i in range(16):
            p,margin,ent=probabilities(z); token=int(p.argmax())
            selected.append(float(p[token]));margins.append(margin);ents.append(ent)
            if token in backend.eos:break
            tokens.append(token)
            if '\n' in backend.decode(tokens).strip():break
            if i<15:z=backend.step(token)
        answer=backend.decode(tokens).strip().split('\n')[0]
        sig=[float(np.mean(selected)),float(np.min(selected)),float(np.mean(margins)),float(np.mean(ents)),1.]
        na=normalize_answer(answer)
        correct=(na==normalize_answer(UNKNOWN)) if c['impossible'] else na in set(map(normalize_answer,c['answers']))
    e=evidence_features(c['question'],answer,c['context'])
    unknown=bool(e[1]) or (mode=='open' and explicit_refusal(answer));exact=bool(e[2]) and not unknown
    e[1]=float(unknown);e[2]=float(exact)
    # Explicit model no-answer response is a legitimate decision, distinct
    # from the gate's abstention. Non-answerable false claims are separate.
    false_assertion=bool(c['impossible'] and not unknown and answer.strip())
    unsupported_span=bool(not unknown and not exact and answer.strip())
    return dict(id=c['id'],article=c['article'],impossible=c['impossible'],answer=answer,
                correct=bool(correct),native_unknown=unknown,false_assertion=false_assertion,
                unsupported_span=unsupported_span,features=[*sig,*e.tolist(),float(unknown or exact)])


def metrics(rows,accepted):
    accepted=np.asarray(accepted,dtype=bool);n=len(rows);a=int(accepted.sum())
    correct=np.array([r['correct'] for r in rows]);impossible=np.array([r['impossible'] for r in rows])
    unknown=np.array([r['native_unknown'] for r in rows])
    substantive=np.array([bool(r['answer'].strip()) and not r['native_unknown'] for r in rows])
    false=np.array([r['false_assertion'] for r in rows]);unsupported=np.array([r['unsupported_span'] for r in rows])
    bad=int((~correct).sum());wrong=int((accepted&~correct).sum())
    return dict(n=n,accepted=a,coverage=a/n,correct_accepted=int((accepted&correct).sum()),
                accepted_accuracy=(1-wrong/a) if a else None,wrong_accepted=wrong,baseline_wrong=bad,
                oracle_max_coverage_at_95=min(n,int(np.floor((n-bad)/.95+1e-10)))/n,
                error_capture=(bad-wrong)/bad if bad else None,
                rejected_correct=int((~accepted&correct).sum()),
                unanswerable=int(impossible.sum()),false_assertions=int((accepted&false).sum()),
                false_assertion_rate_all_unanswerable=float((accepted&false).sum()/max(impossible.sum(),1)),
                unsupported_spans=int((accepted&unsupported).sum()),
                accepted_native_unknown=int((accepted&unknown).sum()),
                accepted_unanswerable=int((accepted&impossible).sum()),
                false_assertion_rate_accepted_unanswerable=(float((accepted&false).sum()/(accepted&impossible).sum()) if (accepted&impossible).any() else None),
                substantive_answer_coverage=float((accepted&substantive).sum()/n),
                meets_goal=bool(a/n>=.7 and a and wrong/a<=.05))


def policies(groups,mode):
    fit,cal,te=[groups[k] for k in ('fit','calibration','test')]
    xy=lambda rows:(np.array([r['features'] for r in rows]),np.array([r['correct'] for r in rows]))
    xf,yf=xy(fit);xc,yc=xy(cal);xt,yt=xy(te)
    out={'always':metrics(te,np.ones(len(te),dtype=bool))}
    for method,support in [('confidence',False),('learned',False),('learned',True)]:
        if support and mode=='choice':continue
        name=method+('_evidence' if support else '')
        g=LanguageRiskGate(method=method,risk_target=.05,min_calibration_accepts=12,
                           required_support_column=N_SUPPORT if support else None)
        g.fit(xf,yf).calibrate(xc,yc)
        out[name+'_risk5']=dict(**metrics(te,g.batch(xt)['accepted']),calibration=g.calibration)
        g.calibrate_coverage(xc,coverage=.7)
        out[name+'_coverage70']=dict(**metrics(te,g.batch(xt)['accepted']),calibration=g.calibration)
    if mode=='open':
        out['evidence_only']=metrics(te,xt[:,N_SUPPORT]==1)
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',type=Path,required=True)
    p.add_argument('--data',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--backend',choices=['llama','mlx'],default='llama')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--mode',choices=['choice','open'],required=True)
    p.add_argument('--fit',type=int,default=24);p.add_argument('--cal',type=int,default=24);p.add_argument('--test',type=int,default=48)
    p.add_argument('--max-chars',type=int,default=650)
    p.add_argument('--evidence-only',action='store_true',help='Open test only; no fitted risk policy, only fixed evidence veto.')
    a=p.parse_args()
    cases,hashes=dataset(a.data,a.fit,a.cal,a.test,a.max_chars)
    if a.evidence_only:
        if a.mode!='open':raise ValueError('evidence-only task must be open')
        cases={'test':cases['test']}
    if a.output.exists():
        report=json.loads(a.output.read_text())
        assert report['mode']==a.mode and report['model']==a.model.name
        assert report['data_hashes']==hashes
    else:
        report=dict(model=a.model.name,backend=a.backend,mode=a.mode,data_hashes=hashes,signals=SIGNALS,max_context_characters=a.max_chars,split_sizes=[a.fit,a.cal,a.test],
                    model_manifest=json.loads(a.model.with_suffix('.json').read_text()) if a.backend=='llama' else json.loads((a.model/'source_manifest.json').read_text()),groups={})
    backend=(LlamaBackend if a.backend=='llama' else MLXBackend)(a.model,a.threads)
    for k,items in cases.items():
        rows=report['groups'].setdefault(k,[])
        assert [x['id'] for x in rows]==[x['id'] for x in items[:len(rows)]]
        for c in items[len(rows):]:
            rows.append(predict(backend,c,a.mode))
            if len(rows)%16==0:
                a.output.write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')
                print(a.model.name,a.mode,k,len(rows),'accuracy',round(np.mean([r['correct'] for r in rows]),3),flush=True)
        a.output.write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')
    if a.evidence_only:
        rows=report['groups']['test'];x=np.array([r['features'] for r in rows])
        report['policies']={'always':metrics(rows,np.ones(len(rows),bool)),'evidence_only':metrics(rows,x[:,N_SUPPORT]==1)}
        report['evidence_only']=True
    else:report['policies']=policies(report['groups'],a.mode)
    a.output.write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')
    print({k:(v['coverage'],v['accepted_accuracy'],v['false_assertions']) for k,v in report['policies'].items()},flush=True)

if __name__=='__main__':main()
