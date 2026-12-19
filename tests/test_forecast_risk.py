import numpy as np
import pytest
from mlx_abstain import ForecastRiskGate


def sample(seed,n=500):
    rng=np.random.default_rng(seed)
    y=rng.normal(size=(n,32))
    regime=rng.integers(0,2,n)
    p=y+rng.normal(size=y.shape)*(.05+2*regime[:,None])
    f=rng.normal(size=n)
    t=f+rng.normal(size=n)*(.05+2*regime)
    return p,y,f,t


def test_separated_calibration_and_unchanged_predictions():
    gate=ForecastRiskGate(.5).fit(*sample(1)).calibrate(*sample(2))
    p,y,f,t=sample(3)
    r=gate.batch(p,y,f)
    np.testing.assert_array_equal(r['pred'],f)
    assert 0<r['accepted'].mean()<1
    assert (np.abs(t[r['accepted']]-f[r['accepted']])>.5).mean()<.05
    p[0,0]=np.nan
    assert not gate.batch(p,y,f)['accepted'][0]
    with pytest.raises(ValueError):
        gate.batch(p[:,:16],y[:,:16],f)


def test_no_eligible_threshold_abstains_everywhere():
    p,y,f,t=sample(4,100)
    g=ForecastRiskGate(.5,method='rolling').fit(p,y,f,f+2)
    g.calibrate(p,y,f,f+2)
    assert not g.batch(p,y,f)['accepted'].any()


def test_independent_bound_requires_explicit_assumption():
    g=ForecastRiskGate(.5,confidence=.95,method='rolling').fit(*sample(11))
    with pytest.raises(ValueError):
        g.calibrate(*sample(12))
    g.calibrate(*sample(12,3000),independent=True)
    assert g.calibration['upper'] is None or g.calibration['upper']<=.05


def test_no_calibration_or_invalid_target():
    g=ForecastRiskGate(.5)
    p,y,f,t=sample(5)
    with pytest.raises(RuntimeError):
        g.batch(p,y,f)
    g.fit(p,y,f,t)
    with pytest.raises(RuntimeError):
        g.batch(p,y,f)
    with pytest.raises(ValueError):
        g.calibrate(p,y,f,t[:-1])


def test_constant_score_and_finite_checks():
    p,y,f,t=sample(6)
    g=ForecastRiskGate(.5).fit(p,y,f,f).calibrate(p,y,f,f)
    assert g.batch(p,y,f)['accepted'].all()
    g.fit(p,y,f,f)
    with pytest.raises(RuntimeError):
        g.batch(p,y,f)


def test_coverage_policy_is_explicit_and_unlabeled():
    p,y,f,t=sample(21)
    g=ForecastRiskGate(.5,method='learned_residual').fit(*sample(20))
    g.calibrate_coverage(p,y,f,coverage=.7)
    assert g.calibration['policy']=='coverage_budget'
    assert g.calibration['upper'] is None
    assert 0<g.batch(p,y,f)['accepted'].mean()<1
