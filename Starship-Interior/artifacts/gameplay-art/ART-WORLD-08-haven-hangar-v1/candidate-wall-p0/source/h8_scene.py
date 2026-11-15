# ART-WORLD-08 candidate-wall-p0 (Claude, MAIN556): CPU preview scene for the haven FreightHangar in hangar-local UE cm (root wpart_00280 is identity,
# so hangar local = manifest world). Loads every manifest part whose sourcePath is OrbitalWorld/haven/FreightHangar/* from its batch FBX
# (world = origin + diag(100, -100, 100) . raw, checked against manifest bounds per part) and an approximate C-03 silhouette (candidate-p18 hull r1,
# staging-p0 glass / gears, p16 cooling) at the vessel root (22, 0, 98.5), yaw 0. The C-03 FBX raw frame is (UE x, -UE y, UE z) cm; the lowest gear
# point is asserted to land on hangar z -161.5. Writes scene.npz (tris, owner, slot) + scene.json.
# Camera: Detail512 front is given in the vessel-root frame; the audit sweeps target -> eye and stops 23 cm before a hit. The sweep here is a ray
# against the hangar visual triangles (blocking colliders are not in the CPU scene) - reported, not asserted.
# Usage: python h8_scene.py <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-08-haven-hangar-main556.json'))
MANP = os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json'); assert sha(MANP) == CT['sourceReferences'][0]['sha256']
MAN = jl(MANP); AX = np.array(MAN['axes']); MP = {p['id']: p for p in MAN['parts']}
hp = [p for p in MAN['parts'] if p['sourcePath'].startswith('OrbitalWorld/haven/FreightHangar/') and p.get('kind') == 'visual']
def tris_of(doc, want):
    objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
    nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode('utf-8', 'replace')
    models = {K.value(m.props[0]): nm(m) for m in objs.kids if m.name == 'Model'}; geos = {K.value(g.props[0]): g for g in objs.kids if g.name == 'Geometry'}; out = {}
    for c in con.kids:
        a, b = K.value(c.props[1]), K.value(c.props[2])
        if a in geos and b in models and (want is None or models[b] in want):
            g = geos[a]; V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s0 = np.r_[0, e[:-1] + 1]
            out[models[b]] = (V, np.array([[cor[s], cor[s + k], cor[s + k + 1]] for s, en in zip(s0, e) for k in range(1, en - s)]))
    return out
byf = {}
for p in hp: byf.setdefault(p['fbx'], []).append(p['id'])
TR, OWN, SLOT, rep = [], [], [], {}
for f, ids in sorted(byf.items()):
    G = tris_of(K.read(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'FBX', f)), set(ids))
    for pid in ids:
        V, T = G[pid]; m = MP[pid]; W = np.array(m['origin']) + V @ AX.T
        err = max(np.abs(W.min(0) - m['boundsMin']).max(), np.abs(W.max(0) - m['boundsMax']).max()); rep[pid] = round(float(err), 3)
        TR.append(W[T]); OWN += [pid] * len(T); SLOT += [m['slots'][0] if m['slots'] else 'none'] * len(T)
C3 = os.path.join(GA, 'ART-SHIP-C03-playable-v1'); ROOT = np.array([22.0, 0.0, 98.5])
ship = [('candidate-p18-hull-nozzles-r1', 'SM_C03_Hull'), ('staging-p0', 'SM_C03_Glass'), ('staging-p0', 'SM_C03_Gear_MainLeft'), ('staging-p0', 'SM_C03_Gear_MainRight'),
        ('staging-p0', 'SM_C03_Gear_Nose'), ('candidate-p16-coldchain-detail', 'SM_C03_Cooling_A'), ('candidate-p16-coldchain-detail', 'SM_C03_Cooling_B')]
