import collections
import csv
import json
import os
import statistics as st
import sys

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "code"))
from Image_based_measure_function import analyze_single_image

USAGE = "usage: python run_benchmark.py <set folder> <output csv name> [seed or none] [options as JSON]"
if len(sys.argv) < 3:
    sys.exit(USAGE)
OUT = sys.argv[1]
RES = sys.argv[2]
SEED = None if len(sys.argv) < 4 or sys.argv[3].lower() == "none" else int(sys.argv[3])
KW = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}

gt = list(csv.DictReader(open(os.path.join(OUT, "ground_truth.csv"), encoding="utf-8")))
by = collections.defaultdict(list)
for r in gt:
    by[r["image"]].append(r)
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
rows = []
per_img = []
for img, trs in by.items():
    ref = float(trs[0]["ref_length_m"])
    if SEED is not None:
        cv2.setRNGSeed(SEED)
    try:
        res = analyze_single_image(os.path.join(OUT, "images", img), ref, return_json=False, **KW)
        cl = res["clusters"]
        err = ""
    except Exception as e:
        cl = []
        err = str(e)
    meas = collections.defaultdict(float)
    ncl = collections.Counter()
    for c in cl:
        rgb = hx(c["dominant_hex"])
        best = min(trs, key=lambda t: sum((a - b) ** 2 for a, b in zip(rgb, hx(t["hex"]))))
        meas[best["color"]] += c["sum_length_m"]
        ncl[best["color"]] += 1
    for t in trs:
        tl = float(t["true_length_m"])
        m = meas.get(t["color"], 0.0)
        rows.append(dict(image=img, group=t["group"], param=t["param"], color=t["color"], true_length_m=tl,
                         measured_length_m=round(m, 4), error_pct=round(100 * (m - tl) / tl, 2),
                         n_clusters_for_colour=ncl.get(t["color"], 0),
                         m_per_px=res["m_per_px"] if not err else "", k_used=res["k"] if not err else "", error=err))
    per_img.append((img, len(trs), len(cl)))
with open(os.path.join(OUT, RES), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
g = collections.defaultdict(list)
for r in rows:
    g[r["group"], r["param"]].append(r)
print("group,param,n,mean_err%,MAPE%,min%,max%,true_colours,clusters_found")
pi = {i: (a, b) for i, a, b in per_img}
for (gr, p), rs in sorted(g.items(), key=lambda x: (x[0][0], float(x[0][1]))):
    e = [r["error_pct"] for r in rs]
    img = rs[0]["image"]
    print(f"{gr},{p},{len(e)},{st.mean(e):.1f},{st.mean(map(abs, e)):.1f},{min(e):.1f},{max(e):.1f},{pi[img][0]},{pi[img][1]}")
