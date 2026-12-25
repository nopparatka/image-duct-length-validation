import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyse_field as af

SEEDS20 = os.path.join(af.FIELD, "results", "seeds20_per_colour.csv")
SEEDS = range(1, 21)
FR = 0.1
Q0_VALUES = (1000.0, 2000.0, 4000.0)

AREA_SYSTEMS = ["ME1_AHU2", "newR01", "F-111-1", "FCU-211-1", "FCU-211-2", "FCU-211-3", "FCU-211-4"]
MM = 25.4
SIZES = {
    "ME1_AHU2": {"red": (34, 16), "green": (24, 16), "blue": (16, 14), "magenta": (12, 12)},
    "newR01": {"red": (750 / MM, 450 / MM), "green": (650 / MM, 350 / MM), "blue": (550 / MM, 300 / MM),
               "magenta": (400 / MM, 300 / MM), "yellow": (300 / MM, 300 / MM), "cyan": (250 / MM, 200 / MM)},
    "F-111-1": {"red": (26, 20), "green": (22, 20), "blue": (16, 16), "magenta": (12, 12)},
    "FCU-211-1": {"red": (26, 20), "green": (20, 14), "blue": (14, 12)},
    "FCU-211-2": {"red": (26, 20), "green": (20, 20), "blue": (14, 14)},
    "FCU-211-3": {"red": (26, 20), "green": (20, 20), "blue": (14, 14)},
    "FCU-211-4": {"red": (26, 20), "green": (20, 20), "blue": (14, 14)},
}
SHORT_BRANCH = ("FCU-211-4", "blue", 0.630, (14, 12))
EXPECTED_AIRFLOW_SIZES = {
    3: [(24, 12), (20, 10), (16, 8)],
    4: [(24, 12), (22, 10), (18, 10), (14, 8)],
    6: [(24, 12), (22, 12), (20, 10), (18, 10), (16, 8), (12, 6)],
}


def coefficient(w, h):
    return 0.545 * (w + h) + 1


def table_s8_coefficients(ref):
    k = {s: {c: coefficient(*SIZES[s][c]) for c in ref[s]} for s in AREA_SYSTEMS}
    return k


def short_branch_coefficients(ref):
    k = table_s8_coefficients(ref)
    s, c, length, size = SHORT_BRANCH
    total = ref[s][c]
    k[s][c] = (coefficient(*SIZES[s][c]) * (total - length) + coefficient(*size) * length) / total
    return k


def airflow_sizes(n, q0, fr=FR):
    sizes = []
    for i in range(1, n + 1):
        q = q0 * (n - i + 1) / n
        de = (0.12317 * q ** 1.82 / fr) ** (1 / 4.86)
        w = 1.317 * de
        sizes.append((2 * round(w / 2), 2 * round(w / 2 / 2)))
    return sizes


def airflow_coefficients(ref, q0):
    k = {}
    for s in AREA_SYSTEMS:
        sizes = airflow_sizes(len(ref[s]), q0)
        k[s] = {c: coefficient(*sizes[i]) for i, c in enumerate(ref[s])}
    return k


def area_errors(meas, ref, k, seed):
    out = np.zeros((len(AREA_SYSTEMS), len(af.SETS)))
    for i, s in enumerate(AREA_SYSTEMS):
        a_ref = sum(k[s][c] * ref[s][c] for c in ref[s])
        for j, a in enumerate(af.SETS):
            a_meas = sum(k[s][c] * meas["number_erased", seed, s, a, c] for c in ref[s])
            out[i, j] = 100 * (a_meas - a_ref) / a_ref
    return out


def length_errors(meas, ref, seed):
    out = np.zeros((len(AREA_SYSTEMS), len(af.SETS)))
    for i, s in enumerate(AREA_SYSTEMS):
        r = sum(ref[s].values())
        for j, a in enumerate(af.SETS):
            out[i, j] = 100 * (sum(meas["number_erased", seed, s, a, c] for c in ref[s]) - r) / r
    return out


def reference_area(ref, k, s):
    return sum(k[s][c] * ref[s][c] for c in ref[s])


def scenario(meas, ref, k):
    x = area_errors(meas, ref, k, 1)
    worst = max(np.abs(area_errors(meas, ref, k, sd)).max() for sd in SEEDS)
    return dict(signed=x.mean(), absolute=np.abs(x).mean(), max_abs=np.abs(x).max(), max_seeds=worst)


