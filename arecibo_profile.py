"""Joint range fit of the measured coded-pulse complex lag products."""
import sys

import h5py
import numpy as np
from scipy import constants as c, optimize, sparse
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.special import expit

from calculate import spectrum


def range_operator(path, r, lag):
    with h5py.File(path) as h:
        d = h['range_offset_km'][:]
        a = h['response'][:]
        np.testing.assert_array_equal(h['lag_us'][2:],lag)
    # Project scatterer delays onto the two surrounding profile nodes.
    step = r[1]-r[0]
    u = d / step
    kernel = a[2:] / a[0,abs(d)<.61].real.sum()
    rows, cols, weights = [], [], []
    n = len(lag)
    for k in range(-22,23):
        value = kernel @ np.maximum(1-abs(u-k),0)
        i = np.arange(max(0,-k),min(len(r),len(r)-k))
        idx = (i[:,None]*n+np.arange(n)).ravel()
        rows.append(idx)
        cols.append(idx+k*n)
        weights.append(np.tile(value,len(i)))
    return sparse.csr_matrix((np.concatenate(weights),(np.concatenate(rows),np.concatenate(cols))),
                             shape=(n*len(r),n*len(r)))


def fit(r, lag, data, whitening, kernel, pairs=None, initial=None, return_state=False):
    # Each knot controls both adjacent intervals. Density varies on finer scales.
    grids = [np.r_[r[:65:2], r[69:-1:5], r[-1]], *[np.linspace(r[0], r[-1], 19)] * 3]
    bases = [np.stack([np.interp(r, grid, row) for row in np.eye(len(grid))], 1)
             for grid in grids]
    offsets = np.cumsum([0] + list(map(len, grids)))
    # Match the finite aperture and the number of pairs in each lag average.
    fine = np.arange(-40000, 40001, 250.)
    design = np.exp(2j*np.pi*fine[:,None]*lag*1e-6)*(250/200000)

    def mix(z):
        result = (kernel @ z.reshape(len(r)*len(lag),-1)).reshape(z.shape)
        return np.concatenate([result.real,result.imag],axis=1)

    def whiten(delta):
        return np.einsum('rij,rj->ri', whitening, delta)

    molecular = expit((190 - r[:, None]) / 15)

    def model(params):
        density, ti, ratio, velocity = params[:, :, None]
        shifted = fine - 2 * 430e6 * velocity / c.c
        # Evaluate the two ion susceptibilities together at each range.
        ions = [('O+', 16., 1 - molecular), ('NO+', 30., molecular)]
        total = spectrum(430e6, density * 1e11, ti, ti * ratio, ions, shifted)[2]
        return density * (300 / r[:, None])**2 * (total @ design) * 1e9

    def profiles(x):
        logn, ti, ratio, vi = [b @ v for b, v in zip(bases, np.split(x, offsets[1:-1]))]
        return np.array([np.exp(logn), 1000 * ti, ratio, 100 * vi])

    penalty = np.zeros((sum(len(g)-2 for g in grids), offsets[-1]))
    row = 0
    for i, scale in enumerate([.12, .2, .25, .8]):
        n = len(grids[i])
        penalty[row:row+n-2, offsets[i]:offsets[i+1]] = np.diff(np.eye(n), 2, axis=0) / scale
        row += n-2

    def constraints(x):
        if pairs is None:
            return np.empty(0)
        pr, pf = pairs
        n, ti, ratio, _ = profiles(x)
        plasma = np.interp(pr, r, n) * 1e11 * c.e**2 / (c.epsilon_0 * c.m_e)
        thermal = 3 * (4*np.pi*430e6/c.c)**2 * c.k * np.interp(pr, r, ti*ratio) / c.m_e
        return ((plasma + thermal) / (2*np.pi*pf)**2 - 1) / .03

    def residual(x):
        return np.r_[whiten(mix(model(profiles(x))) - data).ravel(), penalty @ x, constraints(x)]

    def jacobian(x):
        pred = model(profiles(x))
        blocks = []
        for i, basis in enumerate(bases):
            perturbed = x.copy()
            perturbed[offsets[i]:offsets[i+1]] += 1e-5
            grad = (model(profiles(perturbed)) - pred) / 1e-5
            blocks.append(grad[:, :, None] * basis[:, None, :])
        extra = []
        if pairs is not None:
            base = constraints(x)
            extra.append(np.stack([(constraints(x + dx) - base) / 1e-5
                                   for dx in np.eye(len(x)) * 1e-5], axis=1))
        derivatives = whitening @ mix(np.concatenate(blocks,axis=2))
        return np.vstack([derivatives.reshape(data.size,-1), penalty, *extra])

    def expand(values):
        return np.repeat(values, list(map(len, grids)))

    result = optimize.least_squares(residual, initial if initial is not None else expand([0., 1., 1.5, 0.]), jac=jacobian,
                                    bounds=(expand([-8., .15, .85, -5.]), expand([6., 4., 5., 5.])),
                                    max_nfev=70, ftol=1e-6)
    if not result.success:
        raise RuntimeError(result.message)
    params = profiles(result.x)
    if return_state:
        return params, mix(model(params)), result.x
    return params, mix(model(params))


