import mlx.core as mx

from mlx_abstain import AbstentionGate
from mlx_abstain.gate import policy

from .protocol import METHODS, OUT


def variants(model, x, full, th):
    for name in METHODS:
        d = (
            full
            if name == "balanced"
            else AbstentionGate.load(OUT / (name + ".json")).batch(model, x)
        )
        if name in ("ar", "hac", "jack", "bootstrap", "iid"):
            # Isolate scale estimation without conformal recalibration.
            w = d["scale"] * 1.959964
            c, _ = policy(d, w, **th)
            yield name, c, w
        else:
            yield name, d["code"], d["width"]
    for name, only in dict(
        energy=[2], uncertainty=[7], stability=[4], no_drift=[2, 4, 5, 6, 7, 9, 10, 11]
    ).items():
        yield name, policy(full, full["width"], only=only, **th)[0], full["width"]
    yield "baseline", mx.zeros_like(full["code"]), 1.959964 * full["local"]
