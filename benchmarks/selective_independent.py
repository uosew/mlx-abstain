"""One independent trajectory per example, unlike overlapping real windows."""
import argparse
import json
from pathlib import Path
import numpy as np
from mlx_abstain import ForecastRiskGate
from benchmarks.selective_forecast import synthetic, rows, flat, mk_model, stats, matrix_args

def pack(runs,model):
    entries=[rows(a) for a in runs]
    x=np.stack([a[-33:] for a,b in entries])
    y=np.stack([b[-33:] for a,b in entries])
    predictions=model(x.reshape(-1,x.shape[-1])).reshape(len(x),33)
    return dict(x=x,history=y[:,:-1],previous=predictions[:,:-1],
                forecast=predictions[:,-1],target=y[:,-1])

def run():
    train=synthetic(39301,60)
    x,y=flat(train)
    tol=float(np.quantile(np.abs(y-x[:,0]),.8))
    # Pre-fixed model family and scorer configuration; no model selection on test.
    model=mk_model('MLX-ARX-invariant',x,y)
    risk,cal,test=[pack(synthetic(39302+i,n),model) for i,n in enumerate([1500,2500,3000])]
    gate=ForecastRiskGate(tol,risk_target=.05,confidence=.95,method='learned_residual')
    gate.fit(*matrix_args(risk),context=risk['x'][:,-1])
    gate.calibrate(*matrix_args(cal),context=cal['x'][:,-1],independent=True)
    r=gate.batch(*matrix_args(test,False),context=test['x'][:,-1])
    return dict(protocol='one independently generated path per forecast; candidate thresholds fitted separately; simultaneous one-sided 95% Clopper-Pearson bounds with Bonferroni correction; synthetic only',
        tolerance=tol,fit_rows=len(risk['target']),calibration_rows=len(cal['target']),candidate_count=len(gate.candidates),
        calibration=gate.calibration,always=stats(test,np.ones(len(test['target']),dtype=bool),tol),
        gated=stats(test,r['accepted'],tol))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    r=run();a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');print(r)
