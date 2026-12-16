"""Delete contiguous pulse groups and refit the coded ACF using fixed calibration."""
import sys
import numpy as np
import h5py
from arecibo_profile import fit, range_operator


def run(source, profile, ambiguity, output):
    with h5py.File(source) as h, h5py.File(profile) as p:
        r = h['range_km'][:]
        r = r[r<666]
        lag = h['lag_us'][1:]
        kernel = range_operator(ambiguity, r, lag)
        a = h['acf_per_pulse'][:,:,1:]
        y = np.concatenate((a.real,a.imag),axis=2).astype(float)
        raw = y.mean(0)
        centered = (y-raw).transpose(1,2,0)
        cov = centered @ centered.transpose(0,2,1)/(len(y)*(len(y)-1))
        gain = p['calibration/gain'][()]
        white = np.linalg.inv(np.linalg.cholesky(cov))*gain
        anchors = p['calibration/range_km'][:],p['calibration/frequency_hz'][:]
        weights = p['merged/weights'][:]
        x = p['merged/range_km'][:]
        direct = h['direct_60us'][:,:len(x)].astype(float)
        params, model, state = fit(r,lag,raw/gain,white,kernel,anchors,return_state=True)
        np.testing.assert_allclose(params[0,:len(x)]*1e11,p['fit/ne_m3'][:],rtol=1e-4)
        rows = []
        for block in np.array_split(np.arange(len(y)),16):
            left = len(y)-len(block)
            data = (raw*len(y)-y[block].sum(0))/left
            par, pred = fit(r,lag,data/gain,white,kernel,anchors,initial=state)
            power = (direct.sum(0)-direct[block].sum(0))/left
            rows.append(power * par[0,:len(x)]*1e11 / (gain*(pred[:len(x),:len(weights)] @ weights)))
            print(len(rows),flush=True)
        with h5py.File(output,'x') as out:
            out['range_km'] = x
            out['delete_block_ne_m3'] = rows
            out['block_sizes'] = [len(b) for b in np.array_split(np.arange(len(y)),16)]
            out.attrs['fixed'] = 'Gain, selected plasma frequencies, covariance weights'


if __name__ == '__main__':
    run(*sys.argv[1:])
