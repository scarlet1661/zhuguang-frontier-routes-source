# ART-WORLD-14 candidate-connectors-p1 (Claude, MAIN572 backup, independent of the connectors): read-only record of the installed boulder belt_mine/015 where it
# meets DeckNorth (belt_mine/009). From the installed triangles (MAIN568 changed UVs only): the exact slice outlines of the boulder at the deck top (walking
# surface) and underside planes, clipped to the deck footprint, the part above the walking surface, and the visible pixels of that part in the existing normal
# cameras (z-buffer of the installed site at 1280 x 720 - an occlusion count, not a render). Nothing is moved or replaced. Usage: python c2_boulder.py <m1 dir> <out dir>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
M1, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
SCN, ROWS, GEO = G.load(M1); B = GEO['belt_mine/015']; D = GEO['belt_mine/009']; dlo, dhi = D.reshape(-1, 3).min(0), D.reshape(-1, 3).max(0); TOP, BOT = dhi[2], dlo[2]
def slice_poly(T, z):
    segs = []
    for t in T:
        s = t[:, 2] - z; pts = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; da, db = s[i], s[(i + 1) % 3]
            if (da < 0 <= db) or (db < 0 <= da): u = da / (da - db); pts.append(a + (b - a) * u)
        if len(pts) == 2: segs.append((pts[0][:2], pts[1][:2]))
    if not segs: return []
    loops, used = [], [False] * len(segs)
    for i in range(len(segs)):
        if used[i]: continue
        used[i] = True; loop = [segs[i][0], segs[i][1]]
        while True:
            end = loop[-1]; k = next((j for j in range(len(segs)) if not used[j] and (np.linalg.norm(segs[j][0] - end) < 1e-3 or np.linalg.norm(segs[j][1] - end) < 1e-3)), None)
            if k is None: break
            used[k] = True; loop.append(segs[k][1] if np.linalg.norm(segs[k][0] - end) < 1e-3 else segs[k][0])
        loops.append(np.array(loop[:-1]))
    return loops
area = lambda P: 0.5 * abs(sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))))
def clip_rect(P, lo, hi):
    out = [tuple(p) for p in P]
    for ax, val, keep in ((0, lo[0], 1), (0, hi[0], -1), (1, lo[1], 1), (1, hi[1], -1)):
        inp, out = out, []
        for j in range(len(inp)):
            a, b = inp[j - 1], inp[j]; ia, ib = keep * (a[ax] - val) >= 0, keep * (b[ax] - val) >= 0
            if ib:
                if not ia: t = (val - a[ax]) / (b[ax] - a[ax]); out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(2)))
                out.append(b)
            elif ia: t = (val - a[ax]) / (b[ax] - a[ax]); out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(2)))
    return out
rec = {'schema': 'c2-boulder015/1', 'rows': {'boulder': 'belt_mine/015', 'deck': 'belt_mine/009'}, 'deckTopZcm': float(TOP), 'deckUndersideZcm': float(BOT), 'deckFootprintCm': [dlo[:2].tolist(), dhi[:2].tolist()],
       'boulderBoundsCm': [B.reshape(-1, 3).min(0).round(2).tolist(), B.reshape(-1, 3).max(0).round(2).tolist()], 'slices': {}}
for nm, z in (('walkingSurface', TOP), ('underside', BOT)):
    loops = slice_poly(B, z); cl = [clip_rect(L, dlo, dhi) for L in loops]; rec['slices'][nm] = {'zCm': float(z), 'outlineAreaM2': round(sum(area(L) for L in loops) / 1e4, 3), 'insideDeckFootprintM2': round(sum(area(c) for c in cl if len(c) >= 3) / 1e4, 3),
                                                                                         'outlineBoundsCm': [np.vstack(loops).min(0).round(1).tolist(), np.vstack(loops).max(0).round(1).tolist()] if loops else None}