def plasma_pairs(h):
    f = h['plasma_frequency_hz'][:]
    power = h['plasma_power'][1]
    excess = gaussian_filter1d(power / median_filter(power, (1, 151)) - 1, 2, axis=1)
    bins = np.flatnonzero((f > 2e6) & (f < 9e6))
    strength = np.minimum(excess[:, bins], excess[:, -bins])
    peaks = bins[strength.argmax(1)]
    return h['plasma_range_km'][:], f[peaks], strength.max(1), excess


def range_weights(r, previous=False):
    # Smooth each pulse before estimating uncertainty, preserving range covariance.
    sigma = np.interp(r, [150,180,300,400], [3.,10.,10.,15.])
    if not previous:
        transition = np.clip((r-245)/90,0,1)
        sigma = np.minimum(sigma,10.) + 20.*transition**2*(3-2*transition)
    u = (r[None,:]-r[:,None])/sigma[:,None]
    w = np.exp(-0.5*u**2)
    w[abs(u)>4] = 0
    # Local linear fit avoids endpoint flattening.
    linear = w * ((w*u**2).sum(1)[:,None] - u*(w*u).sum(1)[:,None])
    linear /= linear.sum(1)[:,None]
    bottom = r <= 150
    linear[bottom] = gaussian_filter1d(np.eye(len(r)), 1., axis=1)[bottom]
    return linear, sigma


def merge(out, samples, direct):
    """Direct overlapping coherent product, conditional on the long-ACF fit."""
    fit = out['fit']
    r = fit['range_km'][:]
    lag = fit['lag_us'][:]
    n = np.count_nonzero(lag <= 60)
    # Count ordered block pairs in 60 us sums separated by 10 us.
    # Fold conjugate pairs for real power and reject 0, 5 and 65 us.
    d = np.abs(np.subtract.outer(np.arange(12)+2, np.arange(12)))
    weights = np.bincount(d.ravel())[2:13].astype(float)
    np.testing.assert_array_equal(lag[:n], np.arange(10,61,5))
    weights /= weights.sum()
    previous = samples[:, :, :n].real @ weights
    measured = direct
    expected = fit['model_acf'][:, :n] @ weights
    # Local fixed-shape linearization at the fitted Debye length.
    response = expected / fit['ne_m3'][:]
    if np.any(response <= 0):
        raise ValueError("Nonpositive modeled power per electron")
    native = measured / response
    linear, sigma = range_weights(r)
    smooth = native @ linear.T
    group = out.create_group('merged')
    for key in ['range_km', 'ti_k', 'te_k', 'velocity_positive_frequency_m_s']:
        group[key] = fit[key]
    group['lag_us'] = lag[:n]
    group['weights'] = weights
    group['power'] = measured.mean(0)
    group['response_per_density'] = response
    group['ne_native_m3'] = native.mean(0)
    group['ne_m3'] = smooth.mean(0)
    group['range_sigma_km'] = sigma
    group['range_weights'] = linear
    group['previous_native_m3'] = previous.mean(0) / response
    group['previous_conditional_sem_m3'] = previous.std(0,ddof=1)/response/np.sqrt(len(previous))
    for name, values in [('native', native), ('smooth', smooth),
                         ('lag10', samples[:,:,0].real / (fit['model_acf'][:,0]/fit['ne_m3'][:]))]:
        group[name+'_conditional_sem_m3'] = values.std(0,ddof=1)/np.sqrt(len(values))


def combine(out, ranges, long):
    """Use only full symmetric topside windows. Keep individual products intact."""
    group = out.create_group('combined')
    merged = out['merged']
    r = merged['range_km'][:]
    # 41 native gates span +/-60 km. Center bins on the original range grid.
    x = ranges[20:-20]
    weights = np.exp(-0.5*((ranges[None,:]-x[:,None])/40)**2)
    weights[abs(ranges[None,:]-x[:,None]) > 60] = 0
    assert np.all((weights>0).sum(axis=1)==41)
    weights /= weights.sum(1)[:,None]
    proxy = long * ranges**2 * out['uncoded/scale'][()]
    lp = proxy @ weights.T
    np.testing.assert_allclose(x[:len(r)-20],r[20:])
    alpha = (1-np.cos(np.pi*np.clip((x-360)/60,0,1)))/2
    indices = np.minimum(np.arange(len(x))+20,len(r)-1)
    ne = (1-alpha)*merged['ne_m3'][:][indices]+alpha*lp.mean(0)
    sem = np.hypot((1-alpha)*merged['smooth_conditional_sem_m3'][:][indices],
                   alpha*lp.std(0,ddof=1)/np.sqrt(len(lp)))
    group['range_km'] = np.r_[r[:20],x]
    group['ne_m3'] = np.r_[merged['ne_m3'][:20],ne]
    group['conditional_sem_m3'] = np.r_[merged['smooth_conditional_sem_m3'][:20],sem]
    group['uncoded_weight'] = np.r_[np.zeros(20),alpha]
    group.attrs['topside_half_width_km'] = 60.
    group.attrs['topside_sigma_km'] = 40.
    group['uncoded_native_m3'] = proxy.mean(0)
    group['uncoded_native_range_km'] = ranges
    diff = proxy[:,(ranges>1260)&(ranges<1285)].mean(1)-proxy[:,(ranges>1210)&(ranges<1235)].mean(1)
    group['upper_contrast_per_pulse_m3'] = diff


