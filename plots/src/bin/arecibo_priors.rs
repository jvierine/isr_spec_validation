use anyhow::Result;
use rustplotlib::*;
fn main() -> Result<()> {
    let h = hdf5::File::open("tables/examples/arecibo_priors.h5")?;
    let r = h.dataset("range_km")?.read_raw::<f64>()?;
    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.width_mm = 435.;
    fig.height_mm = 214.;
    for (i, (key, label, lim)) in [
        ("ne_m3", r"$N_e$ (m$^{-3}$)", [9.7, 11.75]),
        ("te_k", r"$T_e$ (K)", [0., 3600.]),
        ("ti_k", r"$T_i$ (K)", [0., 3600.]),
        ("vi_m_s", r"$v_i$ (m/s)", [-60., 450.]),
        ("h_fraction", r"H$^+$ (\%)", [0., 55.]),
        ("he_fraction", r"He$^+$ (\%)", [-6., 20.]),
    ]
    .into_iter()
    .enumerate()
    {
        let mut ax = Axes::new(
            lim,
            [100., 1275.],
            label,
            if i == 0 { "Slant range (km)" } else { "" },
        );
        ax.yticks = vec![200., 400., 600., 800., 1000., 1200.];
        if i == 0 {
            ax.xticks = vec![10., 11., 11.602059991];
            ax.xticklabels = Some(vec![
                r"$10^{10}$".into(),
                r"$10^{11}$".into(),
                r"$4\times10^{11}$".into(),
            ]);
        }
        if i == 1 || i == 2 {
            ax.xticks = vec![1000., 2000., 3000.];
        }
        let mut p = Panel::new(Rect::new(21. + 69. * i as f64, 20., 60., 173.), ax);
        let mut entries = vec![];
        for (group, title, color) in [
            ("baseline", "Original", "#9e5133"),
            ("weak", "Weak prior", "#135f84"),
        ] {
            let v = h.dataset(&format!("{group}/{key}"))?.read_raw::<f64>()?;
            let se = h.dataset(&format!("{group}/se/{key}"))?.read_raw::<f64>()?;
            let first = if i >= 4 { 33 } else { 0 };
            let coord = |a: f64| match i {
                0 => a.log10(),
                4 | 5 => 100. * a,
                _ => a,
            };
            let (start, ink) = if group == "weak" {
                (0, "#629cbb")
            } else {
                (4, "#ce9077")
            };
            for j in (start..=192).step_by(8) {
                if j < first {
                    continue;
                }
                let lo = coord(v[j] - se[j]);
                let hi = coord(v[j] + se[j]);
                p.push(Layer::Line(Line::new(vec![[lo, r[j]], [hi, r[j]]], ink)));
                for x in [lo, hi] {
                    p.push(Layer::Line(Line::new(
                        vec![[x, r[j] - 4.], [x, r[j] + 4.]],
                        ink,
                    )));
                }
            }
            p.push(Layer::Line(Line::new(
                (first..=192).map(|j| [coord(v[j]), r[j]]).collect(),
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
