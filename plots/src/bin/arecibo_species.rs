#[path = "../density_bars.rs"]
mod density_bars;
use anyhow::Result;
use hdf5::File;
use rustplotlib::*;

fn main() -> Result<()> {
    let h = File::open("tables/examples/arecibo_species.h5")?;
    let read = |name: &str| h.dataset(name)?.read_raw::<f64>();
    let r = read("range_km")?;
    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.height_mm = 141.;
    for (i, (xlabel, limits, series)) in [
        (
            r"Ion fraction (\%)",
            [0., 65.],
            vec![("h_fraction", r"$\mathrm{H}^{+}$", "#156185", "#97bfd2")],
        ),
        (
            r"Ion fraction (\%)",
            [0., 20.],
            vec![("he_fraction", r"$\mathrm{He}^{+}$", "#84396c", "#d3a7c3")],
        ),
        (
            "Temperature (K)",
            [0., 4500.],
            vec![
                ("ti_k", r"$T_i$", "#156b61", "#9fcfc3"),
                ("te_k", r"$T_e$", "#b24c19", "#edbc97"),
            ],
        ),
    ]
    .into_iter()
    .enumerate()
    {
        let mut ax = Axes::new(
            limits,
            [100., 1300.],
            xlabel,
            if i == 0 { "Slant range (km)" } else { "" },
        );
        ax.yticks = vec![200., 400., 600., 800., 1000., 1200.];
        if i == 2 {
            ax.xticks = vec![0., 2000., 4000.];
        }
        let mut panel = Panel::new(Rect::new(18. + 54. * i as f64, 21., 42., 103.), ax);
        let mut keys = Vec::new();
        for (key, name, color, pale) in series {
            let v = read(&format!("fit/{key}"))?;
            let e = read(&format!("se/{key}"))?;
            let scale = if i < 2 { 100. } else { 1. };
            let low = if i < 2 { 299. } else { 107. };
            for j in (0..r.len()).step_by(8) {
                if r[j] < low || r[j] > 1260. {
                    continue;
                }
                panel.push(Layer::Line(Line::new(
                    vec![
                        [(scale * (v[j] - e[j])).max(0.), r[j]],
                        [(scale * (v[j] + e[j])).min(limits[1]), r[j]],
                    ],
                    pale,
                )));
            }
            let points = r
                .iter()
                .zip(v)
                .filter(|(x, _)| **x >= low && **x < 1260.)
                .map(|(x, y)| [y * scale, *x])
                .collect();
            panel.push(Layer::Line(Line::new(points, color)));
            keys.push(LegendEntry::line(name, color));
        }
        let mut l = Legend::new(keys);
        l.position = LegendPosition::AboveCenter;
        panel.legend = Some(l);
        fig.panels.push(panel);
    }
    fig.save("figures/arecibo_species.png")?;
    let mut all = Figure::new(IntendedUse::ArticleWide);
    all.width_mm = 294.;
    all.height_mm = 164.;
    let density = File::open("tables/examples/arecibo_density.h5")?;
    let se = density.dataset("conditional_se_m3")?.read_raw::<f64>()?;
    let ranges = density.dataset("range_km")?.read_raw::<f64>()?;
    let values = density.dataset("ne_m3")?.read_raw::<f64>()?;
    let ticks = vec![200., 400., 600., 800., 1000., 1200.];
    let mut ax = Axes::new(
        [9.8, 11.8],
        [100., 1300.],
        r"$N_e\;(\mathrm{m}^{-3})$",
        "Slant range (km)",
    );
    ax.yticks = ticks.clone();
    ax.xticks = vec![10., 11.];
    ax.xticklabels = Some(vec![r"$10^{10}$".into(), r"$10^{11}$".into()]);
    let mut den = Panel::new(Rect::new(19., 22., 46., 124.), ax);
    density_bars::bars(&mut den, &ranges, &values, &se, [100., 1300.], 36., true);
    den.push(Layer::Line(Line::new(
        ranges
            .iter()
            .zip(&values)
            .map(|(x, v)| [v.log10(), *x])
            .collect(),
        "#245774",
    )));
    let mut legend = Legend::new(vec![LegendEntry::line(r"$N_e$", "#245774")]);
    legend.position = LegendPosition::AboveCenter;
    den.legend = Some(legend);
    all.panels.push(den);
    for (k, idx) in [2, 3, 0, 1].into_iter().enumerate() {
        if idx == 3 {
            let mut ax = Axes::new([-100., 400.], [100., 1300.], "Velocity (m/s)", "");
            ax.xticks = vec![0., 200., 400.];
            ax.yticks = ticks.clone();
            let mut panel = Panel::new(Rect::new(0., 0., 46., 124.), ax);
            let v = read("fit/vi_m_s")?;
            let e = read("se/vi_m_s")?;
            for j in (0..=192).step_by(8) {
                panel.push(Layer::Line(Line::new(
                    vec![[v[j] - e[j], r[j]], [v[j] + e[j], r[j]]],
                    "#afa3c9",
                )));
            }
            panel.push(Layer::Line(Line::new(
                (0..=192).map(|j| [v[j], r[j]]).collect(),
                "#58408e",
            )));
            let mut l = Legend::new(vec![LegendEntry::line(r"$v_i$", "#58408e")]);
            l.position = LegendPosition::AboveCenter;
            panel.legend = Some(l);
            fig.panels.push(panel);
        }
        let mut p = fig.panels[idx].clone();
        p.rect = Rect::new(76. + 55. * k as f64, 22., 43., 124.);
        p.axes.as_mut().unwrap().ylabel.clear();
        all.panels.push(p);
    }
    all.save("figures/arecibo_full.png")?;
    Ok(())
}
