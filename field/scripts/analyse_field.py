import csv
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIELD = os.path.join(ROOT, "field")
INCLUDED_SYSTEMS = ["ME1_AHU2", "newR01", "F-110", "F-111-1", "F-111-2",
                    "FCU-211-1", "FCU-211-2", "FCU-211-3", "FCU-211-4"]
SETS = (1, 2, 3)
EXPECTED = dict(systems=9, images=27, colour_values=99, width_pieces=203)


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_reference():
    ref = {}
    for r in read(os.path.join(FIELD, "results", "reference_per_colour.csv")):
        if r["system"] in INCLUDED_SYSTEMS:
            ref.setdefault(r["system"], {})[r["colour"]] = float(r["reference_m"])
    return ref


def load_omitted():
    om = {}
    for r in read(os.path.join(FIELD, "results", "omitted_ducts.csv")):
        om[r["system"], int(r["annotator_set"]), r["colour"]] = float(r["omitted_length_m"])
    return om


def load_measured(path):
    m = {}
    for r in read(path):
        if r["system"] in INCLUDED_SYSTEMS:
            m[r["basis"], int(r["seed"]), r["system"], int(r["annotator_set"]), r["colour"]] = float(r["measured_m"])
    return m


def loa(x):
    x = np.asarray(x, float)
    b = x.mean()
    sd = (x.mean(1).var(ddof=1) + x.var(1, ddof=1).mean() * 2 / 3) ** .5
    return b, b - 1.96 * sd, b + 1.96 * sd


def evaluate(meas, ref, basis, seed, omitted=None):
    err_pct, err_m, totals, ape_all, mape, passed, all_within = [], [], [], [], [], 0, 0
    for s in INCLUDED_SYSTEMS:
        ep, em, tt = [], [], []
        for a in SETS:
            R = dict(ref[s])
            if omitted:
                for c in R:
                    R[c] -= omitted.get((s, a, c), 0.0)
            d = {c: meas[basis, seed, s, a, c] for c in R}
            T, RT = sum(d.values()), sum(R.values())
            ep.append(100 * (T - RT) / RT)
            em.append(T - RT)
            tt.append(T)
            ape = [abs(100 * (d[c] - R[c]) / R[c]) for c in R]
            ape_all += ape
            mape.append(np.mean(ape))
            passed += (np.mean(ape) <= 5) and all(v > 0 for v in d.values())
            all_within += max(ape) <= 5
        err_pct.append(ep)
        err_m.append(em)
        totals.append(tt)
    assert len(err_pct) == EXPECTED["systems"]
    assert len(mape) == EXPECTED["images"]
    assert len(ape_all) == EXPECTED["colour_values"]
    tot = np.array(totals)
    return dict(
        signed=np.mean(err_pct), absolute=np.mean(np.abs(err_pct)), max_abs=np.max(np.abs(err_pct)),
        mape=np.mean(ape_all), images_pass=int(passed), colours_within=int(sum(v <= 5 for v in ape_all)),
        images_all_within=int(all_within), loa_m=loa(err_m), loa_pct=loa(err_pct),
        cv=100 * tot.std(1, ddof=1) / tot.mean(1), err_pct=np.array(err_pct), mape_img=np.array(mape).reshape(9, 3))


def show(title, r):
    print(f"\n{title}")
    print(f"  mean signed error of total     {r['signed']:+.2f}%")
    print(f"  mean absolute error of total   {r['absolute']:.2f}%")
    print(f"  largest absolute error         {r['max_abs']:.2f}%")
    print(f"  per-colour MAPE (99 values)    {r['mape']:.2f}%")
    print(f"  images with MAPE <= 5%         {r['images_pass']} of 27")
    print(f"  colours within 5%              {r['colours_within']} of 99")
    print(f"  images with every colour <= 5% {r['images_all_within']} of 27")
    b, lo, hi = r["loa_m"]
    print(f"  Bland-Altman, m                bias {b:+.3f}, 95% LoA {lo:+.3f} to {hi:+.3f}")
    b, lo, hi = r["loa_pct"]
    print(f"  Bland-Altman, %                bias {b:+.3f}, 95% LoA {lo:+.3f} to {hi:+.3f}")


def spread(values, fmt):
    v = np.asarray(values, float)
    return f"seed 1 {fmt.format(v[0])}, median {fmt.format(np.median(v))}, min {fmt.format(v.min())}, max {fmt.format(v.max())}"


