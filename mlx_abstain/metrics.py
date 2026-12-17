import mlx.core as mx


def risk_coverage(errors, uncertainty):
    """Ascending uncertainty, empirical risk at each nonempty retained prefix."""
    if errors.ndim != 1 or errors.shape != uncertainty.shape or not errors.size:
        raise ValueError("equal nonempty vectors required")
    n = mx.arange(1, errors.size + 1)
    risk = mx.cumsum(errors[mx.argsort(uncertainty)]) / n
    return n / errors.size, risk, mx.mean(risk)