def run(source, output, ambiguity="tables/examples/arecibo_ambiguity.h5"):
    with h5py.File(source) as h:
        ranges = h['range_km'][:]
        r = ranges[ranges < 666]
        lag = h["lag_us"][1:]  # Exclude anomalous adjacent-block correlation at 5 us.
        kernel = range_operator(ambiguity, r, lag)
        direct = h["direct_60us"][:].astype(float)
        samples = h["acf_per_pulse"][:, :, 1:]
        pairs = np.concatenate((samples.real, samples.imag), axis=2).astype(float)
        raw = pairs.mean(0)
        centered = (pairs - raw).transpose(1, 2, 0)
        cov = centered @ centered.transpose(0, 2, 1) / (len(pairs) * (len(pairs)-1))
        whitening = np.linalg.inv(np.linalg.cholesky(cov))
        counts = h['uncoded_coded_counts'][:]
        pr, pf, strength, excess = plasma_pairs(h)
        hybrid = h['hybrid_per_pulse'][:]
        long = h['lp_hybrid_per_pulse'][:]
    valid = (pr >= 170) & (pr < 310) & (strength > .05)
    if valid.sum() < 3:
        raise ValueError('Too few paired plasma lines for calibration')
    pr, pf = pr[valid], pf[valid]
    gain = 1.
    for iteration in range(5):
        (density, ti, ratio, velocity), model = fit(
            r, lag, raw / gain, whitening * gain, kernel)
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
    gain_only = ne.copy()
    initial_ratios = factors.copy()
    (density, ti, ratio, velocity), model = fit(
        r, lag, raw / gain, whitening * gain, kernel, (pr, pf))
    ne = density * 1e11
    te = ti * ratio
    omega2 = (2 * np.pi * pf)**2 - 3 * k**2 * c.k * np.interp(pr, r, te) / c.m_e
    anchors = c.epsilon_0 * c.m_e / c.e**2 * omega2
    factors = np.interp(pr, r, ne) / anchors
    print('plasma anchors', np.c_[pr, pf/1e6, anchors/1e11, factors])
    print('gain', gain, 'counts', counts)
    # Higher gates provide a buffer for the retrieved topside.
    keep = r < 480
    r, ne, te, ti, velocity, raw, model, cov, samples, direct, gain_only = (
        r[keep], ne[keep], te[keep], ti[keep], velocity[keep], raw[keep], model[keep],
        cov[keep], samples[:,keep], direct[:,keep], gain_only[keep])
    with h5py.File(output, 'x') as out:
        out.attrs['doi'] = '10.5281/zenodo.16780141'
        out.attrs["range"] = "Slant range in km from transmit delay"
        out.attrs["power"] = "Receiver counts squared, plasma axis 0 uncoded then coded"
        out.attrs["response"] = "Full range-lag kernel, +/-66 km. Legacy response_power is diagnostic only."
        out.attrs["velocity"] = "Positive at positive complex FFT offset, no pointing correction"
        out['uncoded_coded_counts'] = counts
        out['fit/range_km'] = r
        out['fit/ne_m3'] = ne
        out['fit/te_k'] = te
        out['fit/ti_k'] = ti
        out['fit/velocity_positive_frequency_m_s'] = velocity
        out["fit/lag_us"] = lag
        with h5py.File(source) as src:
            out["excluded/acf_5us"] = src["acf_per_pulse"][:, :len(r), 0].mean(0)
        out['fit/observed_acf'] = raw
        out['fit/model_acf'] = model * gain
        out['fit/covariance_mean'] = cov
        merge(out, samples, direct)
        out['fit'].attrs['columns'] = 'Real lags followed by imaginary lags, later sample times conjugate earlier'
        out["calibration/excess"] = excess[valid]
        out["calibration/range_km"] = pr
        out['calibration/frequency_hz'] = pf
        out['calibration/ne_m3'] = anchors
        out['calibration/fit_over_anchor'] = factors
        out['calibration/gain'] = gain
        out['calibration/gain_only_ne_m3'] = gain_only
        out['calibration/gain_only_ratios'] = initial_ratios
        out['calibration/fractional_weight_scale_f2'] = .03
        with h5py.File(source) as measurements:
            for key in ['plasma_range_km', 'plasma_frequency_hz', 'plasma_power',
                        'frequency_hz', 'ion_power', 'range_km', 'response_frequency_hz', 'response_power', 'coded_unix_s']:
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
        combine(out, ranges, long)


if __name__ == '__main__':
    run(*sys.argv[1:])
