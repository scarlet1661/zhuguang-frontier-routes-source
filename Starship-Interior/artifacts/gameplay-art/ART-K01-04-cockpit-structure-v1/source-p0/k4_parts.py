# ART-K01-04 (Claude, MAIN604): assembles the complete candidate meshes. Plain Python, no Blender.
# main   four parts x three LODs: every source triangle kept corner for corner (position, normal, both UV layers), then the added solids
#        of k4_geom.design(lod)
# backup part_00095 x three LODs: source triangles kept except the three cabin-facing side quads, which k4_geom.design_return() rebuilds
#        inside the source solid (LOD2 = the source mesh)
# New triangles get flat normals and the two UV layers by the world box projection the source parts use (0.01 UV units per cm):
#   UVMap             normal mostly Y: (-x/100, 1 - z/100)   X: (y/100, 1 - z/100)   Z: (y/100, x/100 + 1)       (UE cm)
#   SourceProjection  normal mostly Y: ( x/100, z/100)       X: (y/100, z/100)       Z: (y/100, x/100)
# Output per LOD: one .npz (raw FBX frame, metres; k4_view.py reads it as it is, k4_export.py turns it into FBX) and parts.json.
# Usage: python k4_parts.py <game root> <out dir>
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
GAME, OUT = sys.argv[1:3]; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); SD = os.path.join(LAB, 'SourceData'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1', 'staging-p3', 'source'))
import fbx_raw, k4_geom as G
os.makedirs(OUT, exist_ok=True); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); PARTS = {p['id']: p for p in MAN['parts']}; MATS = MAN['materials'] if isinstance(MAN['materials'], dict) else {m['id']: m for m in MAN['materials']}
def source(q):
    p = PARTS[q]; assert p['origin'] == [0.0, 0.0, 0.0], q; m = fbx_raw.model_mesh(os.path.join(SD, 'FBX', p['fbx']), q); assert all(len(x) == 3 for x in m['polygons'])
    V = np.array(m['vertices'], float)[np.array(m['polygons'], int)]            # (T, 3, 3) raw metres
    N = np.array(m['normals'][next(iter(m['normals']))], float).reshape(-1, 3, 3); return V, N, np.array(m['uvs']['UVMap'], float).reshape(-1, 3, 2), np.array(m['uvs']['SourceProjection'], float).reshape(-1, 3, 2)
