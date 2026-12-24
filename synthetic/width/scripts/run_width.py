import collections, csv, os, sys
from concurrent.futures import ProcessPoolExecutor
import cv2
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'code'))
from Image_based_measure_function import analyze_single_image
OUT, ORIG = (sys.argv[1], sys.argv[2])
hx = lambda h: tuple((int(h[i:i + 2], 16) for i in (1, 3, 5)))

def job(a):
    path, meta, trs = a
    cv2.setNumThreads(1)
    img = cv2.imread(path)
    rows = []
    for seed in range(1, 21):
        cv2.setRNGSeed(seed)
        meas, n = (collections.defaultdict(float), collections.Counter())
        try:
            res = analyze_single_image(img, float(trs[0]['ref_length_m']), return_json=False)
            err = ''
            for c in res['clusters']:
                rgb = hx(c['dominant_hex'])
                t = min(trs, key=lambda t: sum(((p - q) ** 2 for p, q in zip(rgb, hx(t['hex'])))))['color']
                meas[t] += c['sum_length_m']
                n[t] += 1
        except Exception as e:
            err = str(e)
        for t in trs:
            L = float(t['true_length_m'])
            rows.append(dict(meta, seed=seed, color=t['color'], true_length_m=L, measured_length_m=round(meas[t['color']], 4), error_pct=round(100 * (meas[t['color']] / L - 1), 3), n_clusters=n[t['color']], error=err))
    return rows
if __name__ == '__main__':
    jobs = []
    by = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(OUT, 'ground_truth.csv'), encoding='utf-8')):
        by[r['image']].append(r)
    for f, t in by.items():
        jobs.append((os.path.join(OUT, 'images', f), dict(set='new', image=f, img_w=t[0]['img_w'], level=t[0]['target_width_px'], layout=t[0]['layout'], position=t[0]['position']), t))
    by = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(ORIG, 'ground_truth.csv'), encoding='utf-8')):
        if r['group'].startswith('T_') and r['line_px'] in ('2', '3', '4'):
            by[r['image']].append(r)
    for f, t in by.items():
        jobs.append((os.path.join(ORIG, 'images', f), dict(set='original', image=f, img_w=t[0]['img_w'], level=t[0]['line_px'], layout=f[-5], position='original'), t))
    with ProcessPoolExecutor(4) as ex:
        rows = [r for x in ex.map(job, jobs) for r in x]
    with open(os.path.join(OUT, 'results_seeds.csv'), 'w', newline='', encoding='utf-8') as f:
        c = csv.DictWriter(f, fieldnames=list(rows[0]))
        c.writeheader()
        c.writerows(rows)
    print(len(jobs), 'images', len(rows), 'rows')
