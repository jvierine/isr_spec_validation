"""Dense coded-pulse range–frequency profile from the Arecibo voltage recording."""
import sys

import digital_rf
import h5py
import numpy as np
from scipy import constants, fft
from scipy.ndimage import gaussian_filter1d, median_filter

from arecibo_example import FS, IPP, TX, N, PF


def run(directory, output):
    reader = digital_rf.DigitalRFReader(directory)
    first, last = reader.get_bounds('ch')
    if first != 36574175850000000:
        raise ValueError("Expected the Zenodo snippet start index")
    delays = np.arange(22500, 60001, 125)
    power = np.zeros((len(delays), N))
    count = 0
    for i in range((last-first+1)//IPP):
        z = reader.read_vector_1d(first+i*IPP, IPP, 'ch')[TX:]
        tx = z[:N]
        peak = abs(tx).max()
        if peak < 1000 or abs(tx.mean()) >= .8*peak:
            continue
        replica = tx.conj() / np.sqrt(np.mean(abs(tx)**2))
        gates = np.lib.stride_tricks.sliding_window_view(z,N)[22500:60001:125]
        spectra = fft.fft(gates * replica, axis=1, workers=4, overwrite_x=True)
        power += abs(spectra)**2 / N
        count += 1
        if count % 100 == 0:
            print(count, flush=True)
    if count != 1533:
        raise ValueError("Incomplete coded pulse set")
    power = fft.fftshift(power/count, axes=1)
    relative = power / median_filter(power, (1,151)) - 1
    excess = gaussian_filter1d(relative, 2, axis=1)
    bins = np.flatnonzero((PF >= 2e6) & (PF <= 6.5e6))
    with h5py.File(output,'x') as h:
        h.attrs['doi'] = '10.5281/zenodo.16780141'
        h.attrs['coded_pulses'] = count
        h.attrs['frequency_order'] = 'negative then positive sideband, both by increasing magnitude'
        h.attrs['power_units'] = 'receiver counts squared'
        h['slant_range_km'] = delays * constants.c / (2 * FS * 1000)
        h['offset_magnitude_hz'] = PF[bins]
        for key, values in [('power',power),('fractional_excess',excess)]:
            h[key] = np.stack([values[:, -bins],values[:, bins]]).astype('f4')


if __name__ == '__main__':
    run(*sys.argv[1:])
