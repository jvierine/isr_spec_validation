use anyhow::Result;
use hdf5::File;
use rustplotlib::*;

fn main() -> Result<()> {
    let h = File::open("tables/examples/arecibo.h5")?;
    let read = |name: &str| h.dataset(name)?.read_raw::<f64>();
    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.height_mm = 132.;
    let mut density = Panel::new(
        Rect::new(22., 26., 65., 87.),
        Axes::new(
            [0., 4.6],
            [100., 900.],
            r"$N_e\;[10^{11}\,\mathrm{m}^{-3}]$",
            "Slant range (km)",
        ),
    );
    let mut keys = Vec::new();
    for (group, field, name, color) in [
        ("fit", "ne_m3", "Ion fit", "#245774"),
        ("uncoded", "ne_proxy_m3", "Uncoded", "#ad5122"),
        ("coded", "ne_proxy_m3", "Coded", "#408367"),
    ] {
        let r = read(&format!("{group}/range_km"))?;
        let n = read(&format!("{group}/{field}"))?;
        let points = r
            .iter()
            .zip(n)
            .filter(|(x, _)| group == "fit" || **x >= 300.)
            .map(|(x, y)| [y / 1e11, *x])
            .collect();
        density.push(Layer::Line(Line::new(points, color)));
        keys.push(LegendEntry::line(name, color));
    }
    for (r, n) in read("calibration/range_km")?
        .iter()
        .zip(read("calibration/ne_m3")?)
    {
        density.push(Layer::Line(Line::new(
            vec![[n / 1e11 - 0.09, *r], [n / 1e11 + 0.09, *r]],
            "#95253c",
        )));
    }
    keys.push(LegendEntry::line("Plasma", "#95253c"));
    let mut legend = Legend::new(keys);
    legend.columns = 2;
    legend.position = LegendPosition::AboveCenter;
    density.legend = Some(legend);
    fig.panels.push(density);
    let f = read("fit/frequency_hz")?;
    let r = read("fit/range_km")?;
    let gate = r.iter().position(|x| *x > 239.).unwrap();
    let mut panel = Panel::new(
        Rect::new(110., 26., 61., 87.),
        Axes::new(
            [-13., 13.],
            [-0.25, 1.4],
            "Frequency (kHz)",
            "Relative power",
        ),
    );
    let mut labels = Vec::new();
    let section = gate * f.len()..(gate + 1) * f.len();
    let peak = read("fit/model_power")?[section.clone()]
        .iter()
        .copied()
        .fold(0., f64::max);
    for (key, name, color) in [
        ("observed_power", "Measured", "#245774"),
        ("model_power", "Fit", "#ad5122"),
    ] {
        let p = read(&format!("fit/{key}"))?;
        let points = f
            .iter()
            .zip(&p[section.clone()])
            .map(|(x, y)| [x / 1000., y / peak])
            .collect();
        panel.push(Layer::Line(Line::new(points, color)));
        labels.push(LegendEntry::line(name, color));
    }
    let mut legend = Legend::new(labels);
    legend.position = LegendPosition::AboveCenter;
    panel.legend = Some(legend);
    fig.panels.push(panel);
    fig.save("figures/arecibo.png")?;
    Ok(())
}
