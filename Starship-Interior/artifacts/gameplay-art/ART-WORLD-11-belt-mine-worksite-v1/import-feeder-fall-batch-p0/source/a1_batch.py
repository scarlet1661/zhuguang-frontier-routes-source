# Feeder711 intermittent fall: batch-importable private assets (Claude). Reads Feeder711/uv/splash/batch/{fixed-guard-no-stream.obj, fixed-uv.json,
# ore-local.json} as delivered by engineering, the splash.obj source (+ uv0.json) for the rest-pose check, and motion-stream-fall-p0 for the
# rest centres. Writes, per asset, the inputs the existing importer (Tools/RockStation613/bin_bridge_asset.py, atlas + split mode) reads:
# <name>.obj (metres, triangle vertex order kept), uv0.json {obj, uv0PerFace}, input.json {asset, obj, uv0, placementCm, scale, groups,
# materials, slots, counts, faces}. Fixed asset = the engineering OBJ itself (local origin = source frame origin). Ore assets = one per stone,
# local origin = its rest centre. Checks: no stream left in the fixed mesh, ore corners / UV back at rest pose, identical stones (reuse).
# Usage: python a1_batch.py <batch dir> <splash dir> <unreal-stream-fall.json> <package final dir> <write dir>
import sys, os, json, hashlib
import numpy as np
sys.dont_write_bytecode = True
BD, SD, UJ, FINAL, WR = sys.argv[1:6]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def tri_obj(path):
    pts, grp, faces = [], [], []; g = None
    for line in open(path, encoding='ascii'):
        t = line.split()
        if not t: continue
        if t[0] == 'g': g = t[1]
        elif t[0] == 'v': pts.append([float(v) for v in t[1:4]])
        elif t[0] == 'f': assert len(t) == 4; faces.append([int(i) - 1 for i in t[1:]]); grp.append(g)
    return np.asarray(pts)[faces], np.asarray(grp)
FX = os.path.join(BD, 'fixed-guard-no-stream.obj'); FU = json.load(open(os.path.join(BD, 'fixed-uv.json'))); OL = json.load(open(os.path.join(BD, 'ore-local.json')))
assert sha(FX) == FU['objSHA']
ft, fg = tri_obj(FX); fuv = np.asarray(FU['uv0PerFace']); assert len(ft) == len(fuv) == 1636
SP = json.load(open(os.path.join(SD, 'input.json'))); SOBJ = os.path.join(SD, 'splash.obj'); assert sha(SOBJ) == SP['obj']['sha256']
st, sg = tri_obj(SOBJ); suv = np.asarray(json.load(open(os.path.join(SD, 'uv0.json')))['uv0PerFace']); assert len(st) == len(suv) == 2084
stones = st[sg == 'stream'].reshape(-1, 8, 3, 3); stuv = suv[sg == 'stream'].reshape(-1, 8, 2); assert len(stones) == 38
UF = json.load(open(UJ, encoding='utf-8')); rest = {l['lump']: np.array(l['restCentreUeCm']) for l in UF['lumps']}
chk = {}
# ---- (1) fixed mesh carries no static stream
chk['fixedGroups'] = sorted(set(fg.tolist())); chk['fixedHasStreamGroup'] = 'stream' in set(fg.tolist())
key = lambda tri: tuple(sorted(tuple(np.round(v, 5)) for v in tri))
skeys = {key(t) for t in st[sg == 'stream']}
chk['fixedTrianglesEqualToStreamTriangles'] = int(sum(key(t) in skeys for t in ft))
tr = UF['trajectory']; lip = np.array(tr['lipUeCm']) / 100; dv = np.array(tr['dirUnit']) * tr['v0CmPerSec'] / 100; lat = np.array(tr['lateralUnit'])
taus = np.linspace(0.10, 0.80, 141); path = lip[None] + taus[:, None] * dv[None] - np.array([0, 0, 4.905])[None] * taus[:, None] ** 2
cen = ft.mean(1); dmin = np.min(np.linalg.norm(cen[:, None] - path[None], axis=2), 1)
near = dmin < 0.45
chk['fixedTrianglesWithin045mOfFreeFallCentreline'] = {'count': int(near.sum()), 'groups': {g: int(((fg == g) & near).sum()) for g in sorted(set(fg[near].tolist()))}}
oreTri = fg == 'ore'; stoneCen = np.array([rest[i] / 100 for i in range(38)])
dstone = np.min(np.linalg.norm(cen[oreTri][:, None] - stoneCen[None], axis=2), 1)
chk['fixedOreTrianglesWithin05mOfAnyStoneRestCentre'] = int((dstone < 0.5).sum())
# ---- (2) stones: local + rest centre == splash.obj stream triangles; UV == splash uv0 stream faces; identical stones
ore = []; maxd = 0.0; uvok = True
for L in OL['lumps']:
    i = int(L['id']); loc = np.asarray(L['verticesByTriangleCm']); uvl = np.asarray(L['uv0PerFace'])
    back = (loc + rest[i]) / 100.0; d = float(np.abs(back - stones[i]).max() * 100); maxd = max(maxd, d)
    uvok &= bool(np.array_equal(uvl, stuv[i]))
    ore.append((i, loc, uvl))
