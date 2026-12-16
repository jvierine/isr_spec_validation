"""Check alternating lag residuals with pulse groups and shifted gates."""
import sys
import digital_rf
import h5py
import numpy as np
from arecibo_example import GATES, FS, TX, IPP, N


def contrast(x):
    return ((x[...,1:-1] - (x[...,:-2]+x[...,2:])/2)*(-1.)**np.arange(13)).mean(-1)


def run(directory, measurements, profile, output):
    reader = digital_rf.DigitalRFReader(directory)
    with h5py.File(profile) as h, h5py.File(measurements) as m:
        r = h['fit/range_km'][:]
        model = h['fit/model_acf'][:,:15]
        pulses = m['acf_per_pulse'][:,:len(r),1:16].real.astype(float)
        times = m['coded_unix_s'][:]
    center = np.argmin(abs(r-240))
    offsets = np.arange(-250,251,25)
    shifted = []
    for t in times:
        start = 1462967034*FS + round((t - 1462967034)*100)*IPP + TX
        z = reader.read_vector_1d(start, GATES[center]+250+N, 'ch')
        tx = z[:N].conj()/np.sqrt(np.mean(abs(z[:N])**2))
        windows = np.lib.stride_tricks.sliding_window_view(z,N)[GATES[center]+offsets]
        v = (windows*tx).reshape(len(offsets),88,125).sum(2)/np.sqrt(125.)
        acf = np.fft.ifft(abs(np.fft.fft(v,176,axis=1))**2,axis=1).real[:,2:17]/np.arange(86,71,-1)
        shifted.append(acf)
    shifted = np.array(shifted)
    np.testing.assert_allclose(shifted[:,10].mean(0),pulses[:,center].mean(0),atol=1e-4*model[center,0])
    x = r[center]+offsets*(r[1]-r[0])/500
    residual = contrast(pulses)-contrast(model)
    delta = contrast(shifted)-np.interp(x,r,contrast(model))
    mask = (r>180)&(r<350)
    # Resample whole pulses together to retain correlations between range gates.
    a = residual[:,mask]
    se = a.std(0,ddof=1)/np.sqrt(len(a))
    z = a.mean(0)/se
    rng = np.random.default_rng(123)
    null = rng.choice([-1.,1.],size=(4000,len(a))) @ (a-a.mean(0))/len(a)/se
    with h5py.File(output,'x') as h:
        h['range_km'] = r[mask]
        h['contrast_z'] = z
        h['null_max_abs_z'] = abs(null).max(1)
        h['shift_range_km'] = x
        h['shift_z'] = delta.mean(0)/delta.std(0,ddof=1)*np.sqrt(len(delta))
        h['half_z'] = [q.mean()/q.std(ddof=1)*np.sqrt(len(q)) for q in np.array_split(delta[:,10],2)]
        print('shift', h['shift_z'][:].round(2),'halves',h['half_z'][:])
        print('fraction of centered trials exceeding observed maximum',np.mean(abs(null).max(1)>=abs(z).max()))


if __name__ == '__main__':
    run(*sys.argv[1:])