def main():
    ref = af.load_reference()
    meas = af.load_measured(SEEDS20)
    assert sorted(SIZES) == sorted(AREA_SYSTEMS)
    for s in AREA_SYSTEMS:
        assert list(SIZES[s]) == list(ref[s]), s
    assert set(AREA_SYSTEMS) < set(af.INCLUDED_SYSTEMS) and len(AREA_SYSTEMS) * len(af.SETS) == 21

    k = table_s8_coefficients(ref)
    length = length_errors(meas, ref, 1)
    x = area_errors(meas, ref, k, 1)
    print("Sheet-metal area, seven systems, 21 number-erased images (Section 5 and Section S8)")
    print(f"Mean absolute total-length error, same 21 images, seed 1: {np.abs(length).mean():.4f}%")

    print("\nTable S8a. Reference area (ft2) and signed area error (%) by annotator, seed 1")
    for i, s in enumerate(AREA_SYSTEMS):
        print(f"  {s:10s} {reference_area(ref, k, s):9.2f}   " + "  ".join(f"{v:+6.2f}" for v in x[i]))
    all_seeds = {sd: area_errors(meas, ref, k, sd) for sd in SEEDS}
    worst = max(all_seeds, key=lambda sd: np.abs(all_seeds[sd]).max())
    wi, wj = np.unravel_index(np.abs(all_seeds[worst]).argmax(), x.shape)
    worst_seeds = [sd for sd in SEEDS if np.isclose(np.abs(all_seeds[sd]).max(), np.abs(all_seeds[worst]).max())]
    print(f"  mean signed {x.mean():+.4f}%, mean absolute {np.abs(x).mean():.5f}%, largest {np.abs(x).max():.4f}%")
    print(f"  largest over seeds 1-20 (420 image runs): {np.abs(all_seeds[worst]).max():.4f}% "
          f"({AREA_SYSTEMS[wi]}, set {af.SETS[wj]}, seeds {', '.join(map(str, worst_seeds))})")

    kb = short_branch_coefficients(ref)
    xb = area_errors(meas, ref, kb, 1)
    print("\nTable S8b. Short branch of FCU-211-4, seed 1")
    print(f"  14 x 14 in: reference area {reference_area(ref, k, 'FCU-211-4'):.2f} ft2, mean absolute {np.abs(x).mean():.4f}%")
    print(f"  14 x 12 in: reference area {reference_area(ref, kb, 'FCU-211-4'):.2f} ft2, mean absolute {np.abs(xb).mean():.4f}%")

    print("\nTable S8c. Duct sizes from assumed airflows, Q0 = 2000 cfm, FR = 0.1 in. wc per 100 ft")
    for n in sorted({len(ref[s]) for s in AREA_SYSTEMS}):
        sizes = airflow_sizes(n, 2000.0)
        assert sizes == EXPECTED_AIRFLOW_SIZES[n], (n, sizes)
        flows = ", ".join(f"{2000.0 * (n - i) / n:.0f}" for i in range(n))
        print(f"  {n} colours: {flows} cfm -> " + ", ".join(f"{w} x {h}" for w, h in sizes))

    print("\nTable S8d. Area error by sizing scenario (seed 1; last column seeds 1-20)")
    rows = {"Table S8": scenario(meas, ref, k)}
    for q0 in Q0_VALUES:
        rows[f"{q0:.0f} cfm"] = scenario(meas, ref, airflow_coefficients(ref, q0))
    for name, r in rows.items():
        print(f"  {name:10s} signed {r['signed']:+.2f}  absolute {r['absolute']:.2f}  max {r['max_abs']:.2f}  "
              f"max over seeds {r['max_seeds']:.2f}")

    def r2(v):
        return round(float(v), 2)

    assert r2(np.abs(length).mean()) == 1.77
    expected_s8a = {
        "ME1_AHU2": (412.97, -2.50, -3.28, -2.71), "newR01": (425.74, -3.20, -2.84, -2.70),
        "F-111-1": (673.50, -0.16, -0.09, -0.23), "FCU-211-1": (582.43, -1.39, 1.19, 0.63),
        "FCU-211-2": (812.23, 0.26, 0.93, 1.12), "FCU-211-3": (1116.12, 1.09, 1.44, 1.75),
        "FCU-211-4": (572.05, 1.02, 1.43, 0.38),
    }
    for i, s in enumerate(AREA_SYSTEMS):
        assert (r2(reference_area(ref, k, s)), *map(r2, x[i])) == expected_s8a[s], s
    assert (AREA_SYSTEMS[wi], af.SETS[wj], worst_seeds) == ("FCU-211-3", 2, [6, 13])
    assert (r2(reference_area(ref, kb, "FCU-211-4")), round(float(np.abs(xb).mean()), 4)) == (571.36, 1.4451)
    assert round(float(np.abs(x).mean()), 4) == 1.4450
    expected_s8d = {"Table S8": (-0.37, 1.44, 3.28, 17.55), "1000 cfm": (-0.41, 1.48, 3.51, 17.36),
                    "2000 cfm": (-0.43, 1.48, 3.47, 17.34), "4000 cfm": (-0.43, 1.50, 3.58, 17.34)}
    for name, r in rows.items():
        assert (r2(r["signed"]), r2(r["absolute"]), r2(r["max_abs"]), r2(r["max_seeds"])) == expected_s8d[name], name
    print("\nAll values agree with Section 5 and Section S8 of the paper.")


if __name__ == "__main__":
    main()
