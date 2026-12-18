from importlib.metadata import version as _distribution_version

__version__ = _distribution_version("mlx-abstain")

from .multistep import MultiStepGate
from .multisensor import MultiSensorGate
from .regimes import OperatingRegimeGate, RegimeFeatures, RegimeContext
from .signal_features import signal_window_features, persistent_alarm
from .language import LanguageRiskGate, evidence_features, verify_record_answer
from .epistemic import CertifiedEpistemicEngine
from .forecast_risk import ForecastRiskGate
from .causal import CausalGate
from .gate import AbstentionGate
from .models import Harmonic
from .streaming import Stream
from .types import Decision, Forecast

__all__ = [
    "MultiStepGate",
    "MultiSensorGate",
    "OperatingRegimeGate",
    "RegimeFeatures",
    "RegimeContext",
    "signal_window_features",
    "persistent_alarm",
    "ForecastRiskGate",
    "CertifiedEpistemicEngine",
    "LanguageRiskGate",
    "evidence_features",
    "verify_record_answer",
    "CausalGate",
    "AbstentionGate",
    "Decision",
    "Forecast",
    "Harmonic",
    "Stream",
]
