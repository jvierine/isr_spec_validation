# ISR spectrum validation

Compare open-source incoherent scatter radar (ISR) spectrum calculators against shared test cases and reference spectra in HDF5.

[Measured Arecibo example](ARECIBO.md) · Plasma-line calibration, full-profile ion-line inversion and hybrid topside density.

[![Twelve-code comparison of the F-region spectrum at 440.2 MHz, with residuals](figures/f_region_440.2MHz.png)](figures/f_region_440.2MHz.svg)

**F-region comparison at 440.2 MHz.** O⁺ plasma with ne = 10¹¹ m⁻³, Te = 2000 K and Ti = 1000 K, without magnetic field, collisions or drift. The upper panel overlays all twelve evaluated implementations. The lower panel shows their absolute differences from Kinetic, divided by its peak. Nearly coincident spectra are distinguished by the residuals. [Case details](COMPARISON_RESULTS.md#f-region-4402-mhz).

The comparisons cover twelve implementations across ion-line, magnetic, collisional, and plasma-line cases.

[Six ion-line tests and plots](COMPARISON_RESULTS.md) · [Five magnetic, collision and plasma-line tests and plots](EXTENDED_RESULTS.md)

## Test your own code

Start with the F-region case shown above. You only need Python 3, NumPy and h5py to compare results. The reference data are included.

**1. Download the repository and install the two comparison dependencies** in your usual Python environment:

```sh
git clone https://github.com/jvierine/isr_spec_validation.git
cd isr_spec_validation
python -m pip install numpy h5py
```

**2. Open [check_my_spectrum.py](check_my_spectrum.py) and replace the `raise NotImplementedError(...)` line in `my_spectrum()` with a call to your calculator.** Use these inputs:

- Radar: 440.2 MHz, monostatic backscatter
- Electron density: 10¹¹ m⁻³
- Temperatures: Te = 2000 K and Ti = 1000 K
- Ions: 100% O⁺, mass = 16 atomic mass units
- Distribution: isotropic Maxwellian
- Magnetic field, collision rates and drifts: all zero

The helper supplies 801 frequencies from −100,000 to +100,000 Hz. Return the total spectrum (ion + electron terms) on that exact grid, **per electron per Hz**. Divide density-scaled output by ne. Multiply a PSD per radian/s by 2π to convert it to per Hz. Do not normalize the peak or area.

**3. Run the comparison:**

```sh
python check_my_spectrum.py
```

It prints **PASS** or **FAIL** and the maximum difference divided by the larger spectrum peak. The tolerance is 10⁻⁶. A pass applies to this case and frequency grid.

Using R, MATLAB, Julia or another language? Run your calculator there and replace the same function with code that reads your output spectrum from HDF5. The helper includes an example. The supplied grid is `frequency_hz` in [the reference file](tables/expanded/f_region_440.2MHz.h5). For more cases, see the [ion-line](COMPARISON_RESULTS.md) and [extended](EXTENDED_RESULTS.md) parameters and data.

## Mixed-ion examples at 440.2 MHz

Both cases use stationary Maxwellian species with zero magnetic field and zero collision rates. Each figure shows the spectrum and its residuals relative to Kinetic. The HDF5 files include the full frequency grid.

### Topside mixture with 50% H⁺ and 50% O⁺

Electron density is 5 × 10¹⁰ m⁻³, with Tₑ = 3000 K and Tᵢ = 1500 K. [Case details and HDF5](COMPARISON_RESULTS.md#topside-4402-mhz)

[![Topside H⁺ and O⁺ mixture spectrum and residuals](figures/topside_440.2MHz.png)](figures/topside_440.2MHz.svg)

### 50% O⁺ with 25% O₂⁺ and 25% NO⁺

The molecular half is split equally between O₂⁺ and NO⁺. Electron density is 10¹¹ m⁻³, with Tₑ = Tᵢ = 500 K. The plot compares the Analytic and Kinetic calculators. [Reference spectra (HDF5)](tables/examples/oxygen_molecular_mix_440.2MHz.h5)

[![Atomic and molecular ion mixture spectrum and residuals](figures/oxygen_molecular_mix_440.2MHz.png)](figures/oxygen_molecular_mix_440.2MHz.svg)

## Results and methods

[Agreement and pairwise matrices](AGREEMENT.md) · [Performance benchmarks](BENCHMARKS.md)

[Reference spectra (HDF5)](tables/expanded/) · [Reproduce the comparisons and benchmarks](NEW_CODES.md) · [Methods](METHODS.md)
