# Spectrum calculation benchmarks

## Standard F-region O⁺ spectrum speed

All twelve implementations were timed on avaruus for the same 440.2 MHz, 801-frequency F-region case. Each call used one pinned logical CPU, with startup, compilation and HDF5 I/O excluded. Rust uses 31 batches of 100 calls with alternating original/optimized Rust order and thread CPU measurements. The R/C result uses seven 100-call batches; the other results use seven warmed calls. Each output was checked against its saved comparison spectrum. Different numerical algorithms and refinement settings affect these times, so speed alone does not measure accuracy.

![Standard F-region spectrum speed for all twelve implementations](figures/f_region_speed.png)

[Vector speed table](figures/f_region_speed.svg) · [Times and provenance in HDF5](tables/speed_standard_f_region.h5) · [Reproduce the benchmark](NEW_CODES.md#standard-f-region-speed-benchmark)

The optimized Vierinen Rust kernel is the fastest in this measured table. The mixed f32 arithmetic trial was slower on this O⁺ case and exceeded the 10⁻⁶ tolerance on the plasma-line case, so the selected implementation uses f64. The paired Rust timings and precision-trial arrays are retained in [HDF5](tables/rust/).

## Timing across cases

The thirteen-case timing table covers Analytic, Kinetic, Martinez and Sandbem. Those results are medians of seven warmed calls on one pinned avaruus logical CPU; startup and HDF5 I/O are excluded.

![Single-thread execution time by case](figures/octave_timing.png)

[Vector timing table](figures/octave_timing.svg)
