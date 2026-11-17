import os, sys, json, hashlib, math
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-cut-channel-main612.json')); SRC = CON['mesh']['path']; assert sha(SRC) == CON['mesh']['sha256']
d = K.read(SRC); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; ar = lambda nd: K.value(nd.props[0])
print('slots', [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material'])
for x in o.kids:
    if x.name == 'Model': print('model', K.value(x.props[1]), [(p.name, [K.value(q) for q in p.props]) for k in x.kids if k.name == 'Properties70' for p in k.kids][:4])
V = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; TRI = P.reshape(-1, 3); MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
ln = g.one('LayerElementNormal'); NT = ar(ln.one('Normals')).reshape(-1, 3); NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); UT = ar(lu.one('UV')).reshape(-1, 2); UI = ar(lu.one('UVIndex')).reshape(-1, 3)
site = lambda a: np.asarray(a)[..., [1, 0, 2]]
cut = np.nonzero(MAT == 1)[0]; T = site(V[TRI[cut]]) / 100.0; cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; nrm = site(NT[NI[cut]]).mean(1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
print('cut tris', len(cut), 'area m2', round(float(area.sum()), 0), 'box m', T.reshape(-1, 3).min(0).round(1), T.reshape(-1, 3).max(0).round(1))
nz = nrm[:, 2]; cls = np.where(nz > 0.7, 'floor', np.where(nz < -0.7, 'ceil', np.where(np.abs(nz) < 0.35, 'wall', 'slope')))
for c in ('floor', 'ceil', 'wall', 'slope'):
    m = cls == c
    if m.any(): print(c, int(m.sum()), 'area', round(float(area[m].sum()), 0), 'z range', T[m][..., 2].min().round(1), T[m][..., 2].max().round(1))
# floor levels
m = cls == 'floor'; zc = T[m][..., 2].mean(1); h, e = np.histogram(zc, bins=np.arange(math.floor(zc.min()), math.ceil(zc.max()) + 2, 2.0), weights=area[m]); print('floor area by z (2 m bins):', [(round(float(e[i]), 0), round(float(h[i]), 0)) for i in range(len(h)) if h[i] > 50])
# wall azimuth histogram
m = cls == 'wall'; az = np.degrees(np.arctan2(nrm[m][:, 1], nrm[m][:, 0])); h, e = np.histogram(az, bins=np.arange(-180, 181, 15), weights=area[m]); print('wall normal azimuth (15 deg bins, area m2):', [(int(e[i]), round(float(h[i]), 0)) for i in range(len(h)) if h[i] > 30])
m = cls == 'slope'; az = np.degrees(np.arctan2(nrm[m][:, 1], nrm[m][:, 0])); h, e = np.histogram(az, bins=np.arange(-180, 181, 30), weights=area[m]); print('slope normal azimuth (30 deg bins):', [(int(e[i]), round(float(h[i]), 0)) for i in range(len(h)) if h[i] > 30], 'nz range', nz[m].min().round(2), nz[m].max().round(2))
# plan footprint of floor: principal axes
m = cls == 'floor'; C = T[m].mean(1)[:, :2]; w = area[m]; mu = (C * w[:, None]).sum(0) / w.sum(); cov = ((C - mu).T * w) @ (C - mu) / w.sum(); ev, evec = np.linalg.eigh(cov); print('floor centroid', mu.round(1), 'principal dirs', evec.T.round(3).tolist(), 'std m', np.sqrt(ev).round(1))
print('floor plan box', C.min(0).round(1), C.max(0).round(1))
# UV metric on cut faces
uv = UT[UI[cut]]; e3 = np.linalg.norm(T[:, 1] - T[:, 0], axis=1); eu = np.linalg.norm(uv[:, 1] - uv[:, 0], axis=1); r = e3[eu > 1e-9] / eu[eu > 1e-9]; print('metres per UV unit on cut faces: median', round(float(np.median(r)), 3), 'p5/p95', np.percentile(r, [5, 95]).round(3), 'uv range', uv.reshape(-1, 2).min(0).round(2), uv.reshape(-1, 2).max(0).round(2))
# cameras
def samples(p):
    for enc in ('utf-8-sig', 'utf-16'):
        try: return {s['file']: s for s in json.load(open(p, encoding=enc))['presentationMetrics']['samples']}
        except Exception as ex: last = ex
    raise last
S = samples(CON['camera']['path']); print('probe samples', {k: (v['camera'], v['rotation'], v['fov'], v.get('exposure')) for k, v in S.items()})
for nm, p in (('Scarp610', os.path.join(LAB, 'Automation', 'Evidence', 'Scarp610', 'scope.json')), ('OreBin611', os.path.join(LAB, 'Automation', 'Evidence', 'OreBin611', 'scope.json'))):
    j = jl(p); cams = j.get('cameras') or [j['camera']]
    for c in cams:
        rp = c.get('sourceReceipt'); rp = rp['path'] if isinstance(rp, dict) else rp; print(nm, c.get('view') or c.get('name'), 'receipt', rp)
        try:
            s2 = samples(rp); print('   ', {k: (v['camera'], v['rotation'], v['fov']) for k, v in s2.items() if k in ('near-exterior-after.png', 'berth-wide-after.png', 'near-exterior-before.png', 'berth-wide-before.png')})
        except Exception as ex: print('   cannot read', repr(ex)[:120])
asm = jl(os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json')); rows = [r for r in asm['pieces'] if 'MotherRock' in r['asset'] or r['id'].endswith('/004')]; print([(r['id'], r['asset'], r['locationUeCm'], r['xAxisUe'], r['yAxisUe'], r.get('scale')) for r in rows])
