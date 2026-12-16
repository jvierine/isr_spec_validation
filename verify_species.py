"""Check the joint solution, observations and sampling estimates."""
import sys
import h5py
import numpy as np

with h5py.File(sys.argv[1] if len(sys.argv)>1 else 'tables/examples/arecibo_species.h5') as h:
    r = h['range_km'][:]
    assert np.all(np.diff(r)>0)
    for name in ['fit','no_offset']:
        g = h[name]
        fractions = np.stack([g[key+'_fraction'][:] for key in ['o','no','he','h']])
        np.testing.assert_allclose(fractions.sum(0),1.)
        assert np.all(fractions>=0)
        for key in ['ti_k','te_k','ne_m3']:
            assert np.all(g[key][:]>0)
    for key in h['se']:
        reps = h['jackknife/'+key][:]
        assert reps.shape == (12,len(r)) and np.isfinite(reps).all()
        np.testing.assert_allclose(reps.std(0)*np.sqrt(11),h['se/'+key][:])
    for key in ['coded','long']:
        g = h[key]
        delta = g['modeled'][:]-g['measured'][:]
        assert delta.shape == (len(g['range_km']),2*len(h['lag_us']))
        z = np.linalg.solve(np.linalg.cholesky(g['covariance'][:]),delta[:,:,None])
        print(key,'RMS whitened residual',np.sqrt(np.mean(z**2)))
        assert np.mean(z**2)<3.
    assert h.attrs['cost_without_helium']>h.attrs['cost']
