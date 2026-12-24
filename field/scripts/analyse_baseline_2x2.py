import csv
import os

import numpy as np

import analyse_field as af

OUT = os.path.join(af.FIELD, "baseline_2x2")
CONFIGS = "ABCD"
SEEDS = range(1, 21)
CONTRASTS = [("geometry, long side", "B", "A"), ("geometry, long minus short side", "D", "C"),
             ("scale, pixel count", "C", "A"), ("scale, geometric length", "D", "B")]
TOL = 0.005


def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def describe(d):
    d = np.asarray(d).ravel()
    return dict(median=np.median(d), minimum=d.min(), maximum=d.max(), mean=d.mean(),
                better=int((d < -TOL).sum()), unchanged=int((abs(d) <= TOL).sum()), worse=int((d > TOL).sum()))


def main():
    ref = af.load_reference()
    runs = af.read(os.path.join(OUT, "per_colour_runs.csv"))
    assert len(runs) == 4 * 20 * 99
    bad = [r for r in runs if r["status"] != "ok"]
    print(f"Rows {len(runs)}; failed or lost {len(bad)}")
    for r in bad:
        print("  ", r["config"], r["image"], "seed", r["seed"], r["colour"], r["status"])
    meas = {c: {} for c in CONFIGS}
    scale = {}
    for r in runs:
        key = (r["system"], int(r["annotator_set"]))
        meas[r["config"]]["number_erased", int(r["seed"]), *key, r["colour"]] = float(r["measured_m"])
        scale[r["config"], *key] = float(r["m_per_px"] or "nan")

    stored = af.load_measured(os.path.join(af.FIELD, "results", "seeds20_per_colour.csv"))
    diff = [abs(round(v, 4) - stored[k]) for k, v in meas["D"].items()]
    print(f"Configuration D against the stored results: {len(diff)} values, largest difference {max(diff):.4f} m")
    assert max(diff) < 1e-9

    res = {(c, s): af.evaluate(meas[c], ref, "number_erased", s) for c in CONFIGS for s in SEEDS}
    summary = []
    print("\nConfiguration: seed 1 [minimum to maximum over seeds 1-20]")
    for c in CONFIGS:
        row = dict(config=c)
        for name, k in (("mape_pct", "mape"), ("signed_total_error_pct", "signed"), ("mean_abs_total_error_pct", "absolute"),
                        ("max_abs_total_error_pct", "max_abs"), ("images_pass_of_27", "images_pass"),
                        ("colours_within_5pct_of_99", "colours_within"), ("images_all_colours_within_5pct", "images_all_within")):
            v = [res[c, s][k] for s in SEEDS]
            row |= {name + "_seed1": round(float(v[0]), 4), name + "_median": round(float(np.median(v)), 4),
                    name + "_min": round(float(min(v)), 4), name + "_max": round(float(max(v)), 4)}
            print(f"  {c} {name:32s} {v[0]:8.3f}  median {np.median(v):8.3f}  [{min(v):.3f} to {max(v):.3f}]")
        summary.append(row)
    write("summary_by_configuration.csv", summary)

    y = {("image MAPE", c, s): res[c, s]["mape_img"] for c in CONFIGS for s in SEEDS}
    y |= {("absolute total error", c, s): abs(res[c, s]["err_pct"]) for c in CONFIGS for s in SEEDS}
    write("per_image.csv", [dict(config=c, system=n, annotator_set=a + 1, seed=s,
                                 total_error_pct=round(float(res[c, s]["err_pct"][i, a]), 4),
                                 mape_colour_pct=round(float(res[c, s]["mape_img"][i, a]), 4),
                                 m_per_px=scale[c, n, a + 1])
                            for c in CONFIGS for i, n in enumerate(af.INCLUDED_SYSTEMS) for a in range(3) for s in SEEDS])
    out, by_system = [], []
    print("\nPaired differences per image, percentage points (negative favors the second method)")
    for outcome in ("image MAPE", "absolute total error"):
        def contrast(name, s):
            for n, hi, lo in CONTRASTS:
                if n == name:
                    return y[outcome, hi, s] - y[outcome, lo, s]
            return (y[outcome, "D", s] - y[outcome, "C", s]) - (y[outcome, "B", s] - y[outcome, "A", s])
        for name, label in [(n, f"{h}-{l}") for n, h, l in CONTRASTS] + [("interaction", "(D-C)-(B-A)")]:
            d = describe(contrast(name, 1))
            med = [np.median(contrast(name, s)) for s in SEEDS]
            mean = [contrast(name, s).mean() for s in SEEDS]
            if name == "interaction":
                d["better"] = d["unchanged"] = d["worse"] = ""
            out.append(dict(outcome=outcome, contrast=label, meaning=name,
                            **{k + "_seed1": (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()},
                            median_over_seeds_min=round(float(min(med)), 4), median_over_seeds_max=round(float(max(med)), 4),
                            mean_over_seeds_min=round(float(min(mean)), 4), mean_over_seeds_max=round(float(max(mean)), 4)))
            print(f"  {outcome:21s} {label:12s} median {d['median']:+.3f} mean {d['mean']:+.3f} range {d['minimum']:+.3f} to {d['maximum']:+.3f}  "
                  f"better/unchanged/worse {d['better']}/{d['unchanged']}/{d['worse']}  medians over seeds {min(med):+.3f} to {max(med):+.3f}")
            for n, v in zip(af.INCLUDED_SYSTEMS, contrast(name, 1)):
                by_system.append(dict(outcome=outcome, contrast=label, system=n, set1=round(float(v[0]), 4), set2=round(float(v[1]), 4),
                                      set3=round(float(v[2]), 4), mean=round(float(v.mean()), 4)))
    write("paired_differences.csv", out)
    write("paired_differences_by_system.csv", by_system)

    print("\nPer system, seed 1: mean image MAPE / mean signed total error (%)")
    for i, n in enumerate(af.INCLUDED_SYSTEMS):
        print(f"  {n:10s} " + "   ".join(f"{c} {res[c, 1]['mape_img'][i].mean():5.2f} / {res[c, 1]['err_pct'][i].mean():+6.2f}" for c in CONFIGS))
    q = [100 * (scale["C", s, a] / scale["A", s, a] - 1) for s in af.INCLUDED_SYSTEMS for a in (1, 2, 3)]
    print(f"Scale (m per px) with long minus short side is larger by {min(q):.2f} to {max(q):.2f}%, median {np.median(q):.2f}%")

    assert not bad
    expected = {"A": (3.77, 3.77, 3.97, 18, 75), "B": (2.71, 2.69, 3.00, 23, 88),
                "C": (3.56, 3.53, 3.75, 20, 77), "D": (2.51, 2.47, 2.78, 24, 88)}
    for c, (m1, lo, hi, passed, within) in expected.items():
        v = [res[c, s]["mape"] for s in SEEDS]
        assert (round(v[0], 2), round(min(v), 2), round(max(v), 2)) == (m1, lo, hi), (c, v[0], min(v), max(v))
        assert (res[c, 1]["images_pass"], res[c, 1]["colours_within"]) == (passed, within), c
    print("\nHeadline values agree with the post hoc comparison reported in the paper.")


if __name__ == "__main__":
    main()
