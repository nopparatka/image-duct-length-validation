import colorsys
import csv
import os
import sys
import cv2
import numpy as np
from scipy.ndimage import map_coordinates
from skimage.morphology import skeletonize
SYSTEMS = ['ME1_AHU2', 'newR01', 'F-110', 'F-111-1', 'F-111-2', 'FCU-211-1', 'FCU-211-2', 'FCU-211-3', 'FCU-211-4']
COLOURS = {'red': (245, 10, 10), 'green': (10, 165, 15), 'blue': (15, 10, 225), 'magenta': (240, 10, 185), 'yellow': (230, 200, 10), 'cyan': (10, 205, 215)}
FOUR = ['red', 'green', 'blue', 'magenta']
STEP = 0.05
HALF_WINDOW = 15
NEIGHBOURS = ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))

def run_length(inside, centre):
    r = s = centre
    while r < len(inside) - 1 and inside[r + 1]:
        r += 1
    while s > 0 and inside[s - 1]:
        s -= 1
    return (r - s) * STEP

def colour_strength(img, name):
    f = img.astype(float)
    chroma = f.max(2) - f.min(2)
    h = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 0].astype(int)
    dh = np.abs(h - colorsys.rgb_to_hsv(*[v / 255 for v in COLOURS[name]])[0] * 180)
    near = (np.minimum(dh, 180 - dh) < 10) & (chroma > 25)
    if near.sum() < 200:
        return None
    return np.where(near, chroma / np.percentile(chroma[near], 90), 0)

def pieces(strength):
    sk = skeletonize(strength >= 0.5)
    z = np.pad(sk, 1).astype(int)
    ring = [z[1 + dy:z.shape[0] - 1 + dy, 1 + dx:z.shape[1] - 1 + dx] for dy, dx in NEIGHBOURS]
    crossings = sum(((ring[q] == 0) & (ring[(q + 1) % 8] == 1) for q in range(8)))
    junction = cv2.dilate((sk & (crossings >= 3)).astype(np.uint8), np.ones((15, 15))) > 0
    n, lab = cv2.connectedComponents((sk & ~junction).astype(np.uint8), connectivity=8)
    for k in range(1, n):
        y, x = np.nonzero(lab == k)
        if len(y) >= 30:
            yield np.c_[x, y].astype(float)

def piece_width(strength, pts):
    t = np.arange(-HALF_WINDOW, HALF_WINDOW + 0.01, STEP)
    mid = len(t) // 2
    w50, w20 = ([], [])
    for q in pts[::4]:
        near = pts[np.hypot(*(pts - q).T) <= 10]
        if len(near) < 13:
            continue
        m = near.mean(0)
        d = np.linalg.svd(near - m)[2][0]
        v = map_coordinates(strength, [m[1] + t * d[0], m[0] - t * d[1]], order=1)
        if v[mid] < 0.5:
            continue
        w50.append(run_length(v >= 0.5, mid))
        w20.append(run_length(v >= 0.2, mid))
    return (np.median(w50), np.median(w20), len(w50)) if len(w50) >= 4 else None

def main(package, out):
    rows, per_image = ([], [])
    for system in SYSTEMS:
        for s in (1, 2, 3):
            name = f'{system}_set{s}.png'
            img = cv2.imread(os.path.join(package, 'images_number_erased', name))
            assert img is not None and img.shape[1] == 2000, name
            own = []
            for colour in COLOURS if system == 'newR01' else FOUR:
                strength = colour_strength(img, colour)
                if strength is None:
                    continue
                i = 0
                for pts in pieces(strength):
                    w = piece_width(strength, pts)
                    if w is None:
                        continue
                    i += 1
                    lo, hi = (pts.min(0).astype(int), pts.max(0).astype(int))
                    own.append(dict(image=name, system=system, annotator_set=s, colour=colour, piece=i, fwhm_50_px=round(float(w[0]), 3), width_20_px=round(float(w[1]), 3), centreline_px=len(pts), profiles=w[2], x_min=lo[0], y_min=lo[1], x_max=hi[0], y_max=hi[1]))
            w = [r['fwhm_50_px'] for r in own]
            per_image.append(dict(image=name, pieces=len(own), fwhm_50_median_px=round(float(np.median(w)), 3), fwhm_50_min_px=min(w), fwhm_50_max_px=max(w), width_20_median_px=round(float(np.median([r['width_20_px'] for r in own])), 3)))
            rows += own
    for fn, data in (('line_width_pieces.csv', rows), ('line_width_per_image.csv', per_image)):
        with open(os.path.join(out, fn), 'w', newline='', encoding='utf-8') as f:
            c = csv.DictWriter(f, fieldnames=list(data[0]))
            c.writeheader()
            c.writerows(data)
    a = np.array([r['fwhm_50_px'] for r in rows])
    b = np.array([r['width_20_px'] for r in rows])
    print(f"{len(per_image)} images, {len({r['system'] for r in rows})} systems, {len(a)} pieces")
    print(f'50%: median {np.median(a):.2f}, min {a.min():.2f}, max {a.max():.2f}, P5 {np.percentile(a, 5):.2f}, P95 {np.percentile(a, 95):.2f} px')
    print(f'20%: median {np.median(b):.2f}, min {b.min():.2f}, max {b.max():.2f} px')
    e = 1e-06
    for label, m in (('< 3.9', a < 3.9 - e), ('< 5.0', a < 5 - e), ('< 5.2', a < 5.2 - e), ('< 6', a < 6 - e), ('6 to 8', (a >= 6 - e) & (a <= 8 + e)), ('> 8', a > 8 + e)):
        print(f'{label} px: {m.sum()} ({100 * m.mean():.1f}%)')
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
