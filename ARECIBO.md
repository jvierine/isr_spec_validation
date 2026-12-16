# Arecibo 430 MHz · 11 May 2016

[Raw voltages on Zenodo](https://doi.org/10.5281/zenodo.16780141) · [Electron density](tables/examples/arecibo_density.h5) · [Four-ion fit](tables/examples/arecibo_species.h5) · [Methods and reproduction](ARECIBO_METHODS.md)

The 26-second recording starts at 11:43:54 UTC. It contains 1,067 uncoded pulses followed by 1,533 coded pulses. Distances are slant ranges.

## Electron density

![Electron density and complex ion-line ACF at 240 km](figures/arecibo.png)

Electron density peaks at **4.17 × 10¹¹ m⁻³ near 233 km**. The profile uses the thermally corrected plasma frequency from 136 to 322 km and calibrated 60 µs hybrid power elsewhere. The right panels show the measured and fitted ion-line autocorrelation at 240 km.

[Enlarged F-region profile](figures/arecibo_density.png) · [Short-lag fit](figures/arecibo_short.png)

## Plasma lines

![Negative and positive plasma lines with five calibration pairs circled](figures/arecibo_plasma.png)

The density measurement uses 249 consecutive pairs of peaks. Circles mark the five pairs used to calibrate the ion-line fit. The display filter preserves narrow features on each sideband independently. Peak selection uses the [original spectra](tables/examples/arecibo_plasma.h5).

## Ion composition and temperature

![Hydrogen and helium ion fractions and electron and ion temperatures](figures/arecibo_species.png)

The joint inversion fits both pulse types. Bars show sampling errors from 12 block refits. Above about 850 km, the inferred composition and temperatures depend strongly on the assumed spectral background.
