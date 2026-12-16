"""Measured Arecibo test case, Zenodo 16780141. Run from the repository root."""
import argparse
from pathlib import Path

import digital_rf
import h5py
import numpy as np
from scipy import constants, fft


FS = 25_000_000
IPP = FS // 100
TX = 14765
N = 11000  # 440 us of the measured 444 us pulse
GATES = np.arange(18000, 220001, 500)
R = GATES * constants.c / (2 * FS * 1000)
F = fft.fftshift(fft.fftfreq(256, 5e-6))
PF = fft.fftshift(fft.fftfreq(N, 1 / FS))


def measurements(directory, limit):
    reader = digital_rf.DigitalRFReader(str(directory))
    first, last = reader.get_bounds('ch')
    if first != 36574175850000000:
        raise ValueError('Expected the original Zenodo Digital RF start index')
    count = [0, 0]
    plasma = np.zeros((2, 22, N))
    ion = np.zeros((len(R), len(F)))
    hybrid = [[], []]
    times = []
    aperture = []
    products = []
    direct = []
    for i in range((last - first + 1) // IPP):
        z = reader.read_vector_1d(first + i * IPP, IPP, 'ch')[TX:]
        tx = z[:N]
        peak = abs(tx).max()
        if peak < 1000:
            continue
        coded = int(abs(tx.mean()) < .8 * peak)
        if count[coded] >= limit:
            continue
        tx = tx.conj() / np.sqrt(np.mean(abs(tx)**2))
        gates = np.lib.stride_tricks.sliding_window_view(z, N)[25000:135000:5000]
        spectra = fft.fftshift(fft.fft(gates * tx), axes=1)
        plasma[coded] += abs(spectra)**2 / N
        count[coded] += 1
        if coded:
            # Sample the main lobe at 30 m delay spacing. Average over codes.
            if count[1] % 20 == 1:
                padded = np.pad(tx.conj(), 100)
                replicas = np.lib.stride_tricks.sliding_window_view(padded, N)[::5]
                aperture.append((replicas * tx).reshape(41, 88, 125).mean(2))
            times.append((first + i * IPP + TX) / FS)
        windows = np.lib.stride_tricks.sliding_window_view(z, N)[GATES[0]:GATES[-1]+1:500]
        # Coherent 5 us subintegrations retain the phase of the decoded voltage.
        v = (windows * tx).reshape(len(R), -1, 125).sum(axis=2) / np.sqrt(125.)
        if coded:
            a = v[R < 480]
            products.append(np.stack([(a[:, j:] * a[:, :-j].conj()).mean(1)
                                      for j in range(1, 88)], axis=1))
            ion += abs(fft.fftshift(fft.fft(v, 256, axis=1), axes=1))**2 / v.shape[1]
        sums = np.cumsum(np.pad(v, ((0, 0), (1, 0))), axis=1)
        coherent = (sums[:, 12:] - sums[:, :-12]) / np.sqrt(12.)
        # Ten of twelve blocks overlap. Remove their exact diagonal contribution.
        product = (coherent[:, 2:] * coherent[:, :-2].conj()).real
        energy = np.cumsum(np.pad(abs(v)**2, ((0, 0), (1, 0))), axis=1)
        diagonal = (energy[:, 12:-2] - energy[:, 2:-12]) / 12
        if coded:
            # Keep only 10–60 us separations in the direct overlapping product.
            adjacent = (a[:, 1:] * a[:, :-1].conj()).real
            prefix = np.pad(adjacent.cumsum(axis=1), ((0,0),(1,0)))
            # +1 pairs use earlier indices 1..11 and -1 pairs use 2..10.
            near = (prefix[:,12:-1] - prefix[:,1:-12]
                    + prefix[:,11:-2] - prefix[:,2:-11])
            far = (a[:,13:] * a[:,:-13].conj()).real
            cleaned = 12 * (product[R < 480] - diagonal[R < 480]) - near - far
            direct.append(cleaned.mean(1) / 113)
        hybrid[coded].append((product - diagonal).mean(axis=1))
        if count[coded] % 100 == 0:
            print(count, flush=True)
    if min(count) < 10:
        raise ValueError(f'Insufficient uncoded/coded pulses: {count}')
    # Mean Doppler power response of the measured, range-integrated main lobe.
    aperture = np.asarray(aperture)
    kernel = np.mean(abs(fft.fft(aperture, 3200, axis=2))**2, axis=(0, 1))
    return kernel, ion / count[1], [np.array(x) for x in hybrid], plasma / np.array(count)[:, None, None], times, count, products, direct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--limit', type=int, default=3000)
    args = parser.parse_args()
    kernel, ion, hybrid, plasma, times, count, products, direct = measurements(args.directory, args.limit)
    with h5py.File(args.output, 'x') as h:
        h.attrs['doi'] = '10.5281/zenodo.16780141'
        h['response_power'] = kernel
        h['response_frequency_hz'] = fft.fftfreq(3200, 5e-6)
        h['range_km'] = R
        h['frequency_hz'] = F
        h['plasma_frequency_hz'] = PF
        h['plasma_power'] = plasma
        h['plasma_range_km'] = np.arange(25000, 135000, 5000) * constants.c / (2 * FS * 1000)
        h["ion_power"] = ion
        h["direct_60us"] = np.asarray(direct)
        h["acf_per_pulse"] = np.asarray(products)
        h["lag_us"] = np.arange(5, 440, 5)
        h["hybrid_per_pulse"] = hybrid[1]
        h["lp_hybrid_per_pulse"] = hybrid[0]
        h['coded_unix_s'] = times
        h['uncoded_coded_counts'] = count


if __name__ == '__main__':
    main()
