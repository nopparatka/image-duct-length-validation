import colorsys
import csv
import os
import sys

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "code"))
import Image_based_measure_function as M

FIELD = os.path.join(ROOT, "field")
REF_BAR_M = 5.0
NOMINAL = {"red": (245, 10, 10), "green": (10, 165, 15), "blue": (15, 10, 225),
           "magenta": (240, 10, 185), "yellow": (230, 200, 10), "cyan": (10, 205, 215)}
BASES = ("number_erased", "as_sent")


def hue(rgb):
    return colorsys.rgb_to_hsv(*[v / 255 for v in rgb])[0]


def measure(img, colours, seed):
    cv2.setRNGSeed(seed)
    res = M.analyze_single_image(img, REF_BAR_M, return_json=False)
    out = dict.fromkeys(colours, 0.0)
    for q in res["clusters"]:
        h = q["dominant_hex"].lstrip("#")
        x = hue([int(h[i:i + 2], 16) for i in (0, 2, 4)])
        c = min(colours, key=lambda c: abs((hue(NOMINAL[c]) - x + .5) % 1 - .5))
        out[c] += q["sum_length_m"]
    return out


def parse_seeds(text):
    if "-" in text:
        a, b = text.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(s) for s in text.split(",")]


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: python measure_field.py <seeds, e.g. 1 or 1-20> <output csv>")
    seeds = parse_seeds(sys.argv[1])
    cv2.setNumThreads(1)
    ref = {}
    with open(os.path.join(FIELD, "results", "reference_per_colour.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ref.setdefault(r["system"], []).append(r["colour"])
    rows = []
    for system, colours in ref.items():
        for s in (1, 2, 3):
            for basis in BASES:
                img = cv2.imread(os.path.join(FIELD, "images_" + basis, f"{system}_set{s}.png"))
                for seed in seeds:
                    d = measure(img, colours, seed)
                    rows += [dict(system=system, annotator_set=s, basis=basis, seed=seed, colour=c,
                                  measured_m=round(d[c], 4)) for c in colours]
        print(system, "done", flush=True)
    with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