V = B.reshape(-1, 3); inxy = np.all((V[:, :2] >= dlo[:2]) & (V[:, :2] <= dhi[:2]), axis=1); above = V[inxy & (V[:, 2] > TOP)]
rec['aboveWalkingSurface'] = {'verticesAbove': int(len(above)), 'maxHeightAboveCm': round(float(above[:, 2].max() - TOP), 2) if len(above) else 0.0, 'highestPointCm': above[np.argmax(above[:, 2])].round(1).tolist() if len(above) else None}
# ---- visibility in the existing normal cameras (MAIN566 arrival / berth-north / overview + MAIN571 incoming)
CT13 = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json')); CT14 = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-environment-main571.json'))
VIEWS = {v['id']: v for v in CT13['references']['views']}; VIEWS['incoming-positive-x'] = [v for v in CT14['main']['views'] if v['id'] == 'incoming-positive-x'][0]
ALL = np.concatenate(list(GEO.values())); own = np.concatenate([np.full(len(T), k == 'belt_mine/015') for k, T in GEO.items()]); WID, HEI = 1280, 720
def visible(v):
    e = np.array(v['eyeUeCm'], float); f = np.array(v['targetUeCm'], float) - e; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]); r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)
    fx = (WID / 2) / math.tan(math.radians(v['fovH']) / 2); P = ALL - e; xc, yc, zc = P @ r, P @ u, P @ f; zb = np.full((HEI, WID), np.inf); hit = np.zeros((HEI, WID), bool); wz = np.zeros((HEI, WID))
    for t in np.nonzero((zc > 50).all(1))[0]:
        sx = WID / 2 + fx * xc[t] / zc[t]; sy = HEI / 2 - fx * yc[t] / zc[t]; x0, x1 = int(max(0, np.floor(sx.min()))), int(min(WID - 1, np.ceil(sx.max()))); y0, y1 = int(max(0, np.floor(sy.min()))), int(min(HEI - 1, np.ceil(sy.max())))
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); Dd = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
        if abs(Dd) < 1e-12: continue
        w1 = ((X - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (Y - sy[0])) / Dd; w2 = ((sx[1] - sx[0]) * (Y - sy[0]) - (X - sx[0]) * (sy[1] - sy[0])) / Dd; w0 = 1 - w1 - w2
        m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0); iz = (w0 / zc[t, 0] + w1 / zc[t, 1] + w2 / zc[t, 2]); zz = 1 / np.where(m, iz, 1); sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= zz < sub
        sub[m] = zz[m]; hit[y0:y1 + 1, x0:x1 + 1][m] = own[t]
        wzz = (w0 * ALL[t, 0, 2] / zc[t, 0] + w1 * ALL[t, 1, 2] / zc[t, 1] + w2 * ALL[t, 2, 2] / zc[t, 2]) * zz; wz[y0:y1 + 1, x0:x1 + 1][m] = wzz[m]
    return {'boulderPx': int(hit.sum()), 'boulderAboveWalkingSurfacePx': int((hit & (wz > TOP)).sum())}
rec['visibilityAt1280x720'] = {k: visible(v) for k, v in VIEWS.items()}
rec['visibilityNote'] = ('z-buffer occlusion count of the installed assembly rows (author geometry check, not a render). The runtime landing pad between the decks is not an assembly row, so the '
                         'boulder pixels BELOW the walking surface counted from berth-north are seen through that open gap under the deck; with the pad in place they would be hidden. From berth-north the ray '
                         'to the highest point of the cap is blocked by the loading gantry (000) and the service-truss unit (reuse01).')
vis = max(x['boulderAboveWalkingSurfacePx'] for x in rec['visibilityAt1280x720'].values())
rec['verdict'] = 'visible problem' if vis > 50 else 'no visible problem in the existing normal views - record only, the boulder stays as installed'
json.dump(rec, open(os.path.join(OUT, 'boulder015.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(json.dumps({k: rec[k] for k in ('slices', 'aboveWalkingSurface', 'visibilityAt1280x720', 'verdict')}, ensure_ascii=False))
