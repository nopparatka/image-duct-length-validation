import csv
import os

import cv2
import numpy as np
from skimage.morphology import skeletonize

import analyse_field as af


def main():
    total = {}
    for r in af.read(os.path.join(af.FIELD, "baseline_2x2", "per_colour_runs.csv")):
        if r["seed"] == "1":
            k = (r["system"], int(r["annotator_set"]), r["config"])
            total[k] = total.get(k, 0.0) + float(r["measured_m"])
    rows = []
    for s in af.INCLUDED_SYSTEMS:
        for a in af.SETS:
            img = cv2.imread(os.path.join(af.FIELD, "images_number_erased", f"{s}_set{a}.png"))
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            mask = ((hsv[..., 1] > 60) & (hsv[..., 2] > 40)).astype(np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            cv2.setRNGSeed(1)
            seg = cv2.HoughLinesP(skeletonize(mask > 0).astype(np.uint8) * 255, 1, np.pi / 360, 25,
                                  minLineLength=25, maxLineGap=3).reshape(-1, 4).astype(float)
            d = np.abs(seg[:, 2:] - seg[:, :2])
            length, angle = np.hypot(d[:, 0], d[:, 1]), np.degrees(np.arctan2(d[:, 1], d[:, 0]))
            off = np.minimum(angle, 90 - angle)
            rows.append(dict(system=s, annotator_set=a, oblique_share_pct=round(100 * length[off > 5].sum() / length.sum(), 1),
                             pixel_count_vs_geometric_total_pct=round(100 * (total[s, a, "C"] / total[s, a, "D"] - 1), 2)))
            print(rows[-1])
    with open(os.path.join(af.FIELD, "baseline_2x2", "oblique_share.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
