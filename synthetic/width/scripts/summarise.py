import collections, csv, os, sys
import numpy as np
D = sys.argv[1]
W = {r['image']: r for r in csv.DictReader(open(os.path.join(D, 'widths_fwhm.csv')))}
G = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(D, 'results_seeds.csv'))):
    G[r['set'], int(r['img_w']), float(r['level']), r['position']].append(r)
out = []
for (st, iw, lv, pos), rs in sorted(G.items()):
    E = {s: np.array([float(r['error_pct']) for r in rs if int(r['seed']) == s]) for s in range(1, 21)}
    lost = {s: sum((int(r['n_clusters']) == 0 for r in rs if int(r['seed']) == s)) for s in E}
    mp = {s: np.abs(e).mean() for s, e in E.items()}
    ok = {s: mp[s] <= 5 and lost[s] == 0 for s in E}
    f = [float(W[i]['width50_median']) for i in {r['image'] for r in rs} if i in W]
    out.append(dict(set=st, img_w=iw, level_px=lv, position=pos, fwhm_px=round(np.mean(f), 2) if f else '', seed1_mean_err=round(E[1].mean(), 2), seed1_mape=round(mp[1], 2), seed1_max_abs=round(np.abs(E[1]).max(), 1), seed1_colours_lost=lost[1], seed1_pass=int(ok[1]), seeds_passing_of_20=sum(ok.values()), mape_median=round(np.median(list(mp.values())), 2), mape_min=round(min(mp.values()), 2), mape_max=round(max(mp.values()), 2), worst_colour_error=round(max((np.abs(e).max() for e in E.values())), 1)))
with open(os.path.join(D, 'summary.csv'), 'w', newline='') as f:
    c = csv.DictWriter(f, fieldnames=list(out[0]))
    c.writeheader()
    c.writerows(out)
for r in out:
    print(*r.values(), sep='\t')
