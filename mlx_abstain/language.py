"""Model-agnostic selective acceptance for language-model answers.

A score is not a truth certificate. Gold correctness is used only during
risk fitting and calibration, never at inference.
"""
import math
import re
import string
import numpy as np

UNKNOWN = "UNANSWERABLE"


def normalize_answer(text):
    """SQuAD-style normalization for evidence and extractive evaluation."""
    text = str(text).lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", text).split())


def evidence_features(question, answer, context):
    """Lexical signals only, not semantic entailment."""
    q, a, c = map(normalize_answer, (question, answer, context))
    at, ct, qt = a.split(), set(c.split()), set(q.split())
    unknown = a == normalize_answer(UNKNOWN)
    exact = bool(a and (" "+a+" ") in (" "+c+" ")) and not unknown
    support = sum(t in ct for t in at)/max(len(at), 1)
    return np.array([len(at), float(unknown), float(exact), support,
                     len(set(at)&qt)/max(len(set(at)),1),
                     len(qt&ct)/max(len(qt),1), math.log1p(len(c.split()))],float)


def _matrix(features):
    x=np.asarray(features,dtype=float)
    if x.ndim!=2 or not x.shape[1]:
        raise ValueError("features must have shape [batch,signals]")
    return x


class LanguageRiskGate:
    """Calibrate risk of a wrong answer, not a machine alarm.

    confidence_column indexes a higher-is-better model signal.
    method=learned learns from all signals; method=confidence is a baseline.
    required_support_column optionally enforces a binary task-specific
    evidence check, appropriate only when the task demands extraction.
    Threshold candidates are fixed before calibration. If none qualify,
    abstain on every item. Coverage mode has no risk guarantee.
    """
    def __init__(self, *, risk_target=.05, min_calibration_accepts=30,
                 confidence=None, method="learned", confidence_column=0,
                 required_support_column=None, seed=42):
        if not 0<risk_target<1 or not isinstance(min_calibration_accepts,int) or min_calibration_accepts<1:
            raise ValueError("invalid calibration policy")
        if confidence is not None and not 0<confidence<1:
            raise ValueError("confidence must be in (0,1)")
        if method not in ("learned","confidence"):
            raise ValueError("unknown answer score")
        if not isinstance(confidence_column,int) or confidence_column<0:
            raise ValueError("invalid confidence column")
        if required_support_column is not None and (not isinstance(required_support_column,int) or required_support_column<0):
            raise ValueError("invalid support column")
        self.risk_target=risk_target
        self.min_calibration_accepts=min_calibration_accepts
        self.confidence=confidence
        self.method=method
        self.confidence_column=confidence_column
        self.required_support_column=required_support_column
        self.seed=seed
        self.threshold=None

    def _labels(self,correct,n):
        y=np.asarray(correct)
        if y.shape!=(n,) or not np.isin(y,[0,1]).all() or n==0:
            raise ValueError("one binary correctness label per answer")
        return ~y.astype(bool)

    def _eligible(self,x):
        valid=np.isfinite(x).all(1)
        if self.required_support_column is None:return valid,valid.copy()
        return valid,valid & (x[:,self.required_support_column]==1)

    def _score(self,x):
        if self.method=="confidence":return -x[:,self.confidence_column]
        if self.model is None:return np.full(len(x),self.constant)
        return self.model.predict_proba(x)[:,1]

    def fit(self,features,correct):
        x=_matrix(features); bad=self._labels(correct,len(x))
        if not np.isfinite(x).all():raise ValueError("nonfinite risk fitting features")
        if self.confidence_column>=x.shape[1] or (self.required_support_column is not None and self.required_support_column>=x.shape[1]):
            raise ValueError("signal index out of bounds")
        model=None
        if self.method=="learned" and np.unique(bad).size>1:
            from sklearn.ensemble import HistGradientBoostingClassifier
            model=HistGradientBoostingClassifier(max_iter=70,max_leaf_nodes=8,
                min_samples_leaf=12,l2_regularization=2.,learning_rate=.07,
                random_state=self.seed).fit(x,bad)
        self.model=model;self.constant=float(bad.mean());self.n_features=x.shape[1]
        s=self._score(x)
        self.candidates=np.unique(np.r_[np.quantile(s,np.linspace(0,1,31)),np.inf])
        self.threshold=None
        return self

    def score(self,features):
        if not hasattr(self,"candidates"):raise RuntimeError("fit risk first")
        x=_matrix(features)
        if x.shape[1]!=self.n_features:raise ValueError("signal schema changed")
        valid,eligible=self._eligible(x)
        s=np.full(len(x),np.inf)
        if valid.any():s[valid]=self._score(x[valid])
        return s,valid,eligible

    def calibrate(self,features,correct,*,independent=False):
        if self.confidence is not None and independent is not True:
            raise ValueError("confidence bounds need independent identically distributed calibration items")
        s,valid,eligible=self.score(features)
        bad=self._labels(correct,len(s))
        if not valid.all():raise ValueError("nonfinite calibration features")
        self.threshold=-np.inf;self.calibration=dict(accepted=0,errors=0,risk=None,upper=None)
        for t in self.candidates:
            a=eligible&(s<=t);n=int(a.sum());k=int(bad[a].sum())
            if n<self.min_calibration_accepts:continue
            risk=k/n;upper=risk
            if self.confidence is not None:
                from scipy.stats import beta
                upper=1. if k==n else float(beta.ppf(1-(1-self.confidence)/len(self.candidates),k+1,n-k))
            if upper<=self.risk_target:
                self.threshold=float(t)
                self.calibration=dict(accepted=n,errors=k,risk=risk,upper=upper)
        return self

    def calibrate_coverage(self,features,*,coverage=.7):
        """Set a coverage budget from scores only, not a risk guarantee."""
        if self.confidence is not None or not 0<coverage<=1:raise ValueError("invalid coverage policy")
        s,valid,eligible=self.score(features)
        if not len(s) or not valid.all():raise ValueError("invalid calibration rows")
        target=math.ceil(coverage*len(s))
        scores=np.sort(s[eligible])
        self.threshold=float(scores[min(target,len(scores))-1]) if len(scores) else -np.inf
        self.calibration=dict(policy="coverage_budget",accepted=int((eligible&(s<=self.threshold)).sum()),risk=None,upper=None)
        return self

    def batch(self,features):
        if self.threshold is None:raise RuntimeError("calibrate first")
        s,valid,eligible=self.score(features)
        accepted=eligible&(s<=self.threshold)
        return dict(score=s,valid=valid,accepted=accepted,abstain=~accepted,
                    reason=np.where(~valid,"invalid",np.where(~eligible,"evidence_check",np.where(accepted,"accepted","answer_risk"))))


    def decide(self, answer, signals):
        """Return the original text only when accepted, never fabricate a replacement."""
        if not isinstance(answer,str):
            raise ValueError("answer must be text")
        r=self.batch(np.asarray(signals,dtype=float)[None,:])
        accepted=bool(r["accepted"][0])
        return dict(status="ACCEPT" if accepted else "ABSTAIN",
                    answer=answer if accepted else None,
                    reason=str(r["reason"][0]),score=float(r["score"][0]) if np.isfinite(r["score"][0]) else None)


def verify_record_answer(record, field, answer):
    """Deterministic verifier for a strict string-valued record lookup.

    The record is provided to the model as evidence, not a held-out gold
    label. The caller must trust that record and explicitly specify the field.
    Missing field requires the literal no-answer sentinel. This does not
    verify free-form reasoning, semantic truth, or the source record itself.
    """
    if not isinstance(record,dict) or not isinstance(field,str) or not isinstance(answer,str):
        raise ValueError("expected record dictionary, field and answer strings")
    expected=record.get(field,UNKNOWN)
    if not isinstance(expected,str) or not expected.strip():
        return dict(accepted=False,reason="invalid_evidence")
    canonical=lambda s:" ".join(s.casefold().split())
    ok=canonical(answer)==canonical(expected)
    return dict(accepted=ok,reason="verified_record" if ok else "record_mismatch")
