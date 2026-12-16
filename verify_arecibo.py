"""Regression checks for the complete Zenodo example."""
import sys
import h5py
import numpy as np
from scipy import constants as c

with h5py.File(sys.argv[1] if len(sys.argv) > 1 else 'tables/examples/arecibo.h5') as h:
    np.testing.assert_array_equal(h['uncoded_coded_counts'][:], [1067, 1533])
    r = h['fit/range_km'][:]
    ne = h['fit/ne_m3'][:]
    assert np.all(np.diff(r) > 0) and abs(r[ne.argmax()] - 240) < 4
    obs = h['fit/observed_power'][:]
    assert obs.shape == (len(r), len(h['fit/frequency_hz']))
    assert obs.min() < 0
    assert np.linalg.norm(obs - h['fit/model_power'][:]) < .4 * np.linalg.norm(obs)
    x = h['calibration/range_km'][:]
    f = h['calibration/frequency_hz'][:]
    np.testing.assert_allclose(f / 1e6, [4.248, 5.359, 5.834, 5.298, 4.648], atol=.005)
    te = np.interp(x, r, h['fit/te_k'][:])
    fp2 = f**2 - 3 * (860e6 / c.c)**2 * c.k * te / c.m_e
    anchors = fp2 * (2*np.pi)**2 * c.epsilon_0 * c.m_e / c.e**2
    np.testing.assert_allclose(anchors, h['calibration/ne_m3'][:])
    assert abs(np.median(np.interp(x, r, ne) / anchors) - 1) < .005
    for group in ('coded', 'uncoded'):
        y = h[group + '/ne_proxy_m3'][:]
        err = h[group + '/pulse_sem_m3'][:]
        assert np.isfinite(y).all() and np.all(err > 0)
        assert 1e10 < y[24] < 4e10 and y[24] > 3 * err[24]
print('Arecibo regression checks passed')
