"""Model-independent selective prediction of excessive *forecast errors*.

Never uses the future target at inference. The base point forecast is unchanged.
The empirical calibration option makes no distribution-free claim for time
series. For genuinely independent calibration examples, optional simultaneous
binomial upper bounds cover the finite family of thresholds fixed at risk fit.
"""
import numpy as np


class ForecastRiskGate:
    """Learn when a frozen one-step model exceeds an application error tolerance.

    Fit on labeled forecasts not used for base-model training, then calibrate on
    another disjoint set. Each history contains only already realized targets
    and their forecasts (made before those targets were observed). Context
    must be available at the current forecast origin. Never adapt on test data.

    risk_target is the maximum *conditional* fraction of excessive errors
    among accepted forecasts; it is not the fraction of all errors caught.
    """

    def __init__(self, tolerance, *, risk_target=.05, min_calibration_accepts=40,
                 confidence=None, method="learned", seed=42):
        if not np.isfinite(tolerance) or tolerance <= 0 or not 0 < risk_target < 1:
            raise ValueError("positive tolerance and risk_target in (0,1) required")
        if not isinstance(min_calibration_accepts, int) or min_calibration_accepts < 1:
            raise ValueError("min_calibration_accepts must be a positive integer")
        if confidence is not None and not 0 < confidence < 1:
            raise ValueError("confidence must be in (0,1)")
        if method not in ("learned", "learned_residual", "rolling"):
            raise ValueError("unknown risk score")
        self.tolerance = float(tolerance)
        self.risk_target = float(risk_target)
        self.min_calibration_accepts = min_calibration_accepts
        self.confidence = confidence
        self.method = method
        self.seed = seed
        self.model = None
        self.threshold = None

    def _features(self, previous, observed, forecast, context):
        p, y, f = (np.asarray(a, dtype=float) for a in (previous, observed, forecast))
        if p.ndim != 2 or p.shape != y.shape or p.shape[1] < 8 or f.shape != (len(p),):
            raise ValueError("expected matching [batch, history>=8], forecast [batch]")
        c = np.empty((len(p), 0)) if context is None else np.asarray(context, dtype=float)
        if c.ndim != 2 or len(c) != len(p):
            raise ValueError("expected context [batch, features]")
        valid = np.isfinite(p).all(1) & np.isfinite(y).all(1) & np.isfinite(f) & np.isfinite(c).all(1)
        # Fill invalid rows for feature calculation only; batch never accepts them.
        p, y, f, c = [np.where(np.isfinite(a), a, 0.) for a in (p, y, f, c)]
        with np.errstate(over="ignore", invalid="ignore"):
            r = (y-p)/self.tolerance
            d = np.abs(r)
            parts = [f/self.tolerance, (f-y[:,-1])/self.tolerance,
                     (f-p[:,-1])/self.tolerance, y[:,-1]/self.tolerance,
                     (y[:,-1]-y[:,0])/self.tolerance, y.std(1)/self.tolerance]
            for k in sorted(set([4,8, min(16,p.shape[1]),p.shape[1]])):
                er, ae = r[:,-k:], d[:,-k:]
                parts.extend([er.mean(1),ae.mean(1),np.sqrt(np.mean(er**2,1)),
                              np.max(ae,1),np.mean(ae>1,1),np.median(ae,1)])
            # Translation-invariant variant omits absolute signal levels and
            # raw context; useful when the operating level shifts.
            x = np.column_stack([v for i,v in enumerate(parts) if i not in (0,3)]) if self.method=="learned_residual" else np.column_stack([*parts, c])
            rolling = .5*np.mean(d[:,-8:]>1,1)+.5*np.mean(d>1,1)
        valid &= np.isfinite(x).all(1) & np.isfinite(rolling)
        return x, rolling, valid

    def _target(self, target, forecast):
        t = np.asarray(target,dtype=float)
        p = np.asarray(forecast,dtype=float)
        if t.shape != p.shape or not len(t) or not np.isfinite(t).all():
            raise ValueError("one finite target per forecast required")
        return np.abs(t-p)>self.tolerance

    def fit(self, previous, observed, forecast, target, *, context=None):
        x, rolling, valid = self._features(previous, observed, forecast, context)
        bad = self._target(target, forecast)
        if not valid.all():
            raise ValueError("risk fitting requires finite inputs")
        model = None
        constant = float(bad.mean())
        if self.method != "rolling" and np.unique(bad).size>1:
            from sklearn.ensemble import HistGradientBoostingClassifier
            model = HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=12,
                min_samples_leaf=20,l2_regularization=2.,learning_rate=.07,
                random_state=self.seed).fit(x,bad)
        self.model, self.constant = model, constant
        self.n_features = x.shape[1]
        self.history_length = np.asarray(previous).shape[1]
        s = self._score(x,rolling)
        # Candidate set fixed before seeing calibration or test outcomes.
        self.candidates = np.unique(np.r_[np.quantile(s,np.linspace(0,1,51)),np.inf])
        self.threshold = None
        return self

    def _score(self,x,rolling):
        if self.method == "rolling":
            return rolling
        if self.model is None:
            return np.full(len(x),self.constant)
        return self.model.predict_proba(x)[:,1]

    def score(self, previous, observed, forecast, *, context=None):
        if not hasattr(self,"candidates"):
            raise RuntimeError("fit risk first")
        x,rolling,valid = self._features(previous,observed,forecast,context)
        if x.shape[1] != self.n_features or np.asarray(previous).shape[1]!=self.history_length:
            raise ValueError("fit/inference shape mismatch")
        scores = np.full(len(x),np.inf)
        if valid.any():
            scores[valid] = self._score(x[valid],rolling[valid])
        return scores,valid

    def calibrate(self, previous, observed, forecast, target, *, context=None,
                  independent=False):
        if self.confidence is not None and independent is not True:
            raise ValueError("binomial bounds require independently sampled calibration rows")
        s,valid = self.score(previous,observed,forecast,context=context)
        bad = self._target(target,forecast)
        if not valid.all():
            raise ValueError("calibration requires finite inputs")
        self.threshold = -np.inf
        self.calibration = dict(accepted=0,errors=0,risk=None,upper=None)
        self.curve=[]
        for threshold in self.candidates:
            accept=s<=threshold
            n=int(accept.sum())
            errors=int(bad[accept].sum())
            risk=errors/n if n else None
            upper=risk
            if self.confidence is not None and n:
                from scipy.stats import beta
                alpha=(1-self.confidence)/len(self.candidates)
                upper=1. if errors==n else float(beta.ppf(1-alpha,errors+1,n-errors))
            row=dict(threshold=float(threshold),accepted=n,errors=errors,risk=risk,upper=upper)
            self.curve.append(row)
            if n>=self.min_calibration_accepts and upper is not None and upper<=self.risk_target:
                self.threshold=float(threshold)
                self.calibration=dict(accepted=n,errors=errors,risk=risk,upper=upper)
        return self

    def calibrate_coverage(self, previous, observed, forecast, *, coverage=.7,
                           context=None):
        """Set an explicit acceptance-budget policy, NOT a risk guarantee.

        A score quantile controls calibration coverage approximately; ties
        can increase it, and deployment coverage can shift. No future target
        or test label participates. A separate labeled audit is necessary.
        """
        if not 0 < coverage <= 1:
            raise ValueError("coverage must be in (0,1]")
        if self.confidence is not None:
            raise ValueError("coverage-policy calibration has no confidence bound")
        s,valid = self.score(previous,observed,forecast,context=context)
        if not len(s) or not valid.all():
            raise ValueError("coverage calibration requires finite nonempty inputs")
        self.threshold = float(np.quantile(s,coverage))
        self.calibration = dict(accepted=int((s<=self.threshold).sum()),
            errors=None,risk=None,upper=None,policy="coverage_budget")
        self.curve=[]
        return self

    def batch(self, previous, observed, forecast, *, context=None):
        if self.threshold is None:
            raise RuntimeError("calibrate first")
        s,valid=self.score(previous,observed,forecast,context=context)
        accept=valid & (s<=self.threshold)
        return dict(pred=np.asarray(forecast),score=s,valid=valid,accepted=accept,
                    abstain=~accept,reason=np.where(~valid,"invalid",
                        np.where(accept,"accepted","forecast_risk")))
