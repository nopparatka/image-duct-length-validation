import cv2, numpy as np, csv, math, random, sys, os
OUT = sys.argv[1]
IMG = os.path.join(OUT, 'images')
os.makedirs(IMG, exist_ok=True)
random.seed(42)
np.random.seed(42)
W, H = (2000, 1400)
PALETTE = [('red', (40, 40, 220)), ('blue', (230, 110, 20)), ('green', (80, 160, 30)), ('orange', (20, 140, 250)), ('purple', (150, 40, 130)), ('cyan', (220, 200, 20)), ('magenta', (200, 40, 230)), ('yellow', (20, 210, 240)), ('brown', (30, 80, 150)), ('teal', (140, 140, 0)), ('pink', (170, 120, 250)), ('navy', (120, 30, 10))]
rows = []

def ref_line(img, ref_px=400, th=14):
    x2 = W - 80
    x1 = x2 - ref_px
    y = H - 70
    cv2.line(img, (x1, y), (x2, y), (0, 0, 0), th, cv2.LINE_AA)

def save(name, img, group, param, segs, ref_px=400, ref_m=10.0, scale=1.0, jpgq=None):
    m_per_px = ref_m / ref_px
    fn = name + ('.jpg' if jpgq else '.png')
    if scale != 1.0:
        img = cv2.resize(img, (int(W * scale), int(H * scale)), interpolation=cv2.INTER_AREA)
    p = os.path.join(IMG, fn)
    if jpgq:
        cv2.imwrite(p, img, [cv2.IMWRITE_JPEG_QUALITY, jpgq])
    else:
        cv2.imwrite(p, img)
    tot = {}
    for cname, bgr, pts in segs:
        L = sum((math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)))
        tot.setdefault((cname, bgr), 0.0)
        tot[cname, bgr] += L
    for (cname, bgr), L in tot.items():
        rows.append(dict(image=fn, group=group, param=param, color=cname, hex='#%02X%02X%02X' % (bgr[2], bgr[1], bgr[0]), true_length_m=round(L * m_per_px, 4), ref_length_m=ref_m, ref_px_true=ref_px, img_w=img.shape[1], img_h=img.shape[0]))

def blank():
    return np.full((H, W, 3), 255, np.uint8)

def draw(img, segs, th):
    for _, bgr, pts in segs:
        for i in range(len(pts) - 1):
            cv2.line(img, tuple(map(int, pts[i])), tuple(map(int, pts[i + 1])), bgr, th, cv2.LINE_AA)
for a in [0, 15, 30, 45, 60, 75, 90]:
    img = blank()
    segs = []
    r = math.radians(a)
    centres = [(500, 350), (1400, 350), (500, 850), (1400, 850)]
    for (cx, cy), L, c in zip(centres, [550, 450, 350, 250], PALETTE[:4]):
        dx, dy = (L / 2 * math.cos(r), L / 2 * math.sin(r))
        segs.append((c[0], c[1], [(cx - dx, cy - dy), (cx + dx, cy + dy)]))
    draw(img, segs, 12)
    ref_line(img)
    save(f'A_angle_{a:02d}', img, 'A_orientation', a, segs)

def network(ncol=6, seed=0):
    rnd = random.Random(seed)
    segs = []
    y0 = 650
    xs = [200 + i * 250 for i in range(7)]
    cols = PALETTE[:ncol]
    for i in range(6):
        c = cols[i % ncol]
        segs.append((c[0], c[1], [(xs[i], y0), (xs[i + 1], y0)]))
    for i in range(1, 6):
        c = cols[(i + 2) % ncol]
        up = rnd.choice([-1, 1])
        L = rnd.randint(200, 420)
        segs.append((c[0], c[1], [(xs[i], y0), (xs[i], y0 + up * L)]))
        if rnd.random() < 0.6:
            c2 = cols[(i + 4) % ncol]
            e = y0 + up * L
            segs.append((c2[0], c2[1], [(xs[i] - 100, e), (xs[i] + 100, e)]))
    return segs
for th in [4, 8, 12, 20, 30]:
    img = blank()
    segs = network(6, 1)
    draw(img, segs, th)
    ref_line(img, th=max(th, 8))
    save(f'B_thick_{th:02d}', img, 'B_thickness', th, segs)
for s in [1.0, 0.75, 0.5, 0.35, 0.25]:
    img = blank()
    segs = network(6, 2)
    draw(img, segs, 12)
    ref_line(img)
    save(f'C_res_{int(W * s):04d}', img, 'C_resolution', int(W * s), segs, scale=s)
for n in [2, 4, 6, 8, 10]:
    img = blank()
    segs = network(n, 3)
    draw(img, segs, 12)
    ref_line(img)
    save(f'D_ncolor_{n:02d}', img, 'D_n_colors', n, segs)
for sd in range(5):
    img = blank()
    segs = network(6, 10 + sd)
    draw(img, segs, 12)
    ref_line(img)
    save(f'E_network_{sd + 1}', img, 'E_networks', sd + 1, segs)
for rp in [100, 200, 400, 800]:
    img = blank()
    segs = network(6, 4)
    draw(img, segs, 12)
    ref_line(img, ref_px=rp)
    save(f'F_ref_{rp:03d}px', img, 'F_ref_length', rp, segs, ref_px=rp, ref_m=10.0 * rp / 400)
for q in [95, 75, 50, 30]:
    img = blank()
    segs = network(6, 5)
    draw(img, segs, 12)
    ref_line(img)
    save(f'G_jpeg_q{q:02d}', img, 'G_jpeg', q, segs, jpgq=q)
for k, amp in enumerate([2, 5, 10]):
    img = blank()
    base = network(6, 6)
    segs = []
    for cn, bgr, (p, q) in [(a, b, c) for a, b, c in base]:
        n = max(2, int(math.dist(p, q) / 20))
        pts = []
        for t in np.linspace(0, 1, n + 1):
            x = p[0] + (q[0] - p[0]) * t
            y = p[1] + (q[1] - p[1]) * t
            if 0 < t < 1:
                nx, ny = (-(q[1] - p[1]), q[0] - p[0])
                nn = math.hypot(nx, ny)
                o = random.uniform(-amp, amp)
                x += o * nx / nn
                y += o * ny / nn
            pts.append((x, y))
        segs.append((cn, bgr, pts))
    draw(img, segs, 12)
    ref_line(img)
    save(f'H_wobble_{amp:02d}px', img, 'H_handdrawn', amp, segs)
SIM = [[('red', (40, 40, 220)), ('orange_red', (30, 90, 240)), ('orange', (20, 140, 250)), ('yellow', (20, 210, 240))], [('blue', (230, 110, 20)), ('sky', (240, 170, 60)), ('cyan', (220, 200, 20)), ('navy', (120, 30, 10))], [('magenta', (200, 40, 230)), ('pink', (170, 120, 250)), ('purple', (150, 40, 130)), ('red', (40, 40, 220))]]
for k, pal in enumerate(SIM):
    img = blank()
    base = network(4, 7 + k)
    names = {c[0]: i for i, c in enumerate(PALETTE[:4])}
    segs = [(pal[names[a]][0], pal[names[a]][1], c) for a, b, c in base]
    draw(img, segs, 12)
    ref_line(img)
    save(f'I_similar_{k + 1}', img, 'I_similar_hue', k + 1, segs)
with open(os.path.join(OUT, 'ground_truth.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(len(set((r['image'] for r in rows))), 'images,', len(rows), 'rows')
