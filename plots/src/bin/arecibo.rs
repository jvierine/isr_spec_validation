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
            [9.7, 11.8],
            [100., 1320.],
            r"$\log_{10}(N_e\,\mathrm{m}^{3})$",
            "Slant range (km)",
        ),
    );
    let mut keys = Vec::new();
    for (group, field, name, color) in [
        ("fit", "ne_m3", "Joint fit", "#245774"),
        ("uncoded", "ne_proxy_m3", "Uncoded", "#ad5122"),
        ("coded", "ne_proxy_m3", "Coded", "#408367"),
    ] {
        let r = read(&format!("{group}/range_km"))?;
        let n = read(&format!("{group}/{field}"))?;
        let points = r
            .iter()
            .zip(n)
            .filter(|(x, _)| group == "fit" || (**x >= 300. && (group != "coded" || **x < 850.)))
            .map(|(x, y)| [y.log10(), *x])
            .collect();
        density.push(Layer::Line(Line::new(points, color)));
        keys.push(LegendEntry::line(name, color));
    }
    for (r, n) in read("calibration/range_km")?
        .iter()
        .zip(read("calibration/ne_m3")?)
    {
        density.push(Layer::Line(Line::new(
            vec![[n.log10() - 0.035, *r], [n.log10() + 0.035, *r]],
            "#95253c",
        )));
    }
    keys.push(LegendEntry::line("Plasma", "#95253c"));
    let mut legend = Legend::new(keys);
    legend.columns = 2;
    legend.position = LegendPosition::AboveCenter;
    density.legend = Some(legend);
    fig.panels.push(density);
    let lag = read("fit/lag_us")?;
    let n = lag.len();
    let gate = 44;
    let data = read("fit/observed_acf")?;
    let model = read("fit/model_acf")?;
    let cov = read("fit/covariance_mean")?;
    let norm = data[gate * 2 * n];
    for (k, label, limits) in [
        (0, "Real ACF", [-1.3, 1.5]),
        (1, "Imaginary ACF", [-0.95, 0.95]),
    ] {
        let mut panel = Panel::new(
            Rect::new(110., 26. + k as f64 * 48., 61., 39.),
            Axes::new(
                [0., 250.],
                limits,
                if k == 1 { "Lag (µs)" } else { "" },
                label,
            ),
        );
        for (i, t) in lag.iter().enumerate() {
            let j = k * n + i;
            let v = data[gate * 2 * n + j] / norm;
            let e = cov[(gate * 2 * n + j) * 2 * n + j].sqrt() / norm;
            panel.push(Layer::Line(Line::new(
                vec![[*t, v - e], [*t, v + e]],
                "#89adbf",
            )));
        }
        for (a, color) in [(&data, "#245774"), (&model, "#ad5122")] {
            panel.push(Layer::Line(Line::new(
                lag.iter()
                    .enumerate()
                    .map(|(i, t)| [*t, a[(gate * 2 + k) * n + i] / norm])
                    .collect(),
                color,
            )));
        }
        if k == 0 {
            let mut key = Legend::new(vec![
                LegendEntry::line("Measured ± SE", "#245774"),
                LegendEntry::line("Joint fit", "#ad5122"),
            ]);
            key.position = LegendPosition::AboveCenter;
            panel.legend = Some(key);
        }
        fig.panels.push(panel);
    }
    fig.save("figures/arecibo.png")?;
    let f = read("plasma_frequency_hz")?;
    let peaks = read("calibration/frequency_hz")?;
    let excess = read("calibration/excess")?;
    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.height_mm = 112.;
    for (side, sign) in [-1., 1.].into_iter().enumerate() {
        let mut axes = Axes::new(
            if side == 0 {
                [-6.25, -3.85]
            } else {
                [3.85, 6.25]
            },
            [173., 329.],
            "Offset (MHz)",
            if side == 0 { "Slant range (km)" } else { "" },
        );
        axes.yticks = vec![180., 210., 240., 270., 300.];
        let mut panel = Panel::new(Rect::new(19. + side as f64 * 81., 18., 71., 78.), axes);
        for (i, peak) in peaks.iter().enumerate() {
            let base = 180. + 30. * i as f64;
            let x = sign * peak / 1e6;
            let pts: Vec<[f64; 2]> = f
                .iter()
                .enumerate()
                .filter(|(_, v)| (3.85e6..6.25e6).contains(&(**v * sign)))
                .map(|(j, v)| [*v / 1e6, base + 120. * excess[i * f.len() + j]])
                .collect();
            let y = pts.iter().find(|p| p[0] == x).unwrap()[1];
            panel.push(Layer::Line(Line::new(
                vec![[pts[0][0], base], [pts.last().unwrap()[0], base]],
                "#d4dce2",
            )));
            panel.push(Layer::Line(Line::new(pts, "#245774")));
            panel.push(Layer::Line(Line::new(
                vec![[x - 0.025, y + 5.], [x, y + 1.], [x + 0.025, y + 5.]],
                "#bd302b",
            )));
        }
        let mut key = Legend::new(vec![if side == 0 {
            LegendEntry::line("Coded plasma spectrum", "#245774")
        } else {
            LegendEntry::line("Selected pair", "#bd302b")
        }]);
        key.position = LegendPosition::AboveCenter;
        panel.legend = Some(key);
        fig.panels.push(panel);
    }
    fig.save("figures/plasma_pairs.png")?;
    Ok(())
}
