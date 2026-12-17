from dataclasses import dataclass
from typing import NamedTuple

import mlx.core as mx


class Forecast(NamedTuple):
    fitted: mx.array
    prediction: mx.array
    # Equal-sized, disjoint block estimates, whose mean is the prediction.
    blocks: mx.array
    # Prediction standard error per unit of iid residual noise.
    leverage: mx.array
    support: mx.array | None = None


@dataclass(frozen=True)
class Decision:
    status: str
    prediction: mx.array
    ci_low: mx.array
    ci_high: mx.array
    rho_hat: float
    uncertainty: float
    stability_score: float
    energy_score: float
    effective_sample_size: float
    reason: str
    diagnostics: tuple

    @property
    def accepted(self):
        return self.status == "ACCEPT"