chk['oreRestPoseMaxCornerErrorCm'] = maxd; chk['oreUvMatchesSource'] = uvok
sig = {}
for i, loc, uvl in ore: sig.setdefault((np.round(loc, 4).tobytes(), np.round(uvl, 9).tobytes()), []).append(i)
dups = [v for v in sig.values() if len(v) > 1]; chk['identicalStoneGroups'] = dups
# ---- (3) write importer inputs
os.makedirs(WR, exist_ok=True); assets = []
def write_uv(dirw, dirf, objpath, objsha, uvs):
    p = os.path.join(dirw, 'uv0.json'); json.dump({'obj': {'path': objpath, 'sha256': objsha}, 'uv0PerFace': np.asarray(uvs).tolist()}, open(p, 'w'), indent=0)
    return {'path': os.path.join(dirf, 'uv0.json'), 'sha256': sha(p)}
def write_input(dirw, spec): json.dump(spec, open(os.path.join(dirw, 'input.json'), 'w'), indent=1)
# fixed
name = 'fixed-guard'; dw = os.path.join(WR, name); df = os.path.join(FINAL, 'batch', name); os.makedirs(dw, exist_ok=True)
groups = FU['groups']; counts = [int(sum(groups[g] == s for g in fg)) for s in range(len(FU['slots']))]
uvinfo = write_uv(dw, df, FX, FU['objSHA'], fuv)
write_input(dw, {'asset': '/Game/World428/Feeder711/Batch/SM_Feeder_FixedGuard', 'obj': {'path': FX, 'sha256': FU['objSHA']}, 'uv0': uvinfo, 'placementCm': [0.0, 0.0, 0.0],
                 'scale': 100, 'groups': {g: groups[g] for g in sorted(set(fg.tolist()))}, 'materials': FU['materials'], 'slots': FU['slots'], 'counts': counts, 'faces': 1636})
assets.append({'name': name, 'asset': '/Game/World428/Feeder711/Batch/SM_Feeder_FixedGuard', 'dir': 'batch/' + name, 'faces': 1636, 'counts': counts, 'localOriginUeCm': [0.0, 0.0, 0.0]})
# stones
rt = 0.0; table = []
for i, loc, uvl in ore:
    reuse = next((g[0] for g in dups if i in g and g[0] != i), None)
    nm = 'ore-%02d' % i; asset = '/Game/World428/Feeder711/Batch/SM_FeederOre_%02d' % (i if reuse is None else reuse)
    rec = {'id': i, 'asset': asset, 'localOriginUeCm': rest[i].tolist(), 'startUeCm': next(L['startUeCm'] for L in OL['lumps'] if int(L['id']) == i), 'faces': 8, 'reuseOf': reuse}
    if reuse is None:
        dw = os.path.join(WR, nm); df = os.path.join(FINAL, 'batch', nm); os.makedirs(dw, exist_ok=True); op = os.path.join(dw, nm + '.obj')
        lines = ['g stream']
        for j, tri in enumerate(loc / 100.0):
            lines += ['v %.8f %.8f %.8f' % tuple(v) for v in tri]; lines.append('f %d %d %d' % (3 * j + 1, 3 * j + 2, 3 * j + 3))
        open(op, 'w', encoding='ascii', newline='\n').write('\n'.join(lines) + '\n')
        back, bg = tri_obj(op); rt = max(rt, float(np.abs(back * 100 + rest[i] - stones[i] * 100).max())); assert list(bg) == ['stream'] * 8
        uvinfo = write_uv(dw, df, os.path.join(df, nm + '.obj'), sha(op), uvl)
        write_input(dw, {'asset': asset, 'obj': {'path': os.path.join(df, nm + '.obj'), 'sha256': sha(op)}, 'uv0': uvinfo, 'placementCm': rest[i].tolist(),
                         'scale': 100, 'groups': {'stream': 0}, 'materials': [OL['material']], 'slots': ['Ore'], 'counts': [8], 'faces': 8})
        assets.append({'name': nm, 'asset': asset, 'dir': 'batch/' + nm, 'faces': 8, 'counts': [8], 'localOriginUeCm': rest[i].tolist()})
        rec['dir'] = 'batch/' + nm; rec['objSHA'] = sha(op)
    table.append(rec)
chk['oreObjRoundTripMaxCornerErrorCm'] = rt
json.dump({'importOrder': assets, 'importer': 'Tools/RockStation613/bin_bridge_asset.py (WF711_FEEDER=1, WF711_ATLAS=1, WF711_SPLIT=batch, WF711_BATCH=<work copy of the asset dir>)'}, open(os.path.join(WR, 'batch.json'), 'w'), indent=1)
json.dump({'basis': OL['basis'], 'material': OL['material'], 'stones': table}, open(os.path.join(WR, 'ore-table.json'), 'w'), indent=1)
with open(os.path.join(WR, 'ore-table.csv'), 'w', encoding='utf-8', newline='\n') as fcsv:
    fcsv.write('id,asset,localOriginUeCm_x,localOriginUeCm_y,localOriginUeCm_z,faces,reuseOf\n')
    for r in table: fcsv.write('%d,%s,%.2f,%.2f,%.2f,%d,%s\n' % (r['id'], r['asset'], *r['localOriginUeCm'], r['faces'], '' if r['reuseOf'] is None else r['reuseOf']))
chk['sources'] = {'fixedObj': [FX, FU['objSHA']], 'fixedUv': sha(os.path.join(BD, 'fixed-uv.json')), 'oreLocal': sha(os.path.join(BD, 'ore-local.json')), 'splashObj': SP['obj']['sha256'], 'unrealStreamFall': sha(UJ)}
chk['assets'] = len(assets); chk['fixedSlotCounts'] = counts
json.dump(chk, open(os.path.join(WR, 'checks.json'), 'w'), indent=1); print('BATCH_OK', json.dumps({k: v for k, v in chk.items() if k != 'sources'}))
