import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
GAME = sys.argv[1]; CTX = sys.argv[2]; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); SD = os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData')
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0]))); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1', 'staging-p3', 'source')); sys.path.insert(2, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
import fbx_raw, k4_geom as G
from d03_geom import winding, topo
m = fbx_raw.model_mesh(os.path.join(SD, 'FBX', 'batch_000.fbx'), 'part_00095'); SV = np.array(m['vertices'], float)[np.array(m['polygons'], int)] * 100.0
z = np.load(CTX); meta = json.loads(str(z['meta'])); out = {}
cab = {}
for k, mt in enumerate(meta):
    if mt['id'] in ('part_02262', 'part_02264', 'part_02266', 'part_00144', 'part_00076'): TR = (z['v%d' % k] * 100.0)[z['t%d' % k]]; cab[mt['id']] = TR; print(mt['id'], mt['name'], 'topology', topo(TR.reshape(-1, 3), np.arange(len(TR) * 3).reshape(-1, 3)))
def inside(poly, p): return all(((poly[(i + 1) % len(poly)][0] - poly[i][0]) * (p[1] - poly[i][1]) - (poly[(i + 1) % len(poly)][1] - poly[i][1]) * (p[0] - poly[i][0])) >= 0 for i in range(len(poly)))
for name, pair in G.RETURN_FACES.items():
    pts = np.unique(np.round(SV[list(pair)].reshape(-1, 3), 9), axis=0); f = G.Face(name, [G.UE(p) for p in pts]); q = np.array([f.uv(G.UE(p)) for p in pts]); q = q[np.argsort(np.arctan2(q[:, 1] - q[:, 1].mean(), q[:, 0] - q[:, 0].mean()))]
    us = np.arange(q[:, 0].min() + 0.25, q[:, 0].max(), 0.5); vs = np.arange(q[:, 1].min() + 0.25, q[:, 1].max(), 0.5); grid = np.array([(u, v) for u in us for v in vs if inside(q, (u, v))]); W = np.array([f.P(g, 0.3) for g in grid])   # 0.3 cm in front of the face
    row = {'gridPoints': len(W)}
    for pid, TR in cab.items(): w = winding(W, TR) > 0.5; row[pid] = round(float(w.mean()), 3)
    anyc = np.zeros(len(W), bool)
    for pid, TR in cab.items(): anyc |= winding(W, TR) > 0.5
    row['shareInsideAnyOfTheseSolids'] = round(float(anyc.mean()), 3); vis = grid[~anyc]; row['freeRegionUv'] = [np.round(vis.min(0), 1).tolist(), np.round(vis.max(0), 1).tolist()] if len(vis) else None; row['faceUv'] = [np.round(q.min(0), 1).tolist(), np.round(q.max(0), 1).tolist()]
    out[name] = row; print(name, row)
json.dump({'what': 'share of each source side face of part_00095 (0.5 cm grid, 0.3 cm in front of the face) that lies inside a neighbouring solid (winding number > 0.5)', 'faces': out}, open(sys.argv[3], 'w', encoding='utf-8'), indent=1)
