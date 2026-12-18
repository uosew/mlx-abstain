"""Independent industrial sources; no random window splits or test tuning."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupKFold
from mlx_abstain.regimes import OperatingRegimeGate
from mlx_abstain.signal_features import signal_window_features
from benchmarks.industrial_regimes import metrics


def run_fold(x, y, tr, ca, te, groups, method, small=False, margin=0.0):
    assert not (set(tr)&set(ca) or set(tr)&set(te) or set(ca)&set(te))
    gate = OperatingRegimeGate(method=method, alarm_rate=.03, n_regimes=1,
                               min_regime_rows=30, neighbors=3)
    gate.fit_reference(x[tr], y[tr])
    gate.calibrate(x[ca], groups=groups[ca], verified_healthy=True,
                   allow_small_sample=small, margin=margin)
    r = gate.batch(x[te])
    assert r['valid'].all()
    return r['alarm'], dict(**metrics(y[te], r['alarm']),
        calibration_rows=len(ca), calibration_rank_resolved=bool(gate.calibration_rank_resolved),
        threshold=float(gate.thresholds[0]))


def hydraulic(root):
    root=root/'hydraulic'
    p=np.loadtxt(root/'profile.txt')
    y=(p[:,:4] != [100,100,0,130]).any(axis=1).astype(int)
    h=np.flatnonzero(y==0)
    runs=np.split(h,np.where(np.diff(h)>1)[0]+1)
    assert [len(r) for r in runs]==[10,1,10]
    # Two test partitions have disjoint complete fault profiles; each
    # healthy test block is a complete contiguous healthy run.
    profile=np.unique(p[:,:4],axis=0,return_inverse=True)[1]
    fault=np.flatnonzero(y==1)
    x=[]
    # These are physical sensors, excluding computed efficiency indicators.
    for name in ['PS1','PS2','PS3','PS4','PS5','PS6','EPS1','FS1','FS2','TS1','TS2','TS3','TS4','VS1']:
        a=np.loadtxt(root/(name+'.txt'))
        x.append(signal_window_features(a))
    x=np.concatenate(x,axis=1)
    out={}
    for method,margin in [('knn',0.),('knn',1.),('knn',3.),('extra_trees',0.)]:
        rec=[]; yy=[]; pp=[]
        for i,(trf,tef) in enumerate(GroupKFold(2).split(fault,groups=profile[fault])):
            ca=runs[2-i*2]; test_h=runs[i*2]
            # Split the other healthy run into reference and calibration:
            # use the singleton plus 5 reference cycles; 5 calibration cycles.
            # No test healthy cycle is reused within a fold.
            tr=np.r_[fault[trf], runs[1], ca[:5]]
            cal=ca[5:]; te=np.r_[fault[tef],test_h]
            g=profile.copy()
            pred,m=run_fold(x,y,tr,cal,te,g,method,True,margin)
            m.update(test_healthy_rows=test_h.tolist(), calibration_rows_indices=cal.tolist(),
                     test_fault_profiles=sorted(set(profile[fault[tef]].tolist())))
            rec.append(m); yy.append(y[te]); pp.append(pred)
        out[method+(f'/margin{margin:g}' if margin else '')]=dict(summary=metrics(np.concatenate(yy),np.concatenate(pp)),folds=rec)
    # Secondary endpoints: component-specific supervision, with the other
    # components' condition combinations held out as nuisance regimes.
    # Each detector produces exactly one out-of-fold prediction per cycle.
    component_preds=[]
    for j,name,normal_value in [(0,'cooler',100),(1,'valve',100),(2,'pump',0),(3,'accumulator',130)]:
        vy=(p[:,j]!=normal_value).astype(int)
        nuisance=np.unique(p[:,[k for k in range(4) if k!=j]],axis=0,return_inverse=True)[1]
        spl=list(GroupKFold(4).split(x,vy,nuisance))
        pred_all=np.zeros(len(y),dtype=bool)
        seen=np.zeros(len(y),dtype=int)
        rec=[]
        for i,(_,te) in enumerate(spl):
            ca_all=spl[(i+1)%4][1]
            ca=ca_all[vy[ca_all]==0]
            tr=np.setdiff1d(np.arange(len(x)),np.r_[te,ca_all])
            pred,m=run_fold(x,vy,tr,ca,te,nuisance,'extra_trees',True)
            rec.append(m); pred_all[te]=pred; seen[te]+=1
        assert np.all(seen==1)
        out[name+'_only/extra_trees']=dict(summary=metrics(vy,pred_all),folds=rec)
        component_preds.append(pred_all)
    out['component_union/extra_trees']=dict(
        summary=metrics(y,np.any(component_preds,axis=0)),
        protocol='OR of four out-of-fold component detectors; different nuisance group splits per component; exploratory; no joint family-wise calibration')
    return dict(protocol='two-fold held-out exact fault profiles; healthy test runs held out; only five calibration cycles per fold; empirical maximum, no 3% rank resolution; secondary valve-only endpoint uses four grouped nuisance-profile folds',evaluations=out)


def cwru(root):
    from scipy.io import loadmat
    manifest=json.loads((root/'cwru_manifest.json').read_text())
    x=[]; y=[]; load=[]; group=[]; family=[]
    for i,(path,digest) in enumerate(sorted(manifest.items())):
        blob=root/'cwru'/path
        if hashlib.sha256(blob.read_bytes()).hexdigest()!=digest:
            raise ValueError('checksum mismatch '+path)
        mat=loadmat(blob)
        a=next(v for k,v in mat.items() if k.endswith('_DE_time')).ravel()
        n=len(a)//2048
        feat=signal_window_features(a[:n*2048].reshape(n,2048))
        normal=path.startswith('Normal/')
        f='normal' if normal else path.split('/')[1]
        l=int(Path(path).stem.rsplit('_',1)[1])
        x.append(feat); y.extend([int(not normal)]*n); load.extend([l]*n)
        group.extend([i]*n); family.extend([f]*n)
    x=np.concatenate(x); y=np.array(y); load=np.array(load)
    groups=np.array(group); family=np.array(family)
    out={}
    for method,margin in [('knn',0.),('knn',1.),('knn',3.),('extra_trees',0.)]:
        for unknown in [False,True] if method!='knn' else [False]:
            rec=[]; yy=[]; pp=[]; files=[]
            for l in range(4):
                for f in (['B','IR','OR'] if unknown else [None]):
                    ca=np.flatnonzero((load==(l+1)%4)&(y==0))
                    tr=np.flatnonzero((load!=l)&(load!=(l+1)%4)&((family!=f) if unknown else True))
                    te=np.flatnonzero((load==l)&((family==f)|(y==0) if unknown else True))
                    assert not (set(groups[tr])&set(groups[te]) or set(groups[ca])&set(groups[te]))
                    pred,m=run_fold(x,y,tr,ca,te,groups,method,margin=margin)
                    m.update(test_load=l,heldout_family=f)
                    rec.append(m); yy.append(y[te]); pp.append(pred)
                    for g in np.unique(groups[te]):
                        mask=groups[te]==g
                        files.append(dict(file=sorted(manifest)[g],label=int(y[te][mask][0]),alarm_fraction=float(pred[mask].mean())))
            out[method+(f'/margin{margin:g}' if margin else '')+('/heldout_family' if unknown else '')]=dict(summary=metrics(np.concatenate(yy),np.concatenate(pp)),folds=rec,files=files)
    return dict(protocol='nonoverlapping 2048-sample windows; load held out, next load normal calibration, remaining loads reference; heldout-family challenge repeats healthy test files',manifest=manifest,evaluations=out)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--dataset',choices=['hydraulic','cwru'],required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    res=globals()[a.dataset](a.root)
    a.output.write_text(json.dumps(res,indent=2)+'\n')
    print({k:v['summary'] for k,v in res['evaluations'].items()})