def new_layers(T_cm):
    """T_cm (T, 3, 3) raw cm, outward winding -> flat raw normals and the two UV layers"""
    n = np.cross(T_cm[:, 1] - T_cm[:, 0], T_cm[:, 2] - T_cm[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True); ue = T_cm * [1, -1, 1]; nue = n * [1, -1, 1]; ax = np.argmax(np.abs(nue), axis=1)
    x, y, z = ue[..., 0] / 100.0, ue[..., 1] / 100.0, ue[..., 2] / 100.0; uv0 = np.zeros(T_cm.shape[:2] + (2,)); uv1 = np.zeros_like(uv0)
    for a, (u0, v0, u1, v1) in enumerate(((y, 1 - z, y, z), (-x, 1 - z, x, z), (y, x + 1, y, x))):
        m = ax == a; uv0[m, :, 0] = u0[m]; uv0[m, :, 1] = v0[m]; uv1[m, :, 0] = u1[m]; uv1[m, :, 1] = v1[m]
    return np.repeat(n[:, None, :], 3, 1), uv0, uv1
def pack(parts):
    z = {}; meta = []
    for k, (pid, V, N, U0, U1, src, feats) in enumerate(parts):
        z['v%d' % k] = V.reshape(-1, 3); z['t%d' % k] = np.arange(len(V) * 3, dtype=np.int32).reshape(-1, 3); z['n%d' % k] = N.astype(np.float32); z['uv0_%d' % k] = U0; z['uv1_%d' % k] = U1; z['src_%d' % k] = src.astype(np.int32)
        meta.append({'id': pid, 'name': PARTS[pid]['name'], 'slot': PARTS[pid]['slots'][0], 'twoSided': bool(MATS[PARTS[pid]['slots'][0]].get('twoSided')), 'sourceTriangles': int((src >= 0).sum()), 'triangles': int(len(V)), 'features': feats})
    z['meta'] = np.array(json.dumps(meta)); return z, meta
REP = {'main': {}, 'backup': {}}
for lod in range(3):
    D, F = G.design(lod); parts = []
    for pid, feats in D.items():
        V, N, U0, U1 = source(pid); T = np.vstack([t for _, _, t in feats]); n2, a0, a1 = new_layers(T)
        parts.append((pid, np.vstack([V, T / 100.0]), np.vstack([N, n2]), np.vstack([U0, a0]), np.vstack([U1, a1]), np.concatenate([np.arange(len(V)), -np.ones(len(T), int)]), [(nm, kd, len(t)) for nm, kd, t in feats]))
    z, meta = pack(parts); np.savez_compressed(os.path.join(OUT, 'main_lod%d.npz' % lod), **z); REP['main']['LOD%d' % lod] = {m['id']: {'triangles': m['triangles'], 'sourceTriangles': m['sourceTriangles'], 'added': m['triangles'] - m['sourceTriangles']} for m in meta}
    if lod == 0:
        REP['main']['faces'] = {k: {'name': f.name, 'normalUe': np.round(G.UE(f.n), 4).tolist(), 'planarityCm': round(f.flat, 4)} for k, f in F.items()}
        REP['main']['features'] = {pid: [dict(name=nm, kind=kd, onFace=G.FACE_OF[nm], **G.facts(t, F[G.FACE_OF[nm]])) for nm, kd, t in feats] for pid, feats in D.items()}
    pid = 'part_00095'; V, N, U0, U1 = source(pid); R, info = G.design_return(lod, V * 100.0); drop = sorted(i for pair in R for i in pair); keep = np.array([i for i in range(len(V)) if i not in drop])
    if R:
        T = np.vstack([R[k] for k in sorted(R)]); n2, a0, a1 = new_layers(T); parts = [(pid, np.vstack([V[keep], T / 100.0]), np.vstack([N[keep], n2]), np.vstack([U0[keep], a0]), np.vstack([U1[keep], a1]), np.concatenate([keep, -np.ones(len(T), int)]), [(k, 'inset closure face', len(v)) for k, v in zip(info, [R[k] for k in sorted(R)])])]
    else: parts = [(pid, V, N, U0, U1, np.arange(len(V)), [])]
    z, meta = pack(parts); np.savez_compressed(os.path.join(OUT, 'return_lod%d.npz' % lod), **z); REP['backup']['LOD%d' % lod] = {'triangles': meta[0]['triangles'], 'sourceTrianglesKept': meta[0]['sourceTriangles'], 'sourceTrianglesReplaced': drop, 'rebuilt': meta[0]['triangles'] - meta[0]['sourceTriangles']}
    if lod == 0: REP['backup']['faces'] = info
REP['main']['totals'] = {l: sum(v['triangles'] for v in REP['main'][l].values()) for l in ('LOD0', 'LOD1', 'LOD2')}; REP['main']['sourceTotal'] = sum(v['sourceTriangles'] for v in REP['main']['LOD0'].values())
json.dump(REP, open(os.path.join(OUT, 'parts.json'), 'w', encoding='utf-8'), indent=1)
print('main totals', REP['main']['totals'], 'source', REP['main']['sourceTotal'], '| per part LOD0', {k: v['triangles'] for k, v in REP['main']['LOD0'].items()})
print('backup', {l: REP['backup'][l]['triangles'] for l in ('LOD0', 'LOD1', 'LOD2')}, json.dumps(REP['backup']['faces'])[:900])
