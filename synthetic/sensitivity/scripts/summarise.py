import collections
import csv
import os
import sys

import numpy as np

D = sys.argv[1]
results = sys.argv[2] if len(sys.argv) > 2 else "results_v1.3.0.csv"
output = sys.argv[3] if len(sys.argv) > 3 else "summary_v1.3.0.csv"
gt = {(r["image"], r["color"]): r for r in csv.DictReader(open(os.path.join(D, "ground_truth.csv"), encoding="utf-8"))}
G = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(D, results), encoding="utf-8")):
    G[r["group"], float(r["param"])].append(r)
out = []
for (g, p), rs in sorted(G.items()):
    t = gt[rs[0]["image"], rs[0]["color"]]
    e = np.array([float(r["error_pct"]) for r in rs])
    out.append(dict(group=g, param=p, n_images=len({r["image"] for r in rs}), n_rows=len(rs), img_w=int(t["img_w"]),
                    line_px=int(t["line_px"]), line_ratio_pct=float(t["line_ratio_pct"]),
                    mean_err_pct=round(float(e.mean()), 3), mape_pct=round(float(np.abs(e).mean()), 3),
                    max_abs_err_pct=round(float(np.abs(e).max()), 2), share_within_5pct=round(float((np.abs(e) <= 5).mean()), 3),
                    colours_lost=sum(int(r["n_clusters_for_colour"]) == 0 for r in rs)))
with open(os.path.join(D, output), "w", newline="", encoding="utf-8") as f:
    c = csv.DictWriter(f, fieldnames=list(out[0]))
    c.writeheader()
    c.writerows(out)
print(len(out), "conditions")
