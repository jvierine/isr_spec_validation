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
    np.testing.assert_array_equal(h['fit/lag_us'][:], np.arange(10, 440, 5))
    assert obs.shape == (len(r), 172)
    chol = np.linalg.cholesky(h['fit/covariance_mean'][:])
    # 256-point zero padding prevents circular wrap for all 86 fitted lags.
    fft_acf = np.fft.ifft(np.fft.ifftshift(h['ion_power'][:len(r)], axes=1), axis=1)
    j = np.arange(2, 88)
    np.testing.assert_allclose(obs[:, :86] + 1j*obs[:, 86:],
                               fft_acf[:, j]*88/(88-j), atol=1e-4*abs(obs).max())
    assert obs.min() < 0
    residual = obs - h['fit/model_acf'][:]
    # Preserve the short-lag check on the original 24 complex lags.
    old = np.r_[0:47:2, 86:133:2]
    assert np.linalg.norm(residual[:, old]) < .55 * np.linalg.norm(obs[:, old])
    whitened = np.linalg.solve(chol, residual[:, :, None])
    assert np.mean(whitened**2) < 2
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

with h5py.File(sys.argv[2] if len(sys.argv)>2 else 'tables/examples/arecibo_plasma.h5') as dense, \
     h5py.File(sys.argv[1] if len(sys.argv)>1 else 'tables/examples/arecibo.h5') as h:
    ranges = dense['slant_range_km'][:]
    offsets = dense['offset_magnitude_hz'][:]
    bins = np.searchsorted(h['plasma_frequency_hz'][:], offsets)
    assert len(ranges) == 301 and dense.attrs['coded_pulses'] == 1533
    for i, r0 in enumerate(h['calibration/range_km'][:]):
        row = np.argmin(abs(ranges-r0))
        np.testing.assert_allclose(ranges[row], r0)
        trace = h['calibration/excess'][i]
        np.testing.assert_allclose(dense['fractional_excess'][:,row],
                                   np.stack([trace[-bins],trace[bins]]), atol=1e-6)
print('Both dense sidebands match all five calibration rows')

with h5py.File(sys.argv[1] if len(sys.argv)>1 else 'tables/examples/arecibo.h5') as h:
    merged = h['merged']
    for key in ('te_k', 'ti_k', 'velocity_positive_frequency_m_s'):
        np.testing.assert_array_equal(merged[key][:], h['fit/'+key][:])
    w = merged['weights'][:]
    np.testing.assert_allclose(w.sum(), 1)
    np.testing.assert_allclose(merged['previous_native_m3'][:] * merged['response_per_density'][:],
                               h['fit/observed_acf'][:, :11] @ w)
    weights = merged['range_weights'][:]
    np.testing.assert_allclose(weights.sum(1), 1)
    np.testing.assert_allclose(merged['ne_m3'][:], weights @ merged['ne_native_m3'][:])
    assert np.allclose(merged['range_sigma_km'][:][merged['range_km'][:] <= 150], 3)
    assert np.max(abs(np.interp(x, merged['range_km'][:], merged['ne_m3'][:])/anchors-1)) < .10
    np.testing.assert_allclose(merged['ne_native_m3'][:], merged['power'][:] / merged['response_per_density'][:])
    assert np.isfinite(merged['ne_m3'][:]).all()
print('Merged density and ACF parameter checks passed')

with h5py.File(sys.argv[3] if len(sys.argv)>3 else 'tables/examples/arecibo_ambiguity.h5') as h:
    d = h['range_offset_km'][:]
    kernel = h['response'][:]
    assert kernel.shape == (88,4401) and h.attrs['coded_pulses'] == 1533
    assert np.all(np.diff(d)>0) and d[2200] == 0
    assert np.allclose(kernel[:10,2200],1,atol=.01)
    assert abs(kernel[1].sum()) > 4*abs(kernel[2].sum())
print('Range–lag response checks passed')

with h5py.File(sys.argv[1] if len(sys.argv)>1 else 'tables/examples/arecibo.h5') as h:
    g = h['combined']
    x = g['range_km'][:]
    alpha = g['uncoded_weight'][:]
    assert np.all(np.diff(x)>0) and np.all(np.diff(alpha)>=0)
    assert np.all(alpha[x<=360]==0) and np.all(alpha[x>=420]==1)
    np.testing.assert_allclose(g['ne_m3'][:][x<=360], h['merged/ne_m3'][:][h['merged/range_km'][:]<=360])
    offset = g['uncoded_native_range_km'][:] - x[-1]
    keep = abs(offset)<=60
    assert keep.sum()==41 and abs(offset[keep].mean())<1e-6
    np.testing.assert_allclose(g['ne_m3'][-1], np.average(g['uncoded_native_m3'][:][keep],
                               weights=np.exp(-.5*(offset[keep]/40)**2)))
    assert np.all(g['conditional_sem_m3'][:]>0)
print('Combined profile and symmetric endpoint checks passed')

with h5py.File(sys.argv[2] if len(sys.argv)>2 else 'tables/examples/arecibo_plasma.h5') as plasma, \
     h5py.File(sys.argv[4] if len(sys.argv)>4 else 'tables/examples/arecibo_density.h5') as density:
    r = density['range_km'][:]
    ne = density['ne_m3'][:]
    pairs = density['pairs']
    assert np.all(np.diff(r)>0) and np.all(ne>0)
    assert np.all(np.diff(ne[(r>300)&(r<400)])<0)
    np.testing.assert_allclose(np.interp(pairs['range_km'][:],r,ne),pairs['ne_m3'][:])
    frequencies = pairs['signed_hz'][:]
    assert frequencies.shape == (249,2) and np.max(abs(frequencies.sum(1))) < 6900
    fp2 = (np.diff(frequencies,axis=1)[:,0]/2)**2 - 3*(860e6/c.c)**2*c.k*pairs['te_k'][:]/c.m_e
    np.testing.assert_allclose(fp2,pairs['fp_hz'][:]**2)
    raw = plasma['fractional_excess'][:]
    clean = density['filtered_excess'][:]
    for mask in [offsets<2.6e6,offsets>6.1e6]:
        ratio = clean[:,:,mask].std()/raw[:,:,mask].std()
        print('Off-line RMS ratio',ratio)
        assert ratio < .5
    np.testing.assert_allclose(clean[:,60:221:40].max(2),raw[:,60:221:40].max(2))
print('Paired density, transition and display checks passed')
