// Spectral filtering is confined to the image. Density uses unfiltered paired maxima.
use anyhow::{Result, ensure};
use hdf5::File;
use rayon::prelude::*;

fn median(mut v: Vec<f64>) -> f64 {
    let n = v.len();
    *v.select_nth_unstable_by(n / 2, f64::total_cmp).1
}
fn blur(a: &[f64], cols: usize, step: usize, sigma: isize) -> Vec<f64> {
    let len = if step == 1 { cols } else { a.len() / cols };
    let weights: Vec<_> = (-4 * sigma..=4 * sigma)
        .map(|j| (j, (-0.5 * (j as f64 / sigma as f64).powi(2)).exp()))
        .collect();
    (0..a.len())
        .into_par_iter()
        .map(|i| {
            let x = (i / step) % len;
            let mut v = 0.;
            let mut sum = 0.;
            for &(j, w) in &weights {
                let k = x as isize + j;
                if (0..len as isize).contains(&k) {
                    v += w * a[(i as isize + j * step as isize) as usize];
                    sum += w;
                }
            }
            v / sum
        })
        .collect()
}
fn filter(a: &[f64], cols: usize) -> Vec<f64> {
    let rows = a.len() / cols;
    // Remove the local spectral pedestal for narrow-line display only.
    let residual: Vec<_> = (0..a.len())
        .into_par_iter()
        .map(|i| {
            let start = i / cols * cols;
            a[i] - median(a[start.max(i.saturating_sub(12))..(start + cols).min(i + 13)].to_vec())
        })
        .collect();
    let original = a;
    let a = residual.as_slice();
    let mut z = vec![];
    for row in a.chunks_exact(cols) {
        let m = median(row.to_vec());
        let sigma = median(row.iter().map(|v| (v - m).abs()).collect()) / 0.67448975;
        z.extend(row.iter().map(|v| v / sigma));
    }
    // Compare local five-gate slopes without coupling opposite sidebands.
    let keep: Vec<_> = (0..a.len())
        .into_par_iter()
        .map(|i| {
            // Require support at the central bin. A bright crossing must not
            // promote unrelated noise along every candidate slope.
            let center = z[i].abs();
            let mut score = center;
            let r = i / cols;
            let f = i % cols;
            if center > 1.5 && r >= 2 && r + 2 < rows && f >= 48 && f + 48 < cols {
                for j in cols - 24..=cols + 24 {
                    let mut neighbors = [z[i - 2 * j], z[i - j], z[i + j], z[i + 2 * j]];
                    neighbors.sort_unstable_by(f64::total_cmp);
                    let support = (neighbors[1] + neighbors[2]) * 0.5 * z[i].signum();
                    score = score.max(center + support.min(center).max(0.));
                }
            }
            let u = ((score - 4.) / 2.).clamp(0., 1.);
            u * u * (3. - 2. * u)
        })
        .collect();
    let smooth = |v: &[f64]| blur(&blur(v, cols, cols, 5), cols, 1, 16);
    let mask: Vec<_> = keep.iter().map(|v| 1. - v).collect();
    let background = smooth(&a.iter().zip(&mask).map(|(x, w)| x * w).collect::<Vec<_>>());
    let den = smooth(&mask);
    (0..a.len())
        .map(|i| keep[i] * original[i] + mask[i] * background[i] / den[i].max(1e-12))
        .collect()
}
fn interp(x: &[f64], y: &[f64], t: f64) -> f64 {
    let i = x.partition_point(|&v| v < t);
    if i == 0 {
        return y[0];
    }
    if i == x.len() {
        return y[i - 1];
    }
    y[i - 1] + (y[i] - y[i - 1]) * (t - x[i - 1]) / (x[i] - x[i - 1])
}
fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().collect();
    ensure!(
        args.len() == 4,
        "arecibo_density <profile.h5> <plasma.h5> <density.h5>"
    );
    let p = File::open(&args[1])?;
    let h = File::open(&args[2])?;
    let read = |name: &str| p.dataset(name)?.read_raw::<f64>();
    let x = read("combined/range_km")?;
    let base = read("combined/ne_m3")?;
    let tr = read("fit/range_km")?;
    let te = read("fit/te_k")?;
    let f = h.dataset("offset_magnitude_hz")?.read_raw::<f64>()?;
    let ranges = h.dataset("slant_range_km")?.read_raw::<f64>()?;
    let a = h.dataset("fractional_excess")?.read_raw::<f64>()?;
    let n = f.len();
    let nr = ranges.len();
    ensure!(a.len() == 2 * n * nr && n > 100);
    let mut tracks = vec![Vec::new()];
    let mut prev = 0.;
    for i in 0..nr {
        let peak = |j: usize| {
            a[j * n..(j + 1) * n]
                .iter()
                .enumerate()
                .max_by(|a, b| a.1.total_cmp(b.1))
                .unwrap()
        };
        let (l, u) = peak(i);
        let (r, v) = peak(i + nr);
        let line = (f[l] + f[r]) / 2.;
        if u.min(*v) < 0.04 || l.abs_diff(r) > 3 {
            prev = 0.;
            continue;
        }
        if (line - prev).abs() > 60000. {
            tracks.push(Vec::new());
        }
        tracks.last_mut().unwrap().push((i, l, r, line));
        prev = line;
    }
    let track = tracks.into_iter().max_by_key(Vec::len).unwrap();
    ensure!(track.len() >= 20);
    let mut r = vec![];
    let mut ne = vec![];
    let mut fp = vec![];
    let mut temps = vec![];
    let mut signed = vec![];
    for (i, l, k, line) in track {
        let t = interp(&tr, &te, ranges[i]);
        let f2 = line * line
            - 3. * (860e6_f64 / 299792458.).powi(2) * 1.380649e-23 * t / 9.1093837139e-31;
        ensure!(f2 > 0.);
        r.push(ranges[i]);
        temps.push(t);
        fp.push(f2.sqrt());
        signed.extend([-f[l], f[k]]);
        ne.push(
            f2 * std::f64::consts::TAU.powi(2) * 8.8541878188e-12 * 9.1093837139e-31
                / 1.602176634e-19_f64.powi(2),
        );
    }
    // Match the scale at either end, then relax it outside the measured track.
    let lo = r[0];
    let hi = *r.last().unwrap();
    let mut grid: Vec<_> = x
        .iter()
        .copied()
        .filter(|t| *t < lo - 1e-6 || *t > hi + 1e-6)
        .collect();
    grid.extend_from_slice(&r);
    grid.sort_by(f64::total_cmp);
    let mut density = vec![];
    let mut weights = vec![];
    for &t in &grid {
        let (edge, width) = if t < lo { (lo, 25.) } else { (hi, 75.) };
        let w = if (lo..=hi).contains(&t) {
            1.
        } else {
            0.5 + 0.5 * (std::f64::consts::PI * ((t - edge).abs() / width).min(1.)).cos()
        };
        let ratio = interp(&r, &ne, t) / interp(&x, &base, t.clamp(lo, hi));
        density.push(interp(&x, &base, t) * (1. + w * (ratio - 1.)));
        weights.push(w);
    }
    let out = File::create_excl(&args[3])?;
    // Conditional on the thermal correction and gain. Remove systematic
    // sideband asymmetry before estimating scatter of the two-peak mean.
    let delta: Vec<f64> = signed.chunks_exact(2).map(|p| p[0] + p[1]).collect();
    let mean = delta.iter().sum::<f64>() / delta.len() as f64;
    let sigma = 0.5
        * (delta.iter().map(|d| (d - mean).powi(2)).sum::<f64>() / (delta.len() - 1) as f64).sqrt();
    let pair_se: Vec<_> = signed
        .chunks_exact(2)
        .enumerate()
        .map(|(i, p)| ne[i] * (p[1] - p[0]) * sigma / fp[i].powi(2))
        .collect();
    let hybrid_se = read("combined/conditional_sem_m3")?;
    let se: Vec<_> = grid
        .iter()
        .zip(&density)
        .map(|(&t, &y)| {
            if (lo..=hi).contains(&t) {
                interp(&r, &pair_se, t)
            } else {
                y * interp(&x, &hybrid_se, t) / interp(&x, &base, t)
            }
        })
        .collect();
    ensure!(se.iter().zip(&density).all(|(&s, &y)| s > 0. && s < y));
    for (key, v) in [
        ("range_km", &grid),
        ("ne_m3", &density),
        ("conditional_se_m3", &se),
        ("correction_weight", &weights),
        ("pairs/range_km", &r),
        ("pairs/ne_m3", &ne),
        ("pairs/fp_hz", &fp),
        ("pairs/te_k", &temps),
    ] {
        out.new_dataset_builder().with_data(v).create(key)?;
    }
    out.new_dataset::<f64>()
        .shape((r.len(), 2))
        .create("pairs/signed_hz")?
        .write_raw(&signed)?;
    let filtered: Vec<f32> = a
        .chunks_exact(n * nr)
        .flat_map(|s| filter(s, n))
        .map(|v| v as f32)
        .collect();
    out.new_dataset::<f32>()
        .shape((2, nr, n))
        .create("filtered_excess")?
        .write_raw(&filtered)?;
    println!("{} pairs from {lo} to {hi} km", r.len());
    Ok(())
}
