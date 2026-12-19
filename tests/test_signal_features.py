import numpy as np
import pytest
from mlx_abstain.signal_features import signal_window_features


def test_window_features_are_independent_and_finite():
    x = np.vstack([np.ones(64), np.sin(np.arange(64) * .5), np.zeros(64)])
    f = signal_window_features(x)
    assert f.shape == (3, 22)
    assert np.isfinite(f).all()
    np.testing.assert_allclose(f[1], signal_window_features(x[1:2])[0])
    assert f[0, 0] == 1
    assert f[0, 1] == 0


@pytest.mark.parametrize('bad', [np.zeros((2, 8)), np.zeros(64), np.full((1, 32), np.nan)])
def test_invalid_windows(bad):
    with pytest.raises(ValueError):
        signal_window_features(bad)


def test_persistence_causal_reset():
    from mlx_abstain.signal_features import persistent_alarm
    a = [1, 1, 1, 0, 1, 1, 1]
    v = [1, 1, 1, 0, 1, 1, 1]
    np.testing.assert_array_equal(persistent_alarm(a,v), [0,0,1,0,0,0,1])