def line_width():
    rows = [r for r in read(os.path.join(FIELD, "line_width", "line_width_pieces.csv")) if r["system"] in INCLUDED_SYSTEMS]
    assert len({r["system"] for r in rows}) == EXPECTED["systems"]
    assert len({r["image"] for r in rows}) == EXPECTED["images"]
    assert len(rows) == EXPECTED["width_pieces"]
    a = np.array([float(r["fwhm_50_px"]) for r in rows])
    b = np.array([float(r["width_20_px"]) for r in rows])
    d = b - a
    e = 1e-6
    print(f"\nLine width, {len(a)} pieces in 27 images of 9 systems")
    print(f"  FWHM median {np.median(a):.2f} px, range {a.min():.2f}-{a.max():.2f}, P5-P95 {np.percentile(a, 5):.2f}-{np.percentile(a, 95):.2f}")
    for label, m in (("< 3.9 px", a < 3.9 - e), ("< 5.0 px", a < 5 - e), ("< 5.2 px", a < 5.2 - e), ("< 6 px", a < 6 - e),
                     ("6 to 8 px", (a >= 6 - e) & (a <= 8 + e)), ("> 8 px", a > 8 + e)):
        print(f"  {label:10s} {m.sum()} ({100 * m.mean():.2f}%)")
    print(f"  width at 20%: median {np.median(b):.2f} px, range {b.min():.2f}-{b.max():.2f}")
    print(f"  width at 20% minus FWHM per piece: median {np.median(d):.2f} px, range {d.min():.2f}-{d.max():.2f}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FIELD, "results", "seeds20_per_colour.csv")
    ref = load_reference()
    assert sorted(ref) == sorted(INCLUDED_SYSTEMS)
    assert len(SETS) * sum(len(v) for v in ref.values()) == EXPECTED["colour_values"]
    meas = load_measured(path)
    seeds = sorted({k[1] for k in meas})
    print(f"Input: {os.path.basename(path)}; seeds {seeds[0]}-{seeds[-1]}")
    print(f"Included systems ({len(ref)}): {', '.join(INCLUDED_SYSTEMS)}")
    print(f"Reference length, sum of per-colour values: {sum(sum(v.values()) for v in ref.values()):.2f} m")

    main_ = evaluate(meas, ref, "number_erased", 1)
    show("Seed 1, number erased (primary)", main_)
    show("Seed 1, before number removal", evaluate(meas, ref, "as_sent", 1))
    show("Seed 1, number erased, omitted ducts excluded (secondary)", evaluate(meas, ref, "number_erased", 1, load_omitted()))

    print("\nPer system, number erased, seed 1")
    print("  system      reference_m  error_pct (sets 1/2/3)        MAPE_pct (sets 1/2/3)    CV_pct")
    for i, s in enumerate(INCLUDED_SYSTEMS):
        e = " / ".join(f"{v:+.2f}" for v in main_["err_pct"][i])
        m = " / ".join(f"{v:.2f}" for v in main_["mape_img"][i])
        print(f"  {s:10s} {sum(ref[s].values()):10.3f}   {e:28s} {m:24s} {main_['cv'][i]:.2f}")
    print(f"  CV between annotators: {main_['cv'].min():.2f}-{main_['cv'].max():.2f}%")

    if len(seeds) > 1:
        R = [evaluate(meas, ref, "number_erased", s) for s in seeds]
        print(f"\nRepeat runs, number erased, seeds {seeds[0]}-{seeds[-1]}")
        print("  per-colour MAPE (%):          ", spread([r["mape"] for r in R], "{:.2f}"))
        print("  mean absolute error (%):      ", spread([r["absolute"] for r in R], "{:.2f}"))
        print("  mean signed error (%):        ", spread([r["signed"] for r in R], "{:+.2f}"))
        print("  largest absolute error (%):   ", spread([r["max_abs"] for r in R], "{:.2f}"))
        print("  images with MAPE <= 5%:       ", spread([r["images_pass"] for r in R], "{:.0f}"))
        print("  lower limit of agreement (%): ", spread([r["loa_pct"][1] for r in R], "{:+.2f}"))
        print("  upper limit of agreement (%): ", spread([r["loa_pct"][2] for r in R], "{:+.2f}"))
        print("  colours within 5%:            ", spread([r["colours_within"] for r in R], "{:.0f}"))
        print("  largest CV of a system (%):   ", spread([r["cv"].max() for r in R], "{:.2f}"))
        n_runs = np.array([[r["mape_img"][i, j] <= 5 for r in R] for i in range(9) for j in range(3)]).sum(1)
        print(f"  images passing in every run: {(n_runs == len(R)).sum()}; in no run: {(n_runs == 0).sum()}; "
              f"in some runs: {((n_runs > 0) & (n_runs < len(R))).sum()} ({', '.join(str(int(v)) for v in n_runs[(n_runs > 0) & (n_runs < len(R))])} of {len(R)})")

    line_width()


if __name__ == "__main__":
    main()
