"""Joint range fit of the measured coded-pulse ion spectra."""
import sys

import h5py
import numpy as np
from scipy import constants as c, optimize
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.special import expit

from calculate import spectrum


def fit(r, freq, power, pulses, kernel):
    # Each knot controls both adjacent intervals. Density varies on finer scales.
    grids = [np.r_[r[:65:2], r[69:-1:5], r[-1]], *[np.linspace(r[0], r[-1], 13)] * 3]
    bases = [np.stack([np.interp(r, grid, row) for row in np.eye(len(grid))], 1)
             for grid in grids]
    offsets = np.cumsum([0] + list(map(len, grids)))
    use = abs(freq) < 14e3
    side = (abs(freq) > 18e3) & (abs(freq) < 34e3)
    background = power[:, side].mean(1, keepdims=True)
    data = power[:, use] - background
    sigma = np.maximum(power[:, use], background) / np.sqrt(pulses)
    # Convolve with the measured main-lobe response on the 62.5 Hz grid.
    fine = np.arange(-40000, 40001, 250.)
    bins = np.rint((fine[:, None] - freq[use]) / 62.5).astype(int)
    response = kernel[bins]
    response /= response.sum(0)
    molecular = expit((190 - r[:, None]) / 15)

    def model(params):
        density, ti, ratio, velocity = params[:, :, None]
        shifted = fine - 2 * 430e6 * velocity / c.c
        # Evaluate the two ion susceptibilities together at each range.
        ions = [('O+', 16., 1 - molecular), ('NO+', 30., molecular)]
        total = spectrum(430e6, density * 1e11, ti, ti * ratio, ions, shifted)[2]
        return density * (300 / r[:, None])**2 * (total @ response) * 1e9

    def profiles(x):
        logn, ti, ratio, vi = [b @ v for b, v in zip(bases, np.split(x, offsets[1:-1]))]
        return np.array([np.exp(logn), 1000 * ti, ratio, 100 * vi])

    penalty = np.zeros((sum(len(g)-2 for g in grids), offsets[-1]))
    row = 0
    for i, scale in enumerate([.12, .2, .25, .8]):
        n = len(grids[i])
        penalty[row:row+n-2, offsets[i]:offsets[i+1]] = np.diff(np.eye(n), 2, axis=0) / scale
        row += n-2

    def residual(x):
        return np.r_[((model(profiles(x)) - data) / sigma).ravel(), penalty @ x]

    def jacobian(x):
        pred = model(profiles(x))
        blocks = []
        for i, basis in enumerate(bases):
            perturbed = x.copy()
            perturbed[offsets[i]:offsets[i+1]] += 1e-5
            grad = (model(profiles(perturbed)) - pred) / (1e-5 * sigma)
            blocks.append((grad[:, :, None] * basis[:, None, :]).reshape(data.size, -1))
        return np.vstack([np.hstack(blocks), penalty])

    def expand(values):
        return np.repeat(values, list(map(len, grids)))

    result = optimize.least_squares(residual, expand([0., 1., 1.5, 0.]), jac=jacobian,
                                    bounds=(expand([-8., .15, .85, -5.]), expand([6., 4., 5., 5.])),
                                    max_nfev=70, ftol=1e-6)
    if not result.success:
        raise RuntimeError(result.message)
    params = profiles(result.x)
    return params, data, model(params), freq[use], background[:, 0]


def plasma_pairs(h):
    f = h['plasma_frequency_hz'][:]
    power = h['plasma_power'][1]
    excess = gaussian_filter1d(power / median_filter(power, (1, 151)) - 1, 2, axis=1)
    bins = np.flatnonzero((f > 2e6) & (f < 9e6))
    strength = np.minimum(excess[:, bins], excess[:, -bins])
    peaks = bins[strength.argmax(1)]
    return h['plasma_range_km'][:], f[peaks], strength.max(1)


