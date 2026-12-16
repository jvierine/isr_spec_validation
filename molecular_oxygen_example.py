"""Build the README's mixed atomic and molecular oxygen comparison."""
import argparse
from pathlib import Path

import h5py
import numpy as np

from call_settings import run_analytic
from compare import error, ours
from metadata import attach


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    case = {
        "name": "oxygen_molecular_mix_440.2MHz",
        "radar_hz": 440.2e6,
        "ne": 1e11,
        "te": 500.,
        "ti": 500.,
        "B": 0.,
        "theta": 0.,
        "nu_e": 0.,
        "nu_i": 0.,
        "ions": [("O+", 16., .5), ("O2+", 32., .25), ("NO+", 30., .25)],
        "frequency_hz": np.linspace(-100e3, 100e3, 801),
    }
    analytic, kinetic = run_analytic(case)[-1], ours(case)[-1]
    np.testing.assert_allclose(kinetic, kinetic[::-1], rtol=1e-12)
    assert np.all(kinetic >= 0) and error(analytic, kinetic) < 1e-12

    with h5py.File(args.output, "w") as h5:
        attach(h5, case)
        h5["frequency_hz"] = case["frequency_hz"]
        h5["code_names"] = np.asarray(["Analytic", "Kinetic"], dtype=h5py.string_dtype())
        h5["Analytic/S_total"] = analytic
        h5["Kinetic/S_total"] = kinetic
    print(f"Maximum relative difference: {error(analytic, kinetic):.3g}")


if __name__ == "__main__":
    main()
