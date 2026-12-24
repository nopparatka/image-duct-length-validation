import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyse_field as af

FR = 0.1
Q0_MAIN = 2000.0
Q0_ALTERNATIVES = (1000.0, 4000.0)
SEEDS = range(1, 21)
SEEDS20 = os.path.join(af.FIELD, "results", "seeds20_per_colour.csv")

EXPECTED_SIZES = {
    3: [(24, 12), (20, 10), (16, 8)],
    4: [(24, 12), (22, 10), (18, 10), (14, 8)],
    6: [(24, 12), (22, 12), (20, 10), (18, 10), (16, 8), (12, 6)],
}


def nearest_even(x):
    return 2 * int(round(x / 2))


def duct_sizes(n, q0, fr=FR):
    sizes = []
    for i in range(1, n + 1):
        q = q0 * (n - i + 1) / n
        de = (0.12317 * q ** 1.82 / fr) ** (1 / 4.86)
        w = 1.317 * de
        sizes.append((nearest_even(w), nearest_even(w / 2)))
    return sizes


def area_errors(meas, ref, seed, q0):
    errors = []
    for s in af.INCLUDED_SYSTEMS:
        colours = list(ref[s])
        k = [0.545 * (w + h) + 1 for w, h in duct_sizes(len(colours), q0)]
        row = []
        for a in af.SETS:
            am = sum(k[i] * meas["number_erased", seed, s, a, c] for i, c in enumerate(colours))
            ar = sum(k[i] * ref[s][c] for i, c in enumerate(colours))
            row.append(100 * (am - ar) / ar)
        errors.append(row)
    return np.array(errors)


def main():
    ref = af.load_reference()
    meas = af.load_measured(SEEDS20)
    assert len(ref) == 9

    print("Assumed duct sizes, Q0 = 2000 cfm, FR = 0.1 (W x H, in.)")
    for n in sorted({len(v) for v in ref.values()}):
        sz = duct_sizes(n, Q0_MAIN)
        assert sz == EXPECTED_SIZES[n], (n, sz)
        print(f"  {n} colours: " + ", ".join(f"{w}x{h}" for w, h in sz))

    x = area_errors(meas, ref, 1, Q0_MAIN)
    assert x.shape == (9, 3)
    signed, mean_abs, max_abs = x.mean(), np.abs(x).mean(), np.abs(x).max()
    bias, lo, hi = af.loa(x)
    print("\nTotal sheet-area error, 27 images, seed 1, Q0 = 2000 cfm")
    print(f"  signed mean {signed:+.4f}%  mean absolute {mean_abs:.4f}%  max {max_abs:.4f}%")
    print(f"  95% limits of agreement {lo:+.4f}% to {hi:+.4f}%")

    alt = {}
    for q0 in Q0_ALTERNATIVES:
        alt[q0] = np.abs(area_errors(meas, ref, 1, q0)).mean()
        print(f"  Q0 = {q0:.0f} cfm: mean absolute {alt[q0]:.4f}%")

    per_seed = [area_errors(meas, ref, sd, Q0_MAIN) for sd in SEEDS]
    abs_means = [np.abs(e).mean() for e in per_seed]
    largest = max(np.abs(e).max() for e in per_seed)
    print("\n20 seeds, Q0 = 2000 cfm")
    print(f"  mean absolute {min(abs_means):.4f}% to {max(abs_means):.4f}%")
    print(f"  largest error of one image {largest:.4f}%")

    checks = [
        (signed, -0.40), (mean_abs, 1.24), (max_abs, 3.86), (lo, -3.85), (hi, 3.06),
        (alt[1000.0], 1.24), (alt[4000.0], 1.26),
        (min(abs_means), 1.23), (max(abs_means), 1.85), (largest, 17.3),
    ]
    for value, reported in checks:
        decimals = 1 if reported == 17.3 else 2
        assert round(value, decimals) == reported, (value, reported)
    print("\nAll values agree with the paper (Section 4 and Section S8).")


if __name__ == "__main__":
    main()
