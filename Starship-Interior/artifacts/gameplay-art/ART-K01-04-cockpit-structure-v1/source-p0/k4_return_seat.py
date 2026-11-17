# ART-K01-04 (Claude, MAIN604): backup only. Where do neighbours touch the three source side faces of part_00095, and does the inset
# closure face take that contact away? 0.5 cm grid on each source quad; a grid point "touches" a neighbour when its sampled distance to
# the neighbour is <= 0.3 cm. Touch points inside the inset opening (the rim of the frame) lose their seat; points on the frame keep it.
# Usage: python k4_return_seat.py <game root> <ctx npz> <attempt> <out json>
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
GAME, CTX, ATT, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); SD = os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1', 'staging-p3', 'source')); sys.path.insert(2, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
import fbx_raw, k4_geom as G
from d03_geom import closest_on_tris
m = fbx_raw.model_mesh(os.path.join(SD, 'FBX', 'batch_000.fbx'), 'part_00095'); SV = np.array(m['vertices'], float)[np.array(m['polygons'], int)] * 100.0
z = np.load(CTX); meta = json.loads(str(z['meta'])); P = G.RETURN_ATTEMPTS[ATT]; rep = {'attempt': ATT, 'touchLimitCm': 0.3, 'gridCm': 0.5, 'faces': {}}
def inside(poly, p): return all(((poly[(i + 1) % len(poly)][0] - poly[i][0]) * (p[1] - poly[i][1]) - (poly[(i + 1) % len(poly)][1] - poly[i][1]) * (p[0] - poly[i][0])) >= 0 for i in range(len(poly)))
for name, pair in G.RETURN_FACES.items():
    pts = np.unique(np.round(SV[list(pair)].reshape(-1, 3), 9), axis=0); f = G.Face(name, [G.UE(p) for p in pts]); q = np.array([f.uv(G.UE(p)) for p in pts]); q = q[np.argsort(np.arctan2(q[:, 1] - q[:, 1].mean(), q[:, 0] - q[:, 0].mean()))]
    mid = [(q[i] + q[(i + 1) % 4])[1] / 2 for i in range(4)]; top = int(np.argmax(mid)); bot = int(np.argmin(mid)); ds = [P['post']] * 4; ds[top] = P['plate']; ds[bot] = P['base']; rim = G.offset_var(q, ds)
    us = np.arange(q[:, 0].min(), q[:, 0].max(), 0.5); vs = np.arange(q[:, 1].min(), q[:, 1].max(), 0.5); grid = np.array([(u, v) for u in us for v in vs if inside(q, (u, v))]); W = np.array([f.P(g, 0.0) for g in grid]); inr = np.array([inside(rim, g) for g in grid]); rows = []
    for k, mt in enumerate(meta):
        if mt['id'] == 'part_00095': continue
        TR = (z['v%d' % k] * 100.0)[z['t%d' % k]]; lo, hi = TR.reshape(-1, 3).min(0), TR.reshape(-1, 3).max(0)
        if (lo > W.max(0) + 1).any() or (hi < W.min(0) - 1).any(): continue
        d = closest_on_tris(W, TR); t = d <= 0.3
        if t.any(): rows.append({'part': mt['id'], 'name': mt['name'], 'touchingGridPoints': int(t.sum()), 'ofFaceGridPoints': len(W), 'touchingInsideTheInsetOpening': int((t & inr).sum()), 'touchingOnTheFrame': int((t & ~inr).sum())})
    rep['faces'][name] = rows; print(name, 'grid', len(W), 'opening share %.2f' % inr.mean(), rows)
json.dump(rep, open(OUT, 'w', encoding='utf-8'), indent=1)
