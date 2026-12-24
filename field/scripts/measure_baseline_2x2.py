import csv
import multiprocessing as mp
import os
import sys

import cv2

import measure_field as mf

CONFIGS = {"A": ("skeleton_count", "rect"), "B": ("skeleton", "rect"),
           "C": ("skeleton_count", "rect_minus_width"), "D": ("skeleton", "rect_minus_width")}
SEEDS = range(1, 21)


def load_reference():
    ref = {}
    with open(os.path.join(mf.FIELD, "results", "reference_per_colour.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ref.setdefault(r["system"], {})[r["colour"]] = float(r["reference_m"])
    return ref


def run_image(job):
    system, annotator, ref = job
    cv2.setNumThreads(1)
    name = f"{system}_set{annotator}.png"
    img = cv2.imread(os.path.join(mf.FIELD, "images_number_erased", name))
    assert img is not None and img.shape[1] == 2000, name
    rows = []
    for seed in SEEDS:
        for config, (measure, ref_method) in CONFIGS.items():
            got, scale, k, status = dict.fromkeys(ref, 0.0), "", "", "ok"
            try:
                cv2.setRNGSeed(seed)
                res = mf.M.analyze_single_image(img, mf.REF_BAR_M, measure=measure, ref_method=ref_method,
                                                hue_peaks="circular", return_json=False)
                scale, k = repr(res["m_per_px"]), res["k"]
                for q in res["clusters"]:
                    h = q["dominant_hex"].lstrip("#")
                    x = mf.hue([int(h[i:i + 2], 16) for i in (0, 2, 4)])
                    c = min(ref, key=lambda c: abs((mf.hue(mf.NOMINAL[c]) - x + .5) % 1 - .5))
                    got[c] += q["sum_length_m"]
            except Exception as e:
                status = f"failed: {type(e).__name__}: {e}"
            for c, r in ref.items():
                st = "lost" if status == "ok" and got[c] <= 0 else status
                rows.append(dict(config=config, measure=measure, ref_method=ref_method, system=system,
                                 annotator_set=annotator, image=name, seed=seed, colour=c, reference_m=r,
                                 measured_m=repr(float(got[c])), m_per_px=scale, k=k, status=st))
    return rows


def main():
    ref = load_reference()
    jobs = [(s, a, ref[s]) for s in ref for a in (1, 2, 3)]
    rows = []
    with mp.Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 1) as pool:
        for i, r in enumerate(pool.imap(run_image, jobs), 1):
            rows += r
            print(f"{i} of {len(jobs)} images", flush=True)
    rows.sort(key=lambda r: (r["config"]))
    with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
