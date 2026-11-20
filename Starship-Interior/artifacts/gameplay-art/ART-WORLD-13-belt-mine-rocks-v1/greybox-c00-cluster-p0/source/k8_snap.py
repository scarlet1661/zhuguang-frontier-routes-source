# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): Blender meshes are float32, so after the boolean every kept vertex drifts ~1e-5 m. Snap every
# vertex within 0.5 cm of a source vertex back to it exactly (rewrites <cut dir>/<id>.npz in place, records the counts), and report per cut the
# nearest approach to the C00 notch and to the four MAIN713 swept centre segments.
# Usage: python k8_snap.py <survey.json> <cut dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
SVJ, CUT = sys.argv[1:3]; S = json.load(open(SVJ, encoding='utf-8'))
deep = np.array([-1186.05, 691.13, 435.11]); hull = np.array(S['passage']['hullHalfCm']) / 100; hd = float(np.linalg.norm(hull))
def segdist(P, a, b):
    e = b - a; t = np.clip(((P - a) @ e) / (e @ e), 0, 1); return np.linalg.norm(P - (a + t[:, None] * e), axis=1)
rep = {}
for iid in S['instances']:
    p = os.path.join(CUT, iid + '.npz'); z = dict(np.load(p)); V, W0 = z['V'], z['W0']
    best = np.full(len(V), np.inf); idx = np.zeros(len(V), int)
    for s in range(0, len(W0), 2000):
        d = np.linalg.norm(V[:, None, :] - W0[None, s:s + 2000, :], axis=2); j = d.argmin(1); dj = d[np.arange(len(V)), j]; m = dj < best; best[m] = dj[m]; idx[m] = j[m] + s
    snap = best < 0.005; V = V.copy(); V[snap] = W0[idx[snap]]; z['V'] = V; np.savez_compressed(p, **z)
    L, F, PN, PH = z['LAB'], z['F'], z['PN'], z['PH']; per = []
    for c in range(1, len(PH) + 1):
        P = V[np.unique(F[L == c])]
        if not len(P): per.append(dict(cut=c, faces=0)); continue
        per.append(dict(cut=c, faces=int((L == c).sum()), notchM=round(float(np.linalg.norm(P - deep, axis=1).min()), 1),
                        passageClearM={k: round(float(segdist(P, np.array(v['a']) / 100, np.array(v['b']) / 100).min()) - hd, 1) for k, v in S['passage']['cases'].items()}))
    rep[iid] = dict(snapped=int(snap.sum()), vertices=int(len(V)), snapMaxCm=round(float(best[snap].max() * 100), 4) if snap.any() else 0, cuts=per)
    print(iid, rep[iid]['snapped'], '/', rep[iid]['vertices'], rep[iid]['snapMaxCm'], [(c['cut'], c.get('notchM'), c.get('passageClearM')) for c in per])
json.dump(rep, open(os.path.join(CUT, 'snap-report.json'), 'w'), indent=1)