def run(source, output):
    with h5py.File(source) as h:
        ranges = h['range_km'][:]
        r = ranges[ranges < 480]
        frequencies = h['frequency_hz'][:]
        kernel = h['response_power'][:]
        raw = h['ion_power'][:len(r)]
        counts = h['uncoded_coded_counts'][:]
        pr, pf, strength = plasma_pairs(h)
        hybrid = h['hybrid_per_pulse'][:]
        long = h['lp_hybrid_per_pulse'][:]
    valid = (pr >= 170) & (pr < 310) & (strength > .05)
    if valid.sum() < 3:
        raise ValueError('Too few paired plasma lines for calibration')
    pr, pf = pr[valid], pf[valid]
    gain = 1.
    for iteration in range(5):
        (density, ti, ratio, velocity), data, model, fit_freq, bg = fit(r, frequencies, raw / gain, counts[1], kernel)
        te = ti * ratio
        # Bohm-Gross approximation at the monostatic scattering wave number.
        k = 4 * np.pi * 430e6 / c.c
        omega2 = (2 * np.pi * pf)**2 - 3 * k**2 * c.k * np.interp(pr, r, te) / c.m_e
        anchors = c.epsilon_0 * c.m_e / c.e**2 * omega2
        if np.any(anchors <= 0):
            raise ValueError('Nonphysical plasma frequency')
        ne = density * 1e11
        factors = np.interp(pr, r, ne) / anchors
        change = np.median(factors)
        if abs(change - 1) < .005:
            break
        gain *= change
    else:
        raise ValueError('Density calibration did not converge')
    print('plasma anchors', np.c_[pr, pf/1e6, anchors/1e11, factors])
    print('gain', gain, 'counts', counts)
    with h5py.File(output, 'x') as out:
        out.attrs['doi'] = '10.5281/zenodo.16780141'
        out.attrs["range"] = "Slant range in km from transmit delay"
        out.attrs["power"] = "Receiver counts squared, plasma axis 0 uncoded then coded"
        out.attrs["response"] = "Relative power, delay averaged over +/-0.60 km"
        out.attrs["velocity"] = "Positive at positive complex FFT offset, no pointing correction"
        out['uncoded_coded_counts'] = counts
        out['fit/range_km'] = r
        out['fit/ne_m3'] = ne
        out['fit/te_k'] = te
        out['fit/ti_k'] = ti
        out['fit/velocity_positive_frequency_m_s'] = velocity
        out['fit/frequency_hz'] = fit_freq
        out['fit/observed_power'] = data * gain
        out['fit/model_power'] = model * gain
        out['fit/background_power'] = bg * gain
        out['calibration/range_km'] = pr
        out['calibration/frequency_hz'] = pf
        out['calibration/ne_m3'] = anchors
        out['calibration/fit_over_anchor'] = factors
        out['calibration/gain'] = gain
        with h5py.File(source) as measurements:
            for key in ['plasma_range_km', 'plasma_frequency_hz', 'plasma_power',
                        'response_frequency_hz', 'response_power', 'coded_unix_s']:
                measurements.copy(key, out)
        for name, values in [('coded', hybrid), ('uncoded', long)]:
            # Average adjacent gates before estimating the pulse sampling error.
            blocks = values[:, :400].reshape(len(values), -1, 10).mean(2)
            x = ranges[:400].reshape(-1, 10).mean(1)
            estimate = blocks.mean(0) * x**2
            sigma = blocks.std(0, ddof=1) * x**2 / np.sqrt(len(blocks))
            overlap = (x > 300) & (x < 420)
            scale = np.median(np.interp(x[overlap], r, ne) / estimate[overlap])
            if not np.isfinite(scale) or scale <= 0:
                raise ValueError("Invalid overlap scale")
            out[name + "/scale"] = scale
            print(name, 'hybrid', np.round(np.c_[x, estimate*scale/1e11, sigma*scale/1e11][::3], 3))
            out[name + '/range_km'] = x
            out[name + '/ne_proxy_m3'] = estimate * scale
            out[name + '/pulse_sem_m3'] = sigma * abs(scale)


if __name__ == '__main__':
    run(*sys.argv[1:])
