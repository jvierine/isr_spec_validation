use anyhow::Result;
use rustplotlib::*;
fn main() -> Result<()> {
    let h = hdf5::File::open("tables/examples/arecibo_priors.h5")?;
    let r = h.dataset("range_km")?.read_raw::<f64>()?;
    let mut fig = Figure::new(IntendedUse::ArticleWide);
    fig.width_mm = 295.;
    fig.height_mm = 134.;
    for (i, (key, label, lim)) in [
        ("te_k", r"$T_e$ (K)", [1800., 3350.]),
        ("ti_k", r"$T_i$ (K)", [1800., 3350.]),
        ("h_fraction", r"H$^+$ (\%)", [10., 46.]),
        ("he_fraction", r"He$^+$ (\%)", [3., 9.]),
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
        if i < 2 {
            ax.xticks = vec![2000., 2500., 3000.];
        }
        let mut p = Panel::new(Rect::new(21. + 69. * i as f64, 20., 60., 93.), ax);
        let mut entries = vec![];
        for (group, title, color) in [
            ("baseline", "Original", "#9e5133"),
            ("weak", "Weak prior", "#135f84"),
        ] {
            let v = h.dataset(&format!("{group}/{key}"))?.read_raw::<f64>()?;
            p.push(Layer::Line(Line::new(
                (107..=192)
                    .map(|j| [v[j] * if i < 2 { 1. } else { 100. }, r[j]])
                    .collect(),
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
