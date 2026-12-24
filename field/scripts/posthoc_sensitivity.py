import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyse_field as af

SEEDS20 = os.path.join(af.FIELD, "results", "seeds20_per_colour.csv")
TWO_SIZE_SYSTEMS = ("F-110", "F-111-2")
BASIS = "number_erased"


def image_values(meas, ref, systems, seed=1):
    out = []
    for s in systems:
        for a in af.SETS:
            d = {c: meas[BASIS, seed, s, a, c] for c in ref[s]}
            T, RT = sum(d.values()), sum(ref[s].values())
            ape = [abs(100 * (d[c] - ref[s][c]) / ref[s][c]) for c in ref[s]]
            out.append(dict(system=s, set=a, ape=ape, mape=float(np.mean(ape)),
                            passed=np.mean(ape) <= 5 and all(v > 0 for v in d.values()),
                            err_pct=100 * (T - RT) / RT, err_m=T - RT))
    return out


def summary(images):
    ape = [v for im in images for v in im["ape"]]
    return dict(images=len(images), values=len(ape), mape=float(np.mean(ape)),
                passed=sum(im["passed"] for im in images),
                all_within=sum(max(im["ape"]) <= 5 for im in images),
                colours_outside=sum(v > 5 for v in ape),
                equal_weight=float(np.mean([im["mape"] for im in images])))


def main():
    ref = af.load_reference()
    meas = af.load_measured(SEEDS20)
    nine = image_values(meas, ref, af.INCLUDED_SYSTEMS)
    seven_systems = [s for s in af.INCLUDED_SYSTEMS if s not in TWO_SIZE_SYSTEMS]
    seven = image_values(meas, ref, seven_systems)
    p, q = summary(nine), summary(seven)

    print("Post hoc sensitivity analyses, number erased, seed 1 (Section S12)")
    print("\nTable S11. With and without the two systems in which one colour covered two duct sizes")
    print(f"  {'measure':34s} {'nine systems':>14s} {'seven systems':>14s}")
    print(f"  {'images':34s} {p['images']:>14d} {q['images']:>14d}")
    print(f"  {'per-colour lengths':34s} {p['values']:>14d} {q['values']:>14d}")
    print(f"  {'per-colour MAPE (%)':34s} {p['mape']:>14.2f} {q['mape']:>14.2f}")
    print(f"  {'images with MAPE <= 5%':34s} {p['passed']:>14d} {q['passed']:>14d}")
    print(f"  {'images with every colour within 5%':34s} {p['all_within']:>14d} {q['all_within']:>14d}")

    print(f"\nWeighting: equal weight per image {p['equal_weight']:.2f}% against {p['mape']:.2f}% per colour")
    print(f"Colours more than 5% off: {p['colours_outside']} of {p['values']}")

    rows = [im for im in nine if im["passed"] and max(im["ape"]) > 5]
    print(f"\nTable S12. Images that met the criterion while one colour was more than 5% off "
          f"({len(rows)} of {p['passed']})")
    print("  system      set  image MAPE  largest colour error  error of total")
    for im in rows:
        print(f"  {im['system']:10s} {im['set']:4d} {im['mape']:10.2f}% {max(im['ape']):20.2f}% {im['err_pct']:+14.2f}%")

    err_m = np.array([im["err_m"] for im in nine]).reshape(9, 3)
    err_pct = np.array([im["err_pct"] for im in nine]).reshape(9, 3)
    print("\nImages outside the 95% limits of agreement")
    outside = {}
    for unit, x in (("m", err_m), ("%", err_pct)):
        _, lo, hi = af.loa(x)
        out = [(im["system"], im["set"], v) for im, v in zip(nine, x.ravel()) if v < lo or v > hi]
        outside[unit] = out
        text = "; ".join(f"{s} set {a}: {v:+.3f} {unit}" for s, a, v in out) or "none"
        print(f"  {unit}: limits {lo:+.3f} to {hi:+.3f}; outside: {text}")

    spans = {}
    for s in af.INCLUDED_SYSTEMS:
        for a in af.SETS:
            e = []
            for seed in range(1, 21):
                d = [meas[BASIS, seed, s, a, c] for c in ref[s]]
                e.append(100 * (sum(d) - sum(ref[s].values())) / sum(ref[s].values()))
            spans[s, a] = max(e) - min(e)
    worst = max(spans, key=spans.get)
    others = max(v for k, v in spans.items() if k != worst)
    print(f"\nSpan of the total-length error over seeds 1 to 20: {worst[0]} set {worst[1]} "
          f"{spans[worst]:.1f} percentage points; other 26 images at most {others:.1f}")

    assert (p["images"], p["values"], q["images"], q["values"]) == (27, 99, 21, 78)
    assert (round(p["mape"], 2), round(q["mape"], 2)) == (2.51, 2.91)
    assert (p["passed"], q["passed"], p["all_within"], q["all_within"]) == (24, 18, 17, 11)
    assert round(p["equal_weight"], 2) == 2.28
    assert p["colours_outside"] == 11
    expected_s12 = [
        ("ME1_AHU2", 1, 2.43, 8.07, -3.15), ("ME1_AHU2", 2, 4.62, 8.83, -3.74),
        ("ME1_AHU2", 3, 3.17, 8.17, -3.28), ("FCU-211-3", 1, 2.94, 6.19, 0.88),
        ("FCU-211-3", 2, 2.45, 5.35, 1.28), ("FCU-211-3", 3, 3.78, 10.18, 1.73),
        ("FCU-211-4", 2, 2.86, 5.28, 1.67),
    ]
    got = [(im["system"], im["set"], round(im["mape"], 2), round(max(im["ape"]), 2), round(im["err_pct"], 2))
           for im in rows]
    assert got == expected_s12, got
    assert outside["m"] == []
    assert [(s, a, round(v, 2)) for s, a, v in outside["%"]] == [("newR01", 1, -5.09)]
    assert worst == ("FCU-211-3", 2) and round(spans[worst], 1) == 16.8 and others <= 0.5
    print("\nAll values agree with Section S12 of the supplement.")


if __name__ == "__main__":
    main()