raw = {}
for d, n in ship:
    p = os.path.join(C3, d, 'fbx', n + '.fbx'); G = tris_of(K.read(p), None); V = np.concatenate([v[T].reshape(-1, 3) for v, T in G.values()]); raw[n] = (G, os.path.relpath(p, GAME).replace(os.sep, '/'), sha(p))
allv = np.concatenate([np.concatenate([v for v, T in g.values()]) for g, _, _ in raw.values()]); lo, hi = allv.min(0), allv.max(0)
# C-03 FBX raw frame = (UE x, -UE y, UE z) in cm at the ship origin (ART-SHIP-C03 build frame; +X forward, nose = narrow end at raw x +1200).
# Placed at the vessel root, the lowest gear point must land on hangar z -161.5 (HangarFloor top -163.5).
sc, sy, swap = 1.0, -1.0, False; tf = lambda V: V * np.array([1.0, -1.0, 1.0])
assert abs(ROOT[2] + tf(allv)[:, 2].min() + 161.5) < 0.05, ROOT[2] + tf(allv)[:, 2].min()
for n, (G, rel, h) in raw.items():
    for k, (V, T) in G.items():
        W = ROOT + tf(V); TR.append(W[T]); OWN += ['C03:' + n] * len(T); SLOT += ['c03_glass' if 'Glass' in n else 'c03_gear' if 'Gear' in n else 'c03_hull'] * len(T)
TRI = np.concatenate(TR); OWN = np.array(OWN); SLOT = np.array(SLOT)
# camera sweep (ray target -> eye against hangar visual triangles only)
def ray(o, d, tris):
    e1 = tris[:, 1] - tris[:, 0]; e2 = tris[:, 2] - tris[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - tris[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q * d).sum(1) * inv; t = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3); return (t[hit].min(), np.nonzero(hit)[0][t[hit].argmin()]) if hit.any() else (None, None)
hang = TRI[[not o.startswith('C03:') for o in OWN]]; hown = OWN[[not o.startswith('C03:') for o in OWN]]; cams = {}
for v in CT['views']:
    rootframe = v['space'].startswith('vessel'); eye = np.array(v['eyeCm'], float) + (ROOT if rootframe else 0); tgt = np.array(v['lookAtCm'], float) + (ROOT if rootframe else 0)
    d = eye - tgt; L = np.linalg.norm(d); d /= L; t, i = ray(tgt, d, hang); final = eye if t is None or t >= L else tgt + d * (t - 23.0)
    cams[v['id']] = {'eyeHangarCm': final.round(2).tolist(), 'targetHangarCm': tgt.round(2).tolist(), 'fovH': v['horizontalFov'], 'requestedEyeHangarCm': eye.round(2).tolist(),
                     'sweepHit': None if t is None or t >= L else {'part': str(hown[i]), 'distCm': round(float(t), 1)}}
np.savez_compressed(os.path.join(OUT, 'scene.npz'), tris=TRI, owner=OWN, slot=SLOT)
res = {'hangarParts': len(hp), 'hangarTriangles': int(len(hang)), 'maxBoundsErrCm': max(rep.values()), 'c03': {n: {'file': rel, 'sha256': h} for n, (G, rel, h) in raw.items()},
       'c03Frame': {'scale': sc, 'ySign': sy, 'swapYZ': swap, 'minZShipOriginCm': round(float(tf(allv)[:, 2].min()), 2), 'minZHangarCm': round(float(ROOT[2] + tf(allv)[:, 2].min()), 2), 'sizeCm': (tf(allv).max(0) - tf(allv).min(0)).round(1).tolist()},
       'vesselRootHangarCm': ROOT.tolist(), 'cameras': cams, 'note': 'approximate C-03 silhouette in flat colour; identical in before and after'}
json.dump(res, open(os.path.join(OUT, 'scene.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('SCENE', json.dumps({k: res[k] for k in ('hangarParts', 'hangarTriangles', 'maxBoundsErrCm', 'c03Frame')}), '\nCAMS', json.dumps(cams))
