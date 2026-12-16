"""Regression checks for the complete Zenodo example."""
import sys
import h5py
import numpy as np
from scipy import constants as c

with h5py.File(sys.argv[1] if len(sys.argv) > 1 else 'tables/examples/arecibo.h5') as h:
    np.testing.assert_array_equal(h['uncoded_coded_counts'][:], [1067, 1533])
    r = h['fit/range_km'][:]
    ne = h['fit/ne_m3'][:]
    assert np.all(np.diff(r) > 0) and 210 < r[ne.argmax()] < 250
    obs = h['fit/observed_acf'][:]
    np.testing.assert_array_equal(h['fit/lag_us'][:], np.arange(10, 241, 10))
    assert obs.shape == (len(r), 48)
    np.linalg.cholesky(h['fit/covariance_mean'][:])
    # For lags up to 40 blocks the 128-point zero-padded FFT has no wrap.
    fft_acf = np.fft.ifft(np.fft.ifftshift(h['ion_power'][:len(r)], axes=1), axis=1)
    j = np.arange(2, 41, 2)
    np.testing.assert_allclose(obs[:, :20] + 1j*obs[:, 24:44],
                               fft_acf[:, j]*88/(88-j), atol=1e-4*abs(obs).max())
    assert obs.min() < 0
    assert np.linalg.norm(obs - h['fit/model_acf'][:]) < .55 * np.linalg.norm(obs)
    x = h['calibration/range_km'][:]
    f = h['calibration/frequency_hz'][:]
    np.testing.assert_allclose(f / 1e6, [4.248, 5.359, 5.834, 5.298, 4.648], atol=.005)
    te = np.interp(x, r, h['fit/te_k'][:])
    fp2 = f**2 - 3 * (860e6 / c.c)**2 * c.k * te / c.m_e
    anchors = fp2 * (2*np.pi)**2 * c.epsilon_0 * c.m_e / c.e**2
    np.testing.assert_allclose(anchors, h['calibration/ne_m3'][:])
    assert abs(np.median(h['calibration/gain_only_ratios'][:]) - 1) < .005
    np.testing.assert_allclose(np.interp(x, r, ne), anchors, rtol=.03)
    assert h['uncoded/range_km'][-1] > 1290
    for group in ('coded', 'uncoded'):
        y = h[group + '/ne_proxy_m3'][:]
        err = h[group + '/pulse_sem_m3'][:]
        assert np.isfinite(y).all() and np.all(err > 0)
        assert 1e10 < y[24] < 4e10 and y[24] > 3 * err[24]
print('Arecibo regression checks passed')
