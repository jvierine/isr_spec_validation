// Digital RF layout of the 25 MHz Arecibo Zenodo recording.
use anyhow::{Result, ensure};
use hdf5::{File, H5Type};
use rayon::prelude::*;
use rustfft::{FftPlanner, num_complex::Complex32};
use std::path::Path;
const N: usize = 11000;
const NR: usize = 301;
const NF: usize = 1981;
const FS: usize = 25_000_000;
#[derive(H5Type, Clone, Copy)]
#[repr(C)]
struct IQ {
    r: i16,
    i: i16,
}
impl IQ {
    fn value(self) -> Complex32 {
        Complex32::new(self.r as f32, self.i as f32)
    }
}
fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().collect();
    ensure!(
        args.len() == 3,
        "arecibo_decode <arecibo_snippet> <plasma.h5>"
    );
    let fft = FftPlanner::<f32>::new().plan_fft_forward(N);
    let mut power = vec![0f64; NR * N];
    let mut count = 0;
    for sec in 10..26 {
        let time = 1462967034usize + sec;
        let path = Path::new(&args[1]).join(format!("ch/2016-05-11T11-00-00/rf@{time}.000.h5"));
        let h = File::open(path)?;
        ensure!(h.dataset("rf_data_index")?.read_raw::<u64>()? == [(time * FS) as u64, 0]);
        let raw = h.dataset("rf_data")?.read_raw::<IQ>()?;
        ensure!(raw.len() == FS);
        let mut replicas = vec![];
        for pulse in raw.chunks_exact(FS / 100) {
            let z = &pulse[14765..];
            let tx: Vec<_> = z[..N].iter().map(|q| q.value().conj()).collect();
            let peak = tx.iter().map(|q| q.norm()).fold(0f32, f32::max);
            if peak < 1000. || tx.iter().sum::<Complex32>().norm() >= 0.8 * peak * N as f32 {
                continue;
            }
            let rms =
                (tx.iter().map(|q| q.norm_sqr() as f64).sum::<f64>() / N as f64).sqrt() as f32;
            replicas.push((z, tx.into_iter().map(|q| q / rms).collect::<Vec<_>>()));
        }
        count += replicas.len();
        power.par_chunks_mut(N).enumerate().for_each_init(
            || {
                (
                    vec![Complex32::default(); N],
                    vec![Complex32::default(); fft.get_inplace_scratch_len()],
                )
            },
            |(buf, scratch), (g, row)| {
                let delay = 22500 + g * 125;
                for (z, tx) in &replicas {
                    for j in 0..N {
                        buf[j] = z[delay + j].value() * tx[j];
                    }
                    fft.process_with_scratch(buf, scratch);
                    for (v, q) in row.iter_mut().zip(buf.iter()) {
                        *v += q.norm_sqr() as f64 / N as f64;
                    }
                }
            },
        );
        eprintln!("{count}/1533");
    }
    ensure!(count == 1533);
    let mut data = vec![0f32; 2 * NR * NF];
    let mut excess = data.clone();
    for (index, row) in power.chunks(N).enumerate() {
        for s in 0..2 {
            let at = |i: usize| row[if s == 0 { N - i } else { i }] / count as f64;
            let mut rel = vec![];
            for i in 872..=2868 {
                let mut tmp = [0.; 151];
                for (j, t) in tmp.iter_mut().enumerate() {
                    *t = at(i + j - 75);
                }
                let median = *tmp.select_nth_unstable_by(75, f64::total_cmp).1;
                rel.push(at(i) / median - 1.);
            }
            let w: Vec<_> = (-8..=8).map(|k| (-(k * k) as f64 / 8.).exp()).collect();
            let norm = w.iter().sum::<f64>();
            for j in 0..NF {
                let k = (s * NR + index) * NF + j;
                data[k] = at(880 + j) as f32;
                excess[k] =
                    (w.iter().zip(&rel[j..]).map(|(a, b)| a * b).sum::<f64>() / norm) as f32;
            }
        }
    }
    let h = File::create_excl(&args[2])?;
    h.new_attr::<u64>()
        .create("coded_pulses")?
        .write_scalar(&(count as u64))?;
    let r: Vec<_> = (0..NR)
        .map(|i| (22500 + 125 * i) as f64 * 299792458. / (2. * FS as f64 * 1000.))
        .collect();
    let f: Vec<_> = (880..=2860)
        .map(|i| i as f64 * (FS as f64 / N as f64))
        .collect();
    h.new_dataset_builder()
        .with_data(&r)
        .create("slant_range_km")?;
    h.new_dataset_builder()
        .with_data(&f)
        .create("offset_magnitude_hz")?;
    for (name, v) in [("power", data), ("fractional_excess", excess)] {
        h.new_dataset::<f32>()
            .shape((2, NR, NF))
            .create(name)?
            .write_raw(&v)?;
    }
    Ok(())
}
