"""Frozen point forecasts, calibrated selective risk, chronological/group splits.

Application tolerance is defined once per source as the training-only 80th
percentile of the persistence absolute error; it is not tuned on test outcomes.
Only actual forecast errors, not machine-fault labels, drive risk decisions.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import mlx.core as mx
from mlx_abstain import CausalGate, ForecastRiskGate
from examples.nonharmonic import Predictor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import train_test_split

SEED=20261218
HISTORY=32
LAGS=(0,1,2,4,8)
TARGET_RISK=.03
MIN_COVERAGE=.70

def rows(a):
    t=np.arange(max(LAGS),len(a)-1)
    x=np.concatenate([a[t-k] for k in LAGS]+[np.stack([a[t-k,0] for k in range(8)],1).std(1)[:,None]],axis=1)
    return x.astype('float32'),a[t+1,0].astype('float32')


def flat(runs):
    pairs=[rows(a) for a in runs]
    return np.concatenate([p[0] for p in pairs]),np.concatenate([p[1] for p in pairs])


def group_rows(runs, model, stride):
    xs=[]; ys=[]; ts=[]; ps=[]; fs=[]; gids=[]
    for i,a in enumerate(runs):
        x,y=rows(a)
        if len(y)<=HISTORY: continue
        p=np.asarray(model(x),dtype=np.float32)
        assert p.shape==y.shape
        idx=np.arange(HISTORY,len(y),stride)
        hist=idx[:,None]+np.arange(-HISTORY,0)
        xs.append(x[np.c_[hist,idx]])
        ys.append(y[hist]);ts.append(y[idx]);ps.append(p[hist]);fs.append(p[idx])
        gids.extend([i]*len(idx))
    return dict(x=np.concatenate(xs),history=np.concatenate(ys),target=np.concatenate(ts),
                previous=np.concatenate(ps),forecast=np.concatenate(fs),groups=np.array(gids))


def matrix_args(d, labeled=True):
    return (d['previous'],d['history'],d['forecast'])+((d['target'],) if labeled else ())


def stats(d, accept, tol):
    abs_err=np.abs(d['forecast']-d['target'])
    bad=abs_err>tol
    n=len(bad); a=int(accept.sum()); errors=int((accept&bad).sum())
    good=int((~bad).sum()); wrong=int(bad.sum())
    counts=dict(rows=n,accepted=a,accepted_errors=errors,errors=wrong,
                rejected_correct=int((~accept&~bad).sum()),rejected_errors=int((~accept&bad).sum()))
    return dict(**counts,coverage=a/n,accepted_accuracy=(1-errors/a) if a else None,
                error_capture=counts['rejected_errors']/wrong if wrong else None,
                correct_rejected=counts['rejected_correct']/good if good else None,
                accepted_mae=float(abs_err[accept].mean()) if a else None,
                overall_mae=float(abs_err.mean()),
                meets_goal=bool(a/n>=MIN_COVERAGE and a and errors/a<=.05))


def risk_curve(cal,test,cal_scores,test_scores,tol):
    # Coverage levels are chosen on calibration scores, not test labels.
    return {str(c):stats(test,test_scores<=np.quantile(cal_scores,c),tol)
            for c in [.25,.5,.7,.9,1.]}


def mk_model(kind,x,y):
    if kind=='Persistence': return lambda a:a[:,0].astype('float32')
    if kind.endswith('-invariant'):
        # Work with lagged differences, not absolute sensor levels. Select
        # a shrinkage toward persistence using only the base-training tail.
        n=(x.shape[1]-1)//len(LAGS)
        def transform(a):
            current=a[:,:n]
            return np.concatenate([a[:,k*n:(k+1)*n]-current for k in range(1,len(LAGS))]+[a[:,-1:]],1).astype('float32')
        z=transform(x); dy=y-x[:,0]
        cut=int(.8*len(z))
        probe=mk_model(kind.removesuffix('-invariant'),z[:cut],dy[:cut])
        delta=probe(z[cut:])
        strength=min([0.,.25,.5,.75,1.],key=lambda q:float(np.mean(np.abs(dy[cut:]-q*delta))))
        base=mk_model(kind.removesuffix('-invariant'),z,dy)
        return lambda a:(a[:,0]+strength*base(transform(a))).astype('float32')
    if kind.endswith('-delta'):
        base=mk_model(kind.removesuffix('-delta'),x,y-x[:,0])
        return lambda a:(a[:,0]+base(a)).astype('float32')
    if kind=='MLX-ARX' or kind=='MLX-MLP32':
        m=Predictor(x,y,0 if kind=='MLX-ARX' else 32)
        def predict(a): return np.asarray(m(mx.array(a,dtype=mx.float32)),dtype=np.float32)
        return predict
    m=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=15,min_samples_leaf=20,
                                     l2_regularization=1.,random_state=SEED).fit(x,y)
    return lambda a:m.predict(a).astype('float32')


def evaluate(name,runs,stride,delta=False,invariant=False):
    train,risk,cal,test=runs
    xtr,ytr=flat(train)
    tol=max(float(np.quantile(np.abs(ytr-xtr[:,0]),.8)),1e-6)
    result=dict(source=name,tolerance=tol,stride=stride,
                split_lengths=[[len(a) for a in s] for s in runs],models={})
    for kind in (['MLX-ARX-invariant','MLX-MLP32-invariant','GradientBoosting-invariant'] if invariant else ['Persistence','MLX-ARX-delta','MLX-MLP32-delta','GradientBoosting-delta'] if delta else ['MLX-ARX','MLX-MLP32','GradientBoosting']):
        model=mk_model(kind,xtr,ytr)
        rmse=max(float(np.sqrt(np.mean((model(xtr)-ytr)**2))),1e-6)
        dr,dc,dt=[group_rows(s,model,stride) for s in (risk,cal,test)]
        # Identical frozen point predictions for all decision policies.
        base=CausalGate(lambda a:mx.array(model(np.asarray(a)),dtype=mx.float32),min_energy=None)
        to_mx=lambda d:(mx.array(d['x']),mx.array(d['history']))
        base.fit(*to_mx(dc),mx.array(dc['target']),training_rmse=rmse)
        ob=base.batch(*to_mx(dt))
        np.testing.assert_allclose(np.asarray(ob['pred']),dt['forecast'],rtol=2e-5,atol=2e-5)
        entry=dict(training_rmse=rmse,n_risk=len(dr['target']),n_cal=len(dc['target']),
                   policies={'always':stats(dt,np.ones(len(dt['target']),dtype=bool),tol),
                             'original':stats(dt,np.asarray(ob['code'])==0,tol),
                             'original_interval':stats(dt,(np.asarray(ob['code'])==0)&(np.asarray(ob['width'])<=tol),tol)})
        for method in (['learned','learned_residual'] if invariant else ['rolling','learned','learned_residual'] if delta else ['rolling','learned']):
            gate=ForecastRiskGate(tol,risk_target=TARGET_RISK,method=method)
            gate.fit(*matrix_args(dr),context=dr['x'][:,-1]).calibrate(*matrix_args(dc),context=dc['x'][:,-1])
            r=gate.batch(*matrix_args(dt,False),context=dt['x'][:,-1])
            sc,_=gate.score(*matrix_args(dc,False),context=dc['x'][:,-1])
            entry['policies'][method]=stats(dt,r['accepted'],tol)
            entry[method+'_calibration']=gate.calibration
            entry[method+'_curve']=risk_curve(dc,dt,sc,r['score'],tol)
            # Fixed 70% calibration-coverage operating point, not tuned to test.
            entry['policies'][method+'_70']=entry[method+'_curve']['0.7']
            if invariant:
                # Nominal policy is separate from the conservative 3% policy.
                gate.risk_target=.05
                gate.calibrate(*matrix_args(dc),context=dc['x'][:,-1])
                nominal=gate.batch(*matrix_args(dt,False),context=dt['x'][:,-1])
                entry['policies'][method+'_nominal5']=stats(dt,nominal['accepted'],tol)
                entry[method+'_nominal5_calibration']=gate.calibration
        result['models'][kind]=entry
        print(name,kind,{k:(round(v['coverage'],3),None if v['accepted_accuracy'] is None else round(v['accepted_accuracy'],3)) for k,v in entry['policies'].items()},flush=True)
    return result


def thermal():
    raw=np.loadtxt('examples/data/m4_thermal_sample.csv',delimiter=',',skiprows=1)
    a,b=np.split(raw[:,1:],np.flatnonzero(np.diff(raw[:,0])<=0)+1)
    return ([a[:850]],[a[850:1400]],[a[1400:]],[b])


def skab(root):
    import pandas as pd
    paths=sorted([*root.glob('valve*.csv'),*root.glob('other*.csv')])
    families=[p.name.split('_')[0] for p in paths]
    tr,rest=train_test_split(np.arange(len(paths)),test_size=.65,random_state=SEED,stratify=families)
    # The small valve2 family prevents further stratification; full run separation remains.
    risk,rest=train_test_split(rest,test_size=.67,random_state=SEED+1)
    cal,te=train_test_split(rest,test_size=.5,random_state=SEED+2)
    cols=['Volume Flow RateRMS','Pressure','Current','Temperature','Thermocouple','Voltage','Accelerometer1RMS','Accelerometer2RMS']
    load=lambda p:pd.read_csv(p,sep=';')[cols].to_numpy(dtype=float)
    return ([load(root/'normal.csv'),*[load(paths[i]) for i in tr]],
            [load(paths[i]) for i in risk],[load(paths[i]) for i in cal],[load(paths[i]) for i in te]),[[paths[i].name for i in s] for s in (tr,risk,cal,te)]


def hydraulic(root):
    # Forecast the mean pump power of the next COMPLETE 60-second cycle.
    # Only measurements of completed prior cycles enter prediction.
    sensor=['EPS1','PS1','PS2','FS1','TS1','VS1']
    a=np.column_stack([np.loadtxt(root/(s+'.txt')).mean(1) for s in sensor])
    return ([a[:900]],[a[900:1350]],[a[1350:1800]],[a[1800:]])


def airquality(root):
    import pandas as pd
    d=pd.read_csv(root/'AirQualityUCI.csv',sep=';',decimal=',')
    cols=['T','RH','AH','PT08.S1(CO)','PT08.S2(NMHC)','PT08.S3(NOx)','PT08.S4(NO2)','PT08.S5(O3)']
    a=d[cols].to_numpy(dtype=float)
    a=a[~np.isnan(a).all(1)]
    chunks=np.split(a,[int(len(a)*q) for q in [.4,.6,.8]])
    def contiguous(c):
        valid=np.isfinite(c).all(1)&(c!=-200).all(1)
        ix=np.flatnonzero(valid)
        blocks=np.split(ix,np.flatnonzero(np.diff(ix)>1)+1)
        return [c[b] for b in blocks if len(b)>HISTORY+max(LAGS)+1]
    return tuple(contiguous(c) for c in chunks)


def synthetic(seed,n):
    rng=np.random.default_rng(seed); runs=[]
    for i in range(n):
        t=180
        u=rng.normal(size=t); mode=np.zeros(t)
        mode[0]=rng.integers(0,2)
        for k in range(1,t):mode[k]=1-mode[k-1] if rng.random()<.035 else mode[k-1]
        z=np.zeros(t); z[0]=rng.normal()
        for k in range(t-1):
            z[k+1]=.8*z[k]+.35*np.tanh(u[k])+rng.normal()*(.04+.48*mode[k])
        # Regime is unobserved by the models; only z and u supplied.
        runs.append(np.column_stack([z,u]))
    return runs


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--skab',type=Path,required=True)
    p.add_argument('--hydraulic',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--only',choices=['thermal','skab','hydraulic','synthetic','airquality'])
    p.add_argument('--airquality',type=Path)
    p.add_argument('--delta',action='store_true')
    p.add_argument('--invariant',action='store_true')
    a=p.parse_args()
    constructors={'thermal':lambda:(thermal(),4),
                  'skab':lambda:(skab(a.skab)[0],4),
                  'hydraulic':lambda:(hydraulic(a.hydraulic),1),
                  'synthetic':lambda:(tuple(synthetic(SEED+i,n) for i,n in enumerate([45,40,40,80])),4)}
    if a.airquality is not None: constructors['airquality']=lambda:(airquality(a.airquality),2)
    report=dict(protocol='point error > shared training persistence 80th percentile; empirical calibration target 3%; goal test risk <=5% and coverage >=70%; no independent-row coverage claim',results={})
    for name in constructors:
        if a.only and name!=a.only: continue
        runs,stride=constructors[name]()
        report['results'][name]=evaluate(name,runs,stride,a.delta,a.invariant)
        if name=='skab': report['results'][name]['file_split']=skab(a.skab)[1]
        a.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':main()
