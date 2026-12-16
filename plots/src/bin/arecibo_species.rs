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
    Ok(())
}
