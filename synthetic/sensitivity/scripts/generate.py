import cv2, numpy as np, csv, math, random, sys, os, itertools, colorsys
OUT = sys.argv[1]
IMG = os.path.join(OUT, 'images')
os.makedirs(IMG, exist_ok=True)
W0, H0 = (2000, 1400)
REF_PX0 = 400
REF_M = 10.0
PAL6 = [('red', '#E61700'), ('green', '#00A629'), ('blue', '#0B0BE6'), ('magenta', '#E600B8'), ('yellow', '#E6CF00'), ('cyan', '#00D2D9')]
bgr = lambda h: (int(h[5:7], 16), int(h[3:5], 16), int(h[1:3], 16))
rows = []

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

def save(name, segs, group, param, th, s=1.0, extra=None):
    W, H = (int(W0 * s), int(H0 * s))
    ref_px = REF_PX0 * s
    mpp = REF_M / ref_px
    img = np.full((H, W, 3), 255, np.uint8)
    SH = 4
    f = 1 << SH
    P = lambda p: (int(round(p[0] * s * f)), int(round(p[1] * s * f)))
    for _, hx, pts in segs:
        for i in range(len(pts) - 1):
            cv2.line(img, P(pts[i]), P(pts[i + 1]), bgr(hx), th, cv2.LINE_AA, SH)
    x2 = W0 - 80
    cv2.line(img, P((x2 - REF_PX0, H0 - 70)), P((x2, H0 - 70)), (0, 0, 0), max(3, int(round(6 * s))), cv2.LINE_AA, SH)
    fn = name + '.png'
    cv2.imwrite(os.path.join(IMG, fn), img)
    tot = {}
    cnt = {}
    for n, hx, pts in segs:
        tot[n, hx] = tot.get((n, hx), 0) + sum((math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))) * s
        cnt[n, hx] = cnt.get((n, hx), 0) + len(pts) - 1
    for (n, hx), L in tot.items():
        r = dict(image=fn, group=group, param=param, color=n, hex=hx, true_length_m=round(L * mpp, 4), ref_length_m=REF_M, ref_px_true=ref_px, img_w=W, img_h=H, line_px=th, line_ratio_pct=round(100 * th / W, 3), n_segments=cnt[n, hx])
        r.update(extra or {})
        rows.append(r)
for s, ths in ((1.0, [2, 3, 4, 6, 8, 12, 16, 20, 30]), (0.5, [1, 2, 3, 4, 6, 8, 10, 15])):
    for th in ths:
        for seed in (1, 2):
            save(f'T_w{int(W0 * s)}_th{th:02d}_s{seed}', net_layout(PAL6, 700 + seed), f'T_thickness_w{int(W0 * s)}', th, th, s)

def hue_cols(n, gap, base):
    out = []
    for i in range(n):
        h = (base + i * gap) % 360
        r, g, b = colorsys.hsv_to_rgb(h / 360, 1.0, 0.9)
        out.append((f'h{h:05.1f}', '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))))
    return out
BASES = {1: 10.0, 2: 130.0, 3: 250.0}
for n in (2, 4, 6):
    for gap in (4, 6, 8, 10, 12, 15, 20, 25):
        for seed in (1, 2, 3):
            save(f'H_n{n}_gap{gap:02d}_s{seed}', net_layout(hue_cols(n, gap, BASES[seed]), 800 + seed), f'H_huegap_n{n}', gap, 10, extra=dict(hue_gap_deg=gap, n_colours=n, base_hue=BASES[seed]))

def par_layout(pair, factor, th=10):
    d = th * (1 + factor)
    segs = []
    (n1, h1), (n2, h2) = pair
    segs.append((n1, h1, [(200, 300), (1200, 300)]))
    segs.append((n2, h2, [(200, 300 + d), (1200, 300 + d)]))
    segs.append((n1, h1, [(1500, 150), (1500, 900)]))
    segs.append((n2, h2, [(1500 + d, 150), (1500 + d, 900)]))
    k = d / math.sqrt(2)
    segs.append((n1, h1, [(250, 1150), (850, 550)]))
    segs.append((n2, h2, [(250 + k, 1150 + k), (850 + k, 550 + k)]))
    return segs
for kind, pair in (('diff', (PAL6[0], PAL6[2])), ('same', (PAL6[0], PAL6[0]))):
    for fac in (0, 0.5, 1, 2, 3):
        save(f"P_{kind}_gap{str(fac).replace('.', 'p')}", par_layout(pair, fac), f'P_parallel_{kind}', fac, 10, extra=dict(gap_factor=fac))
for n in (9, 10):
    for gap in (6, 8, 10, 12, 15, 20, 25, 30, 36):
        for seed in (1, 2, 3):
            save(f'H_n{n:02d}_gap{gap:02d}_s{seed}', net_layout(hue_cols(n, gap, BASES[seed]), 900 + seed), f'H_huegap_n{n}', gap, 10, extra=dict(hue_gap_deg=gap, n_colours=n, base_hue=BASES[seed]))

def hsvhex(h, s_, v):
    r, g, b = colorsys.hsv_to_rgb(h / 360, s_, v)
    return '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))
for nother in (0, 4, 8):
    for v2 in (0.75, 0.6, 0.45):
        for seed, base in ((1, 30.0), (2, 210.0)):
            cols = [('bright', hsvhex(base, 1, 0.9)), ('dark', hsvhex(base, 1, v2))] + [(f'o{i}', hsvhex((base + 60 + i * 30) % 360, 1, 0.9)) for i in range(nother)]
            save(f'V_n{2 + nother:02d}_v{int(v2 * 100)}_s{seed}', net_layout(cols, 950 + seed), f'V_brightness_n{2 + nother}', v2, 10, extra=dict(n_colours=2 + nother, base_hue=base))
keys = []
for r in rows:
    for k in r:
        if k not in keys:
            keys.append(k)
with open(os.path.join(OUT, 'ground_truth.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=keys)
    w.writeheader()
    w.writerows(rows)
print(len(set((r['image'] for r in rows))), 'images,', len(rows), 'rows')
