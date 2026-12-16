use rustplotlib::*;
pub fn bars(
    p: &mut Panel,
    r: &[f64],
    ne: &[f64],
    se: &[f64],
    limits: [f64; 2],
    spacing: f64,
    log: bool,
) {
    let mut last = f64::NEG_INFINITY;
    let coord = |x: f64| if log { x.log10() } else { x / 1e11 };
    let cap = (limits[1] - limits[0]) * 0.004;
    for ((&y, &v), &s) in r.iter().zip(ne).zip(se) {
        if y < limits[0] || y > limits[1] || y - last < spacing {
            continue;
        }
        last = y;
        let lo = coord(v - s);
        let hi = coord(v + s);
        let ink = "#629cbb";
        p.push(Layer::Line(Line::new(vec![[lo, y], [hi, y]], ink)));
        for x in [lo, hi] {
            p.push(Layer::Line(Line::new(
                vec![[x, y - cap], [x, y + cap]],
                ink,
            )));
        }
    }
}
