import colorsys, csv, glob, os, sys
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from skimage.morphology import skeletonize
from scipy.ndimage import map_coordinates
hue = lambda r: colorsys.rgb_to_hsv(*[v / 255 for v in r])[0]
HALF_WINDOW = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0
A = {'red': (245, 10, 10), 'green': (10, 165, 15), 'blue': (15, 10, 225), 'mag': (240, 10, 185), 'yel': (230, 200, 10), 'cyan': (10, 205, 215)}

def widths(a, cols):
    f = a.astype(float)
    ch = f.max(2) - f.min(2)
    H = cv2.cvtColor(a, cv2.COLOR_BGR2HSV)[..., 0].astype(int)
    out = []
    for c in cols:
        dh = np.abs(H - hue(A[c]) * 180)
        near = (np.minimum(dh, 180 - dh) < 10) & (ch > 25)
        if near.sum() < 200:
            continue
        C = np.percentile(ch[near], 90)
        al = np.where(near, ch / C, 0)
        sk = skeletonize(al >= 0.5)
        Z = np.pad(sk, 1).astype(int)
        R = [Z[1 + dy:Z.shape[0] - 1 + dy, 1 + dx:Z.shape[1] - 1 + dx] for dy, dx in ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]
        cn = sum(((R[q] == 0) & (R[(q + 1) % 8] == 1) for q in range(8)))
        J = cv2.dilate((sk & (cn >= 3)).astype(np.uint8), np.ones((15, 15))) > 0
        n, l = cv2.connectedComponents((sk & ~J).astype(np.uint8), connectivity=8)
        for k in range(1, n):
            y, x = np.nonzero(l == k)
            if len(y) < 30:
                continue
            P = np.c_[x, y].astype(float)
            w = []
            w2 = []
            for q in P[::4]:
                N = P[np.hypot(*(P - q).T) <= 10]
                if len(N) < 13:
                    continue
                d = np.linalg.svd(N - N.mean(0))[2][0]
                nrm = np.array([-d[1], d[0]])
                t = np.arange(-HALF_WINDOW, HALF_WINDOW + 0.01, 0.05)
                m = N.mean(0)
                v = map_coordinates(al, [m[1] + t * nrm[1], m[0] + t * nrm[0]], order=1)
                u = v
                v = u >= 0.5
                i = len(t) // 2
                if not v[i]:
                    continue
                r = i
                s = i
                while r < len(t) - 1 and v[r + 1]:
                    r += 1
                while s > 0 and v[s - 1]:
                    s -= 1
                w.append((r - s) * 0.05)
                r = s = i
                while r < len(t) - 1 and u[r + 1] >= 0.2:
                    r += 1
                while s > 0 and u[s - 1] >= 0.2:
                    s -= 1
                w2.append((r - s) * 0.05)
            if len(w) >= 4:
                out.append((c, float(np.median(w)), len(y), float(np.hypot(*P.max(0) - P.min(0))), float(np.median(w2))))
    return out

def job(f):
    cv2.setNumThreads(1)
    r = widths(cv2.imread(f), list(A))
    w = [x[1] for x in r]
    b = [x[4] for x in r]
    return dict(image=os.path.basename(f), pieces=len(w), width50_median=round(float(np.median(w)), 2), width50_min=round(min(w), 2), width50_max=round(max(w), 2), width20_median=round(float(np.median(b)), 2))
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(job, sorted(glob.glob(os.path.join(sys.argv[1], 'images', sys.argv[2] if len(sys.argv) > 2 else '*.png')))))
    with open(os.path.join(sys.argv[1], 'widths_fwhm.csv'), 'w', newline='') as f:
        c = csv.DictWriter(f, fieldnames=list(R[0]))
        c.writeheader()
        c.writerows(R)
