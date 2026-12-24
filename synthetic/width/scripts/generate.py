import csv, itertools, math, os, random, sys
import cv2
import numpy as np
OUT = sys.argv[1]
IMG = os.path.join(OUT, 'images')
os.makedirs(IMG, exist_ok=True)
W0, H0, REF_PX0, REF_M = (2000, 1400, 400, 10.0)
PAL6 = [('red', '#E61700'), ('green', '#00A629'), ('blue', '#0B0BE6'), ('magenta', '#E600B8'), ('yellow', '#E6CF00'), ('cyan', '#00D2D9')]
WIDTHS = (3.2, 3.5, 4.0, 4.5, 5.0, 5.2)

def bgr(h):
    return (int(h[5:7], 16), int(h[3:5], 16), int(h[1:3], 16))

def net_layout(cols, seed):
    rnd = random.Random(seed)
    segs = []
    y0 = 600
    xs = [150 + i * 240 for i in range(8)]
    cyc = itertools.count()
    nxt = lambda: cols[next(cyc) % len(cols)]
    for i in range(7):
        c = nxt()
        segs.append((c[0], c[1], [(xs[i], y0), (xs[i + 1], y0)]))
    for i in range(1, 7):
        c = nxt()
        up = rnd.choice([-1, 1])
        L = rnd.randint(220, 420)
        diag = rnd.random() < 0.5
        end = (xs[i] + (L * 0.7 if diag else 0), y0 + up * (L * 0.7 if diag else L))
        segs.append((c[0], c[1], [(xs[i], y0), end]))
        if rnd.random() < 0.7:
            c2 = nxt()
            segs.append((c2[0], c2[1], [(end[0] - 90, end[1]), (end[0] + 90, end[1])]))
    return segs

def draw(img, a, b, colour, w):
    m = int(w) + 3
    x0, x1 = (max(0, int(min(a[0], b[0])) - m), min(img.shape[1], int(max(a[0], b[0])) + m + 1))
    y0, y1 = (max(0, int(min(a[1], b[1])) - m), min(img.shape[0], int(max(a[1], b[1])) + m + 1))
    y, x = np.mgrid[y0:y1, x0:x1].astype(float)
    dx, dy = (b[0] - a[0], b[1] - a[1])
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    d = np.hypot(x - a[0] - t * dx, y - a[1] - t * dy)
    k = np.clip(w / 2 - d + 0.5, 0, 1)[..., None]
    r = img[y0:y1, x0:x1]
    img[y0:y1, x0:x1] = np.round(r * (1 - k) + k * np.array(colour, float)).astype(np.uint8)
rows = []
for s in (1.0, 0.5):
    W, H = (int(W0 * s), int(H0 * s))
    mpp = REF_M / (REF_PX0 * s)
    for w in WIDTHS:
        for seed in (1, 2):
            segs = net_layout(PAL6, 700 + seed)
            for pos, off in (('A', 0.0), ('B', 0.5)):
                img = np.full((H, W, 3), 255, np.uint8)
                P = lambda p: (p[0] * s + off, p[1] * s + off)
                for _, hx, pts in segs:
                    for p, q in zip(pts[:-1], pts[1:]):
                        draw(img, P(p), P(q), bgr(hx), w)
                R = lambda p: (int(round(p[0] * s * 16)), int(round(p[1] * s * 16)))
                x2 = W0 - 80
                cv2.line(img, R((x2 - REF_PX0, H0 - 70)), R((x2, H0 - 70)), (0, 0, 0), max(3, int(round(6 * s))), cv2.LINE_AA, 4)
                fn = f'W_w{W}_t{w:.1f}_s{seed}_{pos}.png'.replace('.', 'p', 1)
                cv2.imwrite(os.path.join(IMG, fn), img)
                tot = {}
                for n, hx, pts in segs:
                    tot[n, hx] = tot.get((n, hx), 0) + sum((math.dist(p, q) for p, q in zip(pts[:-1], pts[1:]))) * s
                rows += [dict(image=fn, img_w=W, target_width_px=w, layout=seed, position=pos, color=n, hex=hx, true_length_m=round(L * mpp, 4), ref_length_m=REF_M) for (n, hx), L in tot.items()]
with open(os.path.join(OUT, 'ground_truth.csv'), 'w', newline='', encoding='utf-8') as f:
    c = csv.DictWriter(f, fieldnames=list(rows[0]))
    c.writeheader()
    c.writerows(rows)
print(len({r['image'] for r in rows}), 'images', len(rows), 'rows')
