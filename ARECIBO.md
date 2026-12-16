# Arecibo 430 MHz observation

[Download the processed example](tables/examples/arecibo.h5) · [Original voltage recording on Zenodo](https://doi.org/10.5281/zenodo.16780141)

On 11 May 2016 at 11:43:54 UTC, the Arecibo recording captured both coded and uncoded long pulses. The full archive contains 1,533 coded and 1,067 uncoded pulses over 26 seconds. All distances below are **slant ranges**.

## Selected plasma lines

![Measured negative and positive sidebands with selected peaks](figures/plasma_pairs.png)

Red pointers mark the paired frequency bins used for calibration. Each trace starts at its labeled range. A vertical displacement of one row corresponds to 25% excess above the running median. Both sides use the same scale. The figure zooms in on the selected frequencies.

For each coded spectrum we search 2–9 MHz for the strongest matched pair at opposite signed frequency offsets. We divide by a running median background, smooth over frequency and score each pair by its weaker side. Five pairs exceed 5% contrast in the selected 170–310 km interval.

| Range (km) | Offset magnitude (MHz) | Plasma-line density (10¹¹ m⁻³) | Ion fit relative to plasma line |
|---:|---:|---:|---:|
|180|4.248|2.17|+0.6%|
|210|5.359|3.48|−2.2%|
|240|5.834|4.13|−1.6%|
|270|5.298|3.38|+0.3%|
|300|4.648|2.57|+1.5%|

We use the Bohm–Gross approximation with the electron temperature from the ion fit and radar frequency $f_0$.

$$
N_e = \frac{\epsilon_0 m_e}{e^2}
\left[(2\pi f_{\rm line})^2 - \frac{3 k_B T_e}{m_e}
\left(\frac{4\pi f_0}{c}\right)^2\right].
$$

We adjust one power gain by the median ratio of fitted to plasma-line density and repeat the inversion until the median differs from unity by less than 0.5%. This gain alone leaves discrepancies from −10.6% to +6.4%. Keeping that gain fixed, we jointly fit the complex ion autocorrelation functions (ACFs) and the five measured squared line frequencies. Each fractional squared-frequency residual is divided by 0.03 before least squares. This 3% scale is an assumed weight. The table reports the resulting joint fit. These points participate in calibration and cannot independently validate the fit. The dispersion approximation omits magnetic corrections.

## Ion-line lag products and topside density

![Density profile and measured and modeled complex ACF at 240 km](figures/arecibo.png)

**Left.** The joint fit is blue and plasma-line densities are red. The green coded and orange uncoded curves show hybrid density proxies. The coded curve stops at 841 km because subsequent gates have poor sensitivity. The uncoded estimate reaches 1,291 km, where it is about 9.5 × 10⁹ m⁻³. The recording provides delay without a verified elevation angle.

**Right.** At 240 km both ACF components share the measured real 10 µs normalization. Bars show one pulse-based standard error with normalization held fixed. The fit uses unnormalized data. The imaginary component is noisy and provides limited evidence for drift.


The coded inversion fits 108–480 km jointly on a 3 km sampling grid. Log density has knots about 6 km apart below 300 km and 15 km apart above it. Ion temperature, electron-to-ion temperature ratio and Doppler velocity each use 13 knots. Second differences penalize roughness. Knot spacing describes the parameterization. Actual resolution also depends on the pulse response and regularization.

We multiply each coded echo by the conjugate transmit replica and sum in 5 µs blocks. For each pulse and range we form

$$
R_j = \frac{1}{88-j}\sum_{m=0}^{87-j} v_{m+j} v_m^*,\qquad j=2,4,\ldots,48.
$$

The inversion uses 24 complex lags from 10 to 240 µs, excluding zero lag. We whiten the stacked real and imaginary residuals with the 48 × 48 sample covariance of the mean at each range, assuming independent pulses. We neglect covariance across ranges. Positive velocity gives increasing phase with lag. We transform the theoretical spectrum to lag space and multiply by the measured transmit main-lobe ACF averaged over ±0.60 km, correcting for the number of contributing pairs. Distant range sidelobes are unmodeled. The assumed NO⁺ fraction falls from near unity to near zero around 190 km with a 15 km logistic scale. O⁺ supplies the balance. Temperatures and velocity are provisional, particularly at the low end of the profile.

For both pulse types we sum twelve consecutive 5 µs complex blocks, advancing by one block. We form the real lag product at 10 µs **after** coherent integration and subtract the ten shared blocks’ diagonal power contribution. We average ten adjacent gates, apply range squared and scale each result separately to the calibrated fit over 300–420 km. No deconvolution is applied.

At 841 km the coded and uncoded proxies are respectively **(2.00 ± 0.60)** and **(1.89 ± 0.03) × 10¹⁰ m⁻³**. Errors are pulse standard errors assuming independent pulses. They exclude calibration, correlations between pulses and uncertainty in the spectral shape. The uncoded 440 µs pulse spans about 66 km in range. Its smoother estimate averages a broader volume. Both proxies depend on the local spectrum and range ambiguity. The file retains signed estimates through 1,291 km, where the coded estimate becomes unreliable.

## Reproduce the example

Download `arecibo_snippet.tar.gz` from [Vierinen (2025), Zenodo](https://zenodo.org/records/16780141). The archive MD5 is `920637f0688a1e0b8f1d995cc6afc7c0`. Run from the repository root with fresh output paths.

```sh
conda run -n base python -m pip install digital_rf h5py numpy scipy
tar -xzf arecibo_snippet.tar.gz
conda run -n base python arecibo_example.py arecibo_snippet measurements.h5
conda run -n base python arecibo_profile.py measurements.h5 profile.h5
conda run -n base python verify_arecibo.py profile.h5
```

The included HDF5 file contains the signed frequency axes, both plasma spectra, measured response, calibration points, fitted profiles, measured ion spectra, observed and modeled complex lag products, covariance matrices and hybrid estimates. The first plasma power index selects uncoded (0) or coded (1). To check the distributed file and render the figure with the repository plotting dependencies, run

```sh
conda run -n base python verify_arecibo.py
cargo run --release --locked --manifest-path plots/Cargo.toml --bin arecibo
```
