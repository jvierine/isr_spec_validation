use anyhow::Result;
use hdf5::File;
use rustplotlib::*;

// Display only. Local linear regression avoids flattening the ends of the profile.
fn smooth(r: &[f64], values: &[f64], coarse: bool) -> Vec<f64> {
    r.iter()
        .zip(values)
        .map(|(&x, &v)| {
            if x <= 150. {
                return v;
            }
            let width = if coarse {
                40.
            } else {
                10. * ((x - 150.) / 30.).min(1.)
            };
            let (mut a, mut b, mut c, mut d, mut e) = (0., 0., 0., 0., 0.);
            for (&t, &n) in r.iter().zip(values) {
                let u = (t - x) / width;
                if u.abs() > 4. {
                    continue;
                }
                let w = (-0.5 * u * u).exp();
                a += w;
                b += w * u;
                c += w * u * u;
                d += w * n.ln();
                e += w * u * n.ln();
            }
            if a * c - b * b <= 1e-12 {
                v
            } else {
                ((c * d - b * e) / (a * c - b * b)).exp()
            }
        })
        .collect()
}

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
    let aided = File::open("tables/examples/arecibo_density.h5")?;
    let x = aided.dataset("range_km")?.read_raw::<f64>()?;
    let density_values = aided.dataset("ne_m3")?.read_raw::<f64>()?;
    let points = x
        .iter()
        .zip(&density_values)
        .map(|(&r, &v)| [v.log10(), r])
        .collect();
    density.push(Layer::Line(Line::new(points, "#245774")));
    keys.push(LegendEntry::line(r"$N_e$", "#245774"));
    let mut legend = Legend::new(keys);
    legend.columns = 1;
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
    for (k, label) in ["Real ACF", "Imaginary ACF"].iter().enumerate() {
        let mut limits = [-0.5_f64, 0.5_f64];
        for j in k * n..(k + 1) * n {
            let y = data[gate * 2 * n + j] / norm;
            let e = cov[(gate * 2 * n + j) * 2 * n + j].sqrt() / norm;
            limits[0] = limits[0].min(y - e - 0.08);
            limits[1] = limits[1].max(y + e + 0.08);
        }
        let mut panel = Panel::new(
            Rect::new(110., 26. + k as f64 * 48., 61., 39.),
            Axes::new(
                [0., 440.],
                limits,
                if k == 1 { "Lag (µs)" } else { "" },
                *label,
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
        let (x, y): (Vec<_>, Vec<_>) = r
            .into_iter()
            .zip(n)
            .filter(|(x, _)| group == "fit" || (*x >= 300. && (group != "coded" || *x < 850.)))
            .unzip();
        let points = x
            .iter()
            .zip(smooth(&x, &y, group != "fit"))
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
    fig.panels[0] = density;
    fig.save("figures/arecibo_components.png")?;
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
    let dense = File::open("tables/examples/arecibo_plasma.h5")?;
    let r = dense.dataset("slant_range_km")?.read_raw::<f64>()?;
    let f = dense.dataset("offset_magnitude_hz")?.read_raw::<f64>()?;
    let z = aided.dataset("filtered_excess")?.read_raw::<f64>()?;
    let mut profile = Figure::new(IntendedUse::ArticleWide);
    profile.height_mm = 119.;
    profile.raster_dpi = 850.;
    let scale = profile.scale(Scale::new(
        [-1., 10.],
        Normalization::Linear,
        ColorMap::inferno(),
    )?);
    let edges = |v: &[f64]| {
        (0..=v.len())
            .map(|i| v[0] + (i as f64 - 0.5) * (v[1] - v[0]))
            .collect::<Vec<_>>()
    };
    let anchors = read("calibration/range_km")?;
    for side in 0..2 {
        let sign = if side == 0 { -1. } else { 1. };
        let mut x: Vec<_> = f.iter().map(|a| sign * a / 1e6).collect();
        let mut values: Vec<_> = z
            .chunks_exact(r.len() * f.len())
            .nth(side)
            .unwrap()
            .iter()
            .map(|v| v * 100.)
            .collect();
        if side == 0 {
            x.reverse();
            for row in values.chunks_exact_mut(f.len()) {
                row.reverse();
            }
        }
        let mut ax = Axes::new(
            [x[0], x[x.len() - 1]],
            [r[0], r[r.len() - 1]],
            "Frequency offset (MHz)",
            if side == 0 { "Slant range (km)" } else { "" },
        );
        ax.yticks = vec![150., 180., 210., 240., 270., 300., 330.];
        let mut panel = Panel::new(Rect::new(17. + side as f64 * 74., 6., 63., 94.), ax);
        panel.push(Layer::Pcolormesh(Field::new(
            edges(&x),
            edges(&r),
            values,
            scale,
        )?));
        for (p, y) in peaks.iter().zip(&anchors) {
            let ring = (0..=60)
                .map(|i| {
                    let a = i as f64 * std::f64::consts::TAU / 60.;
                    [sign * p / 1e6 + 0.095 * a.cos(), y + 3.35 * a.sin()]
                })
                .collect();
            panel.push(Layer::Line(Line::new(ring, "#60eeff")));
        }
        profile.panels.push(panel);
    }
    profile.colorbars.push(Colorbar::new(
        Rect::new(158., 6., 2.5, 94.),
        scale,
        r"Excess power (\%)",
        vec![0., 2., 4., 6., 8., 10.],
    ));
    profile.save("figures/arecibo_plasma.png")?;
    let mut comparison = Figure::new(IntendedUse::ArticleWide);
    comparison.height_mm = 100.;
    let mut pane = Panel::new(
        Rect::new(22., 16., 144., 66.),
        Axes::new(
            [0.5, 4.5],
            [110., 410.],
            r"$N_e\;[10^{11}\,\mathrm{m}^{-3}]$",
            "Slant range (km)",
        ),
    );
    let points = x
        .iter()
        .zip(&density_values)
        .filter(|(r, _)| **r >= 110. && **r <= 410.)
        .map(|(&r, &v)| [v / 1e11, r])
        .collect();
    pane.push(Layer::Line(Line::new(points, "#245774")));
    comparison.panels.push(pane);
    comparison.save("figures/arecibo_density.png")?;

    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.height_mm = 121.;
    let r = read("merged/range_km")?;
    for (i, (limits, xlabel, series)) in [
        (
            [0., 4.8],
            r"$N_e\;[10^{11}\,\mathrm{m}^{-3}]$",
            vec![
                ("fit/ne_m3", "ACF fit", "#8996a0"),
                ("merged/ne_m3", "Hybrid", "#116692"),
            ],
        ),
        (
            [0., 3300.],
            "Temperature (K)",
            vec![
                ("merged/ti_k", r"$T_i$", "#156b61"),
                ("merged/te_k", r"$T_e$", "#be562a"),
            ],
        ),
        (
            [-100., 100.],
            "Velocity (m/s)",
            vec![(
                "merged/velocity_positive_frequency_m_s",
                r"$v_i$",
                "#61448b",
            )],
        ),
    ]
    .into_iter()
    .enumerate()
    {
        let mut axes = Axes::new(
            limits,
            [100., 485.],
            xlabel,
            if i == 0 { "Slant range (km)" } else { "" },
        );
        axes.yticks = vec![100., 200., 300., 400.];
        let mut panel = Panel::new(Rect::new(18. + i as f64 * 54., 24., 43., 80.), axes);
        let mut entries = vec![];
        for (key, name, color) in series {
            let v = read(key)?;
            let v = if key == "fit/ne_m3" {
                smooth(&r, &v, false)
            } else {
                v
            };
            let points = v
                .into_iter()
                .zip(&r)
                .map(|(v, r)| [if i == 0 { v / 1e11 } else { v }, *r])
                .collect();
            panel.push(Layer::Line(Line::new(points, color)));
            entries.push(LegendEntry::line(name, color));
        }
        if i == 0 {
            for (y, x) in anchors.iter().zip(read("calibration/ne_m3")?) {
                panel.push(Layer::Line(Line::new(
                    vec![[x / 1e11 - 0.14, *y], [x / 1e11 + 0.14, *y]],
                    "#ae1744",
                )));
            }
            entries.push(LegendEntry::line("Plasma lines", "#ae1744"));
        }
        let mut l = Legend::new(entries);
        l.position = LegendPosition::AboveCenter;
        panel.legend = Some(l);
        fig.panels.push(panel);
    }
    fig.save("figures/arecibo_merged.png")?;
    let mut zoom = Figure::new(IntendedUse::ArticleWide);
    zoom.height_mm = 85.;
    let mut panel = Panel::new(
        Rect::new(19., 16., 149., 53.),
        Axes::new([7., 103.], [-1., 1.9], "Lag (µs)", "Real ACF at 240 km"),
    );
    let mut key = Legend::new(vec![
        LegendEntry::line("Measured ± SE", "#245774"),
        LegendEntry::line("Range–lag model", "#ad5122"),
    ]);
    key.columns = 2;
    key.position = LegendPosition::AboveCenter;
    panel.legend = Some(key);
    for (j, t) in lag.iter().take(19).enumerate() {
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
                .take(19)
                .enumerate()
                .map(|(i, t)| [*t, a[gate * 2 * n + i] / norm])
                .collect(),
            color,
        )));
    }
    zoom.panels.push(panel);
    zoom.save("figures/arecibo_short.png")?;
    Ok(())
}
