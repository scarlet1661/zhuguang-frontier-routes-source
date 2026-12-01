# TL26 archive cores (Claude): checks of the preview core meshes against the current samples.
#   closed        every edge used by exactly two faces, each direction once (consistent winding), positive volume (faces point out)
#   envelope      inside the current sample's bounding box (ship frame, authored pose) and inside the drilled cylinder (radius <= current radius)
#   nest contact  drilled cylinder area below the insert guides (w < 1.2 cm, where the core lies in the nest), new against the current sample's arc faces
#   side columns  the drilled side never folds: in every side column the fracture rim stands above the chamfer top (axial distance from the drilled end > 0.32 cm)
# Usage: python k1_meshcheck.py <ship pieces.npz> <cores dir>   -> <cores dir>/meshcheck.json
import sys, os, json, collections
import numpy as np
NPZ, CD = sys.argv[1:3]; D = np.load(NPZ); part = D['part'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
SPEC = json.load(open(os.path.join(CD, 'cores.json'), encoding='utf-8')); R = SPEC['radius']; CY, CZ = SPEC['centreYZ']; OUT = {}
for key, cs in SPEC['cores'].items():
    Z = np.load(os.path.join(CD, cs['npz'])); V = Z['verts']; c = Z['faces']; ix = Z['idx']; st = np.r_[0, np.cumsum(c)]; mat = Z['mat']; E = collections.Counter(); Dd = collections.Counter(); vol = 0.0
    for k in range(len(c)):
        p = ix[st[k]:st[k + 1]]
        for a, b in zip(p, np.roll(p, -1)): E[(min(a, b), max(a, b))] += 1; Dd[(a, b)] += 1
        q = V[p]
        for i in range(1, len(q) - 1): vol += np.dot(q[0], np.cross(q[i], q[i + 1])) / 6
    prt = 'SM_TL26_SampleMain' if key.endswith('main') else 'SM_TL26_SampleControl'; P = np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero(part == prt)])
    out = float(max((P.min(0) - V.min(0)).max(), (V.max(0) - P.max(0)).max(), 0.0)); rad = float(np.hypot(V[:, 1] - CY, V[:, 2] - CZ).max())
    sidev = np.unique(ix[np.concatenate([np.arange(st[k], st[k + 1]) for k in np.flatnonzero(mat == 0)])]); ang = np.round(np.arctan2(V[sidev, 2] - CZ, V[sidev, 1] - CY), 6); ux = V[sidev, 0]; fold = 0
    rims = []
    for a in np.unique(ang):
        u = np.abs(ux[ang == a] - (V[:, 0].min() if key.endswith('main') else V[:, 0].max())); rims.append(float(u.max())); fold += int(u.max() <= 0.32)      # the rim must stand above the chamfer top (<= 0.31 cm)
    def area(Q): return 0.5 * float(np.linalg.norm(sum(np.cross(Q[i] - Q[0], Q[i + 1] - Q[0]) for i in range(1, len(Q) - 1))))
    newc = sum(area(V[ix[st[k]:st[k + 1]]]) for k in np.flatnonzero(mat == 0) if V[ix[st[k]:st[k + 1]], 2].mean() - CZ < 1.2)
    oldc = sum(area(pts[off[f]:off[f + 1]]) for f in np.flatnonzero(part == prt) if ('_arc' in D['piece'].astype(str)[f] or D['piece'].astype(str)[f].endswith('_band_rnd')) and pts[off[f]:off[f + 1], 2].mean() - CZ < 1.2)
    OUT_contact = {'currentArcBelowGuideCm2': round(oldc, 1), 'newCylinderBelowGuideCm2': round(newc, 1)}
    OUT[key] = {'faces': int(len(c)), 'nestContact': OUT_contact, 'edgesNotTwo': int(sum(1 for v in E.values() if v != 2)), 'edgesSameDirection': int(sum(1 for v in Dd.values() if v != 1)), 'volumeCm3': round(float(vol), 1),
                'beyondCurrentBoxCm': round(out, 4), 'maxRadiusCm': round(rad, 4), 'currentRadiusCm': round(R, 4), 'sideColumnsFolded': fold, 'lowestRimCm': round(min(rims), 3)}
    OUT[key]['ok'] = OUT[key]['edgesNotTwo'] == 0 and OUT[key]['edgesSameDirection'] == 0 and vol > 0 and out <= 1e-6 and rad <= R + 1e-6 and fold == 0
json.dump(OUT, open(os.path.join(CD, 'meshcheck.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(OUT, indent=1))
