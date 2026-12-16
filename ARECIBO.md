# Arecibo 430 MHz · 11 May 2016

[Raw voltages on Zenodo](https://doi.org/10.5281/zenodo.16780141) · [Electron density](tables/examples/arecibo_density.h5) · [Four-ion fit](tables/examples/arecibo_species.h5) · [Methods and reproduction](ARECIBO_METHODS.md)

The 26-second recording starts at 11:43:54 UTC. It contains 1,067 uncoded pulses followed by 1,533 coded pulses. Distances are slant ranges.

## Full plasma profile

![Density, temperatures, velocity and light ion fractions](figures/arecibo_full.png)

The density profile spans 108–1,259 km. The final estimate uses a symmetric 60 km half-window extending to 1,319 km. The remaining panels show the joint coded and uncoded ion-line ACF fit. Density bars show conditional sampling uncertainty with temperature and calibration fixed. The remaining bars show one sampling standard error from 12 block refits. Light-ion fractions are shown from 300 km. Above about 850 km, composition and temperatures depend strongly on the assumed spectral background.

[Topside temperature sensitivity](ARECIBO_METHODS.md#topside-temperature-sensitivity) · [Compare profiles](figures/arecibo_priors.png)

## Electron density and ACF fit

![E- and F-region electron density on the original range grid](figures/arecibo_ef.png)

The density measurement retains 288 samples below 410 km. Sample spacing is about 0.75 km in the paired plasma-line interval and 3 km elsewhere. The effective resolution also depends on the pulse response and averaging.

![Electron density and complex ion-line ACF at 240 km](figures/arecibo.png)

Electron density peaks at **4.17 × 10¹¹ m⁻³ near 233 km**. The profile uses the thermally corrected plasma frequency from 136 to 322 km and calibrated 60 µs hybrid power elsewhere. The right panels show the measured and fitted ion-line autocorrelation at 240 km.

[F-region detail, 110–410 km](figures/arecibo_density.png) · [Short-lag fit](figures/arecibo_short.png)

## Plasma lines

![Negative and positive plasma lines with five calibration pairs circled](figures/arecibo_plasma.png)

The density measurement uses 249 consecutive pairs of peaks. Circles mark the five pairs used to calibrate the ion-line fit. The display filter suppresses broad backgrounds and can attenuate weak features. Peak selection uses the [original spectra](tables/examples/arecibo_plasma.h5).
