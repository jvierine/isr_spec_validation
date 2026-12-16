use anyhow::Result;
use rustplotlib::*;
fn main() -> Result<()> {
    let h = hdf5::File::open("tables/examples/arecibo_priors.h5")?;
    let r = h.dataset("range_km")?.read_raw::<f64>()?;
    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.width_mm = 365.;
    fig.height_mm = 154.;
    for (i, (key, label, lim)) in [
        ("ne_m3", r"$N_e$ ($10^{10}$ m$^{-3}$)", [0.5, 2.8]),
        ("te_k", r"$T_e$ (K)", [1000., 3600.]),
        ("ti_k", r"$T_i$ (K)", [1000., 3600.]),
        ("h_fraction", r"H$^+$ (\%)", [10., 55.]),
        ("he_fraction", r"He$^+$ (\%)", [-6., 20.]),
    ]
    .into_iter()
    .enumerate()
    {
        let mut ax = Axes::new(
            lim,
            [750., 1260.],
            label,
            if i == 0 { "Slant range (km)" } else { "" },
        );
        ax.yticks = vec![800., 900., 1000., 1100., 1200.];
        if i == 1 || i == 2 {
            ax.xticks = vec![1000., 2000., 3000.];
        }
        let mut p = Panel::new(Rect::new(21. + 69. * i as f64, 20., 60., 113.), ax);
        let mut entries = vec![];
        for (group, title, color) in [
            ("baseline", "Original", "#9e5133"),
            ("weak", "Weak prior", "#135f84"),
        ] {
            let v = h.dataset(&format!("{group}/{key}"))?.read_raw::<f64>()?;
            let se = h.dataset(&format!("{group}/se/{key}"))?.read_raw::<f64>()?;
            let scale = [1e-10, 1., 1., 100., 100.][i];
            let (start, ink) = if group == "weak" {
                (112, "#629cbb")
            } else {
                (108, "#ce9077")
            };
            for j in (start..=192).step_by(8) {
                let lo = (v[j] - se[j]) * scale;
                let hi = (v[j] + se[j]) * scale;
                p.push(Layer::Line(Line::new(vec![[lo, r[j]], [hi, r[j]]], ink)));
                for x in [lo, hi] {
                    p.push(Layer::Line(Line::new(
                        vec![[x, r[j] - 4.], [x, r[j] + 4.]],
                        ink,
                    )));
                }
            }
            p.push(Layer::Line(Line::new(
                (107..=192).map(|j| [v[j] * scale, r[j]]).collect(),
                color,
            )));
            entries.push(LegendEntry::line(title, color));
        }
        let mut legend = Legend::new(entries);
        legend.columns = 2;
        legend.position = LegendPosition::AboveCenter;
        p.legend = Some(legend);
        fig.panels.push(p);
    }
    fig.save("figures/arecibo_priors.png")?;
    Ok(())
}
