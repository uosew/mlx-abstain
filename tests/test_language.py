import numpy as np
import pytest
from mlx_abstain import LanguageRiskGate, evidence_features


def sample(seed,n=500):
    rng=np.random.default_rng(seed)
    q=rng.random(n); valid=rng.integers(0,2,n)
    x=np.c_[q,valid]
    correct=(q>.35)&(valid==1)
    return x,correct


def test_language_gate_selects_and_never_uses_test_labels():
    x,y=sample(1)
    g=LanguageRiskGate(required_support_column=1).fit(x,y)
    g.calibrate(*sample(2))
    t,z=sample(3)
    r=g.batch(t)
    assert 0<r['accepted'].mean()<1
    assert z[r['accepted']].mean()>=.95
    assert (t[r['accepted'],1]==1).all()
    t[0,0]=np.nan
    assert not g.batch(t)['accepted'][0]


def test_gate_fail_closed_and_coverage():
    x,y=sample(4)
    g=LanguageRiskGate(method='confidence',required_support_column=1).fit(x,y)
    g.calibrate(x,np.zeros(len(y)))
    assert not g.batch(x)['accepted'].any()
    g.calibrate_coverage(x,coverage=.7)
    assert (x[g.batch(x)['accepted'],1]==1).all()
    assert g.calibration['risk'] is None


def test_independence_and_shape():
    x,y=sample(5)
    g=LanguageRiskGate(confidence=.95).fit(x,y)
    with pytest.raises(ValueError):g.calibrate(x,y)
    with pytest.raises(RuntimeError):g.batch(x)
    g.calibrate(x,y,independent=True)
    with pytest.raises(ValueError):g.batch(x[:,0:1])


def test_evidence_is_lexical_only():
    x=evidence_features('Where?','Rome','The capital is Rome.')
    assert x[2]==1
    assert evidence_features('Where?','Paris','The capital is Rome.')[2]==0
    assert evidence_features('Where?','UNANSWERABLE','The capital is Rome.')[1]==1


def test_record_verifier_checks_evidence_not_hidden_gold():
    from mlx_abstain import verify_record_answer
    r={'capital':'Rome','population':'1'}
    assert verify_record_answer(r,'capital','Rome')['accepted']
    assert not verify_record_answer(r,'capital','Paris')['accepted']
    assert verify_record_answer(r,'currency','UNANSWERABLE')['accepted']
    assert not verify_record_answer(r,'currency','Euro')['accepted']
    assert not verify_record_answer({'value':3},'value','3')['accepted']


def test_decide_never_releases_rejected_text():
    x,y=sample(23)
    g=LanguageRiskGate(method='confidence').fit(x,y)
    g.calibrate(x,np.zeros(len(y)))
    rejected=g.decide('This might be false.',[.99,1])
    assert rejected['status']=='ABSTAIN' and rejected['answer'] is None
