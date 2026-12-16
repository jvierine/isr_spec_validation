# Arecibo processing details

[Download the processed example](tables/examples/arecibo.h5) · [Original voltage recording on Zenodo](https://doi.org/10.5281/zenodo.16780141)

On 11 May 2016 at 11:43:54 UTC, the Arecibo recording captured both coded and uncoded long pulses. The full archive contains 1,533 coded and 1,067 uncoded pulses over 26 seconds. The first 10.67 seconds are uncoded and the remaining 15.33 seconds are coded. All distances below are **slant ranges**.

## Joint full-profile inversion with H⁺ and He⁺

![Light-ion fractions and electron and ion temperatures with block sampling errors](figures/arecibo_species.png)

[Download the four-ion solution and measured and fitted ACFs](tables/examples/arecibo_species.h5)

This separate inversion fits electron density, a common ion temperature and velocity, the electron-to-ion temperature ratio and two light-ion fractions. The fractions are number densities divided by electron density. The remaining ions are O⁺ and NO⁺ in the same prescribed heavy-ion ratio as below. Light-ion abundances taper to zero below 300 km and are only shown from 300 km. Composition knots are spaced about 95 km apart. Adjacent plotted points are correlated.

Both pulse types contribute 40 complex lags at 10–400 µs. The coded response uses the measured ambiguity function on a 6 km grid through 666 km. The uncoded response uses the triangular overlap of a 440 µs rectangular pulse at each lag. Uncoded gates are spaced 36 km apart and weighted by 36/66 in the objective to approximate their overlap. We retain the coded plasma-line gain, constrain the five frequencies and fit a relative gain for the long pulse. Both observations share one profile despite their different acquisition times.

**Sensitivity to the background.** A real constant across lags is fitted separately at each long-pulse range to absorb persistent zero-frequency power. Above roughly 850 km, omitting it changes temperatures and composition substantially. At 971 km the H⁺ estimate changes from 26% to 36% and the electron temperature from 3066 K to 1263 K. Both solutions are saved. The upper profiles are provisional. Adding He⁺ reduces the penalized least-squares cost from 4762 to 4713. This is not a detection significance.

Horizontal bars are one block jackknife standard error. Each of 12 refits omits one contiguous twelfth of each pulse sequence, retaining calibration, measured covariance weights and regularization. Errors exclude systematic uncertainty in the background, ion mixture, pulse shape and unmagnetized spectral model.

## High-resolution plasma-line profile

![Coded plasma lines with calibration pairs circled](figures/arecibo_plasma.png)

Cyan circles mark the five pairs used for the ACF inversion. For the density profile, we use the strongest peak in each sideband before directional filtering. Both peaks must exceed 4% above the local baseline, and their offset magnitudes must agree within three bins. We retain the longest continuous track with frequency steps below 60 kHz. The mean absolute offset and coded ion-line electron temperature give the thermally corrected plasma frequency using the dispersion relation below.

Density bars show ±1 conditional sampling error. For hybrid power we scale the pulse-derived standard error by the same fixed factor as the density. For paired peaks we estimate the standard deviation of the mean frequency as half the sample standard deviation of the difference in offset magnitudes across the track, assuming independent sideband errors and constant scatter. We propagate it through the squared frequency at fixed electron temperature. This estimates differential scatter only. Shared frequency errors, peak selection bias, calibration, endpoint normalization and temperature uncertainty are excluded. The plasma-line bars are often narrower than the curve.

The density follows all 249 accepted pairs directly. Outside their 136–322 km interval we multiply the hybrid profile by the density ratio at the nearest endpoint, relaxing that factor to unity with a cosine over 25 km below and 75 km above. These are chosen transition widths. The [density product](tables/examples/arecibo_density.h5) includes both signed offsets, corrected plasma frequencies, the profile and the taper weights.

For display only, each sideband uses a 25-bin running median to estimate the local baseline. A five-gate test checks the central residual against the middle two of four neighboring residuals along slopes of −24 to 24 bins per gate. Strong features retain their original power. Weak residuals are Gaussian averaged (σ of five gates and 16 bins). Broad features can be suppressed. Off-line standard deviations are 13% and 26% of the original values at 2–2.6 and 6.1–6.5 MHz respectively. Use the original spectra for quantitative work.

 Both sidebands use the same excess power scale, saturated above 10% for display. The [dense HDF5 profile](tables/examples/arecibo_plasma.h5) retains unclipped spectra at 301 delays from 135 to 360 km, sampled every 0.75 km with 2.27 kHz frequency bins. Sampling is finer than the independent range resolution. The two panels exclude offsets below 2 MHz in magnitude.

## Selected plasma lines

![Measured negative and positive sidebands with selected peaks](figures/plasma_pairs.png)

Red pointers mark the paired frequency bins used for calibration. Each trace starts at its labeled range. A vertical displacement of one row corresponds to 25% excess above the running median. Both sides use the same scale. The figure zooms in on the selected frequencies.

For each coded spectrum we search 2–9 MHz for the strongest matched pair at opposite signed frequency offsets. We divide by a running median background, smooth over frequency and score each pair by its weaker side. Five pairs exceed 5% contrast in the selected 170–310 km interval.

| Range (km) | Offset magnitude (MHz) | Plasma-line density (10¹¹ m⁻³) | Ion fit relative to plasma line |
|---:|---:|---:|---:|
|180|4.248|2.17|−0.2%|
|210|5.359|3.48|−2.8%|
|240|5.834|4.13|+0.2%|
|270|5.298|3.38|+0.8%|
|300|4.648|2.57|+2.2%|

We use the Bohm–Gross approximation with the electron temperature from the ion fit and radar frequency $f_0$.

$$
N_e = \frac{\epsilon_0 m_e}{e^2}
\left[(2\pi f_{\rm line})^2 - \frac{3 k_B T_e}{m_e}
\left(\frac{4\pi f_0}{c}\right)^2\right].
$$

We adjust one power gain by the median ratio of fitted to plasma-line density and repeat the inversion until the median differs from unity by less than 0.5%. This gain alone leaves discrepancies from −9.6% to +7.9%. Keeping that gain fixed, we jointly fit the complex ion autocorrelation functions (ACFs) and the five measured squared line frequencies. Each fractional squared-frequency residual is divided by 0.03 before least squares. This 3% scale is an assumed weight. The table reports the resulting joint fit. These points participate in calibration and cannot independently validate the fit. The dispersion approximation omits magnetic corrections.

## Hybrid density with conventional ion-line temperatures and velocity

![Short-lag density, ion and electron temperatures and line-of-sight velocity](figures/arecibo_merged.png)

The merged product uses the same 1,533 coded pulses throughout. The conventional complex ACF fit supplies $T_i$, $T_e$ and $v_i$ unchanged. Their accuracy still depends on the assumed ion composition, regularization and pulse model. We only report these parameters within the fitted interval.

For density we coherently sum 12 matched complex voltage blocks (60 µs), advancing by 5 µs. For each pulse we average 75 real products of sums separated by 10 µs. From each product we subtract shared self-products and the 5 and 65 µs terms. The remaining 113 ordered pairs have absolute lags of 10–60 µs. We apply the corresponding pair weights to the modeled ACF to obtain the expected power. At each range we multiply the fitted density by the ratio of measured to expected power, holding spectral shape fixed.

The blue profile uses a local linear regression on each pulse’s density with Gaussian range weights. Below 150 km we retain the original 3 km Gaussian smoothing. The Gaussian standard deviation increases to 10 km at 180 km, stays there through 245 km and increases smoothly to 30 km by 335 km. This trades fine structure for precision. The merged HDF5 group includes native and smoothed estimates and the range weights. The smoothed estimate differs from the five plasma-line densities by −4.8% to +7.8%.

Between 180 and 420 km, the median ratio of pulse standard errors relative to the 10 µs lag alone is 0.51 before smoothing and 0.11 afterwards. At native spacing, the direct estimator has 3.7% larger median relative sampling error than the previous lag weighting. These comparisons hold the fit and gain fixed. They do not establish improved accuracy over the regularized full ACF fit.

A separate [16-block sampling test](tables/examples/arecibo_sampling.h5) refits the coded ACF after leaving out each successive block of about 0.96 s. At 333 km the original density was 9.9 ± 3.0% below the geometric mean of the gates 30 km either side. The wider smoothing reduces this dip to 1.0 ± 0.6%. The contrast was selected after inspection. Smoothing suppresses structure of this width regardless of its origin.

For display in both figures, the conventional fit uses local linear smoothing of log density with Gaussian width increasing from zero at 150 km to 10 km at 180 km. The coarse coded and uncoded topside curves in the next figure use 40 km width. The original fit and coarse proxies remain in the data file.

## Ion-line lag products and topside density

![Density profile and measured and modeled complex ACF at 240 km](figures/arecibo.png)

**Left.** The density uses the paired frequencies described above. The underlying hybrid profile transitions from coded to uncoded estimates with a raised cosine between 360 and 420 km. The two pulse sets are sequential. The [separate estimates](figures/arecibo_components.png) show their disagreement. The uncoded estimate uses Gaussian weights with 40 km standard deviation truncated at ±60 km and stops at the last complete window, 1,259 km.

**Right.** At 240 km both ACF components share the measured real 10 µs normalization. Bars show one pulse-based standard error with normalization held fixed. The fit uses unnormalized data. The imaginary component is noisy and provides limited evidence for drift.


The coded inversion fits 108–666 km jointly on a 3 km sampling grid. Log density has knots about 6 km apart below 300 km and 15 km apart above it. Ion temperature, electron-to-ion temperature ratio and Doppler velocity each use 19 knots. Second differences penalize roughness. Knot spacing describes the parameterization. Actual resolution also depends on the pulse response and regularization.

We multiply each coded echo by the conjugate transmit replica and sum in 5 µs blocks. For each pulse and range we form

$$
R_j = \frac{1}{88-j}\sum_{m=0}^{87-j} v_{m+j} v_m^*,\qquad j=2,3,\ldots,87.
$$

The inversion uses 86 complex lags from 10 to 435 µs in 5 µs steps. Zero lag contains receiver power. The anomalously strong 5 µs correlation is retained separately and excluded from the fit. The last lag has only one pair per pulse. We whiten the stacked real and imaginary residuals with the 172 × 172 sample covariance of the mean at each range, assuming independent pulses. We neglect covariance across ranges. Positive velocity gives increasing phase with lag. The model includes the measured range sidelobes as described below. The assumed NO⁺ fraction falls from near unity to near zero around 190 km with a 15 km logistic scale. O⁺ supplies the balance. Temperatures and velocity are provisional, particularly at the low end of the profile.

### Range–lag response

![Measured short lags with the range-coupled fit](figures/arecibo_short.png)

For each of 1,533 coded pulses, we correlate each 5 µs replica block with the transmitted waveform at delays spaced by 0.2 µs (30 m in range). Let $a_{p,m}(d)$ be this complex response for pulse $p$, block $m$ and range offset $d$. The [complex ambiguity weights](tables/examples/arecibo_ambiguity.h5) are

$$
W_j(d)=\frac{1}{1533(88-j)}\sum_p\sum_{m=0}^{87-j}a_{p,m+j}(d)a_{p,m}^*(d).
$$

For each lag we sum the modeled plasma ACF at $r+d$ times $W_j(d)$ over ±66 km, interpolating between range nodes. A single normalization uses the central ±0.6 km at lag zero. This preserves alternating contributions from the code. The calculation assumes negligible Doppler evolution within each 5 µs block and zero contribution outside the fitted domain. We report through 480 km to reduce endpoint effects. Extending the original fit with gain fixed increased the 480 km estimate from 4.68 to 6.01 × 10¹⁰ m⁻³.

At 240 km the observed short-lag oscillation remains stronger than predicted. For lags 15–75 µs, subtract the average of both neighbors, reverse the sign on even multiples of 5 µs and average. In units of the observed real 10 µs ACF the measured contrast is +0.221 and the modeled contrast is −0.020. The conditional standard error is 0.098 using the measured lag covariance with normalization held fixed. This diagnostic was selected after inspecting the data.

The [residual check](tables/examples/arecibo_residuals.h5) repeats the measurement on 21 delays around 240 km. Moving 150 m either way changes the standardized residual from +2.45 to +0.92 or −0.09. In 4,000 trials with random signs applied to centered pulse residuals across all gates together, 55% had a maximum absolute contrast in 180–350 km at least as large as observed. This diagnostic assumes independent pulses and a fixed model. The data do not establish a repeatable correction for alternating lags.

For both pulse types we sum twelve consecutive 5 µs complex blocks, advancing by one block. We form the real lag product at 10 µs **after** coherent integration and subtract the ten shared blocks’ diagonal power contribution. We average ten adjacent gates, apply range squared and scale each result separately to the calibrated fit over 300–420 km. No deconvolution is applied.

At 841 km the coded and uncoded proxies are respectively **(2.06 ± 0.61)** and **(1.94 ± 0.03) × 10¹⁰ m⁻³**. Errors are pulse standard errors assuming independent pulses. They exclude calibration, correlations between pulses and uncertainty in the spectral shape. The uncoded 440 µs pulse spans about 66 km in range. Its smoother estimate averages a broader volume. Both proxies depend on the local spectrum and range ambiguity. The file retains signed estimates through 1,291 km, where the coded estimate becomes unreliable.

## Reproduce the example

Download `arecibo_snippet.tar.gz` from [Vierinen (2025), Zenodo](https://zenodo.org/records/16780141). The archive MD5 is `920637f0688a1e0b8f1d995cc6afc7c0`. Run from the repository root with fresh output paths.

```sh
conda run -n base python -m pip install digital_rf h5py numpy scipy
tar -xzf arecibo_snippet.tar.gz
conda run -n base python arecibo_example.py arecibo_snippet measurements.h5
conda run -n base python arecibo_ambiguity.py arecibo_snippet ambiguity.h5
conda run -n base python arecibo_profile.py measurements.h5 profile.h5 ambiguity.h5
cargo run --release --locked --manifest-path plots/Cargo.toml --bin arecibo_decode -- arecibo_snippet plasma.h5
cargo run --release --locked --manifest-path plots/Cargo.toml --bin arecibo_density -- profile.h5 plasma.h5 density.h5
conda run -n base python arecibo_residuals.py arecibo_snippet measurements.h5 profile.h5 residuals.h5
conda run -n base python arecibo_long.py arecibo_snippet long.h5
conda run -n base python arecibo_species.py measurements.h5 long.h5 profile.h5 ambiguity.h5 species.h5
conda run -n base python arecibo_sampling.py measurements.h5 profile.h5 ambiguity.h5 sampling.h5
conda run -n base python verify_species.py species.h5
conda run -n base python verify_arecibo.py profile.h5 plasma.h5 ambiguity.h5 density.h5
```

The included HDF5 file contains the signed frequency axes, both plasma spectra, measured response, calibration points, fitted profiles, measured ion spectra, observed and modeled complex lag products, covariance matrices and hybrid estimates. The first plasma power index selects uncoded (0) or coded (1). To check the distributed file and render the figure with the repository plotting dependencies, run

```sh
conda run -n base python verify_arecibo.py
conda run -n base python verify_species.py
cargo run --release --locked --manifest-path plots/Cargo.toml --bin arecibo
cargo run --release --locked --manifest-path plots/Cargo.toml --bin arecibo_species
```

## Topside temperature sensitivity

![Comparison of the original fit and the weak temperature prior](figures/arecibo_priors.png)

We refit both pulse types using their saved mean lag products and covariances. At temperature knots above 800 km slant range, the weak prior penalizes negative slopes in either temperature with a scale of 2 K/km and ratios below unity with a scale of 0.10 in Te/Ti. Each penalty is half the squared violation in units of its scale. The stronger test halves both scales. These are sensitivity tests. Neither constraint is a physical requirement.

Above 800 km the long-pulse RMS residual after covariance whitening changes from 1.138 to 1.140. At 1,091 km the weak prior changes H⁺ from 29.2% to 29.0% and He⁺ from 7.5% to 4.8%. The temperature downturn is poorly constrained. Profiles span 108–1,259 km slant range. The density axis is logarithmic. Light-ion fractions are shown above 300 km. Horizontal bars alternate between profiles and show ±1 approximate sampling standard error. We propagate the measured lag covariances through the linearized penalized fit with the same effective long-pulse weighting. Calibration, prior settings and active parameter bounds are held fixed. The symmetric errors can extend below zero for weakly resolved He⁺. The first panel shows measured density on its original grid. Its bars use the conditional estimates described above. The other panels show the two ACF inversions. The separate full-range figure retains its block jackknife errors.

[Three solutions](tables/examples/arecibo_priors.h5) share the original gate order (coded then long pulse) and lag columns (real then imaginary). The modeled long-pulse values include the fitted real background.

```sh
conda run -n base python arecibo_species.py tables/examples/arecibo_species.h5 --stats tables/examples/arecibo.h5 tables/examples/arecibo_ambiguity.h5 priors.h5
```
