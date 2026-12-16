# Arecibo 430 MHz observation

[Download the processed example](tables/examples/arecibo.h5) · [Original voltage recording on Zenodo](https://doi.org/10.5281/zenodo.16780141)

On 11 May 2016 at 11:43:54 UTC, the Arecibo recording captured both coded and uncoded long pulses. The full archive contains 1,533 coded and 1,067 uncoded pulses over 26 seconds. All distances below are **slant ranges**.

![Plasma-line densities, joint ion fit and two hybrid estimates, with measured and fitted ion spectra at 240 km](figures/arecibo.png)

**Left.** Red marks give plasma-line densities. Blue shows the joint ion-line fit. Green and orange show the coded and uncoded hybrid density proxies above 300 km. **Right.** The measured and fitted ion lines at 240 km share the same normalization by the fitted peak. The fit underestimates the depth of the central minimum.

## Plasma-line calibration

For each coded spectrum we search 2–9 MHz for the strongest matched pair at opposite signed frequency offsets. We divide by a running median background, smooth over frequency and score each pair by its weaker side. Five pairs exceed 5% contrast in the selected 170–310 km interval.

| Range (km) | Offset magnitude (MHz) | Plasma-line density (10¹¹ m⁻³) | Ion fit relative to plasma line |
|---:|---:|---:|---:|
|180|4.248|2.17|−1.4%|
|210|5.359|3.48|−7.9%|
|240|5.834|4.13|−0.03%|
|270|5.298|3.38|+10.9%|
|300|4.648|2.57|+12.9%|

We use the Bohm–Gross approximation with the electron temperature from the ion fit and radar frequency $f_0$.

$$
N_e = \frac{\epsilon_0 m_e}{e^2}
\left[(2\pi f_{\rm line})^2 - \frac{3 k_B T_e}{m_e}
\left(\frac{4\pi f_0}{c}\right)^2\right].
$$

We adjust one power gain by the median ratio of fitted to plasma-line density and repeat the inversion until the median differs from unity by less than 0.5%. Individual discrepancies remain visible. These points participate in calibration and cannot independently validate the fit. The dispersion approximation omits magnetic corrections.

## Range resolution and topside sensitivity

The coded inversion fits 108–480 km jointly on a 3 km sampling grid. Log density has knots about 6 km apart below 300 km and 15 km apart above it. Ion temperature, electron-to-ion temperature ratio and Doppler velocity each use 13 knots. Second differences penalize roughness. Knot spacing describes the parameterization. Actual resolution also depends on the pulse response and regularization.

We multiply the voltage by the conjugate transmit replica, integrate in 5 µs blocks and Fourier transform the 440 µs aperture. Positive velocity shifts power toward positive FFT frequencies. The fit subtracts the mean power at absolute offsets of 18–34 kHz and uses offsets below 14 kHz. The model averages the measured main-lobe power response over ±0.60 km and convolves it with the calculated spectrum. It approximates distant range sidelobes by the background and ignores covariance between spectral bins. The assumed NO⁺ fraction falls from near unity to near zero around 190 km with a 15 km logistic scale. O⁺ supplies the balance. Temperatures and velocity are provisional, particularly at the low end of the profile.

For both pulse types we sum twelve consecutive 5 µs complex blocks, advancing by one block. We form the real lag product at 10 µs **after** coherent integration and subtract the ten shared blocks’ diagonal power contribution. We average ten adjacent gates, apply range squared and scale each result separately to the calibrated fit over 300–420 km. No deconvolution is applied.

At 841 km the coded and uncoded proxies are respectively **(2.21 ± 0.66)** and **(2.09 ± 0.04) × 10¹⁰ m⁻³**. Errors are pulse standard errors assuming independent pulses. They exclude calibration, correlations between pulses and uncertainty in the spectral shape. The uncoded 440 µs pulse spans about 66 km in range. Its smoother estimate averages a broader volume. Both proxies depend on the local spectrum and range ambiguity. The file retains signed estimates beyond the displayed 900 km limit, where the coded estimate becomes unreliable.

## Reproduce the example

Download `arecibo_snippet.tar.gz` from [Vierinen (2025), Zenodo](https://zenodo.org/records/16780141). The archive MD5 is `920637f0688a1e0b8f1d995cc6afc7c0`. Run from the repository root with fresh output paths.

```sh
conda run -n base python -m pip install digital_rf h5py numpy scipy
tar -xzf arecibo_snippet.tar.gz
conda run -n base python arecibo_example.py arecibo_snippet measurements.h5
conda run -n base python arecibo_profile.py measurements.h5 profile.h5
conda run -n base python verify_arecibo.py profile.h5
```

The included HDF5 file contains the signed frequency axes, both plasma spectra, measured response, calibration points, fitted profiles, observed and modeled ion spectra and hybrid estimates. The first plasma power index selects uncoded (0) or coded (1). To check the distributed file and render the figure with the repository plotting dependencies, run

```sh
conda run -n base python verify_arecibo.py
cargo run --release --locked --manifest-path plots/Cargo.toml --bin arecibo
```
