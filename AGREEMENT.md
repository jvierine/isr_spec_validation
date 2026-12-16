# Agreement across implementations

## Coverage and measured agreement

The threshold is 10⁻⁶. Errors use `max(abs(A-B))/max(max(abs(A)),max(abs(B)))`, with fixed physical unit conversions and no fitted scaling. Kinetic is the plotting reference, not an assertion of ground truth. Results apply only to the cases and frequency samples evaluated.

![All implementation agreement and coverage](figures/octave_agreement.png)

[Vector agreement table](figures/octave_agreement.svg) · [Measured HDF5](tables/octave/)

**inscar version:** these tests use [commit 532412a](https://github.com/jvierine/inscar/commit/532412a280a7e3373595fbaff763bcf12471622e) from [PR #537](https://github.com/engeir/inscar/pull/537), with standard SI permittivity and Simpson integration at 128,001 samples per species. Grid resolution, time cutoff and the DC limit are checked separately. The [accuracy study](INSCAR_ACCURACY.md) retains the earlier upstream results for comparison.

## Pairwise agreement across all implementations

Every cell shows the worst sampled-spectrum difference and the number of cases shared by that pair. The metric uses the larger spectrum peak; there is no fitted scaling.

![Pairwise matrix for six unmagnetized ion-line cases](figures/pairwise_ionline.png)

[Vector ion-line matrix](figures/pairwise_ionline.svg)

![Pairwise matrix for all thirteen cases](figures/pairwise_all.png)

[Vector all-case matrix](figures/pairwise_all.svg) · [Machine-readable pairwise summary](tables/pairwise_summary.h5)

The thirteen-case matrix includes a 1° from perpendicular-to-B test and its unmagnetized control. Cells have different shared-case counts because implementations have different physical scope. EISCAT GUISDAP and the Virtanen R/C implementation share GUISDAP ancestry.
