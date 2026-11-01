# ART-WORLD-03 P1 integration prep (Claude, MAIN280): read-only delivery check of prep-p1-integration/. Writes nothing but its report
# (outside every package). Every check runs; exit 1 if any fails. Checks:
#   package    every file matches SHA256SUMS, no extra file; manifest data hashes match
#   flags      formalLod / unrealVerified / gpuVerified / installed false; MAIN280 still holds the formal package and replacement
#   refs       every referenced path exists with its SHA-256; the four frozen packages verify file by file and equal their pins
#   assembly   8 chunks x 3 LODs re-read from the FBX: model, slot order, triangles per slot, vertices, bounds (1 mm), identity
#              transform, NoCollision, union box, unified slots; replaced P0 piece SHA
#   slots      every slot has an MI entry with matching per-mesh counts; no MI_W03_HaulRoad; installed MIs: asset path and .uasset
#              SHA; new MIs: not installed, MAIN274 isolated-host SHA; DumpRock only on Near_NE; section -> slot maps consistent
#   lod        thresholds / scaling / hysteresis / distance / fallback equal MAIN277; boxes equal the assembly; distances and LOD at
#              the pad eye and P0 keyframes recomputed (all LOD0); measured px <= 1 at every scaled threshold; earliest 1 px
#              distance below the threshold; MAIN280 values 0.536 / 0.923 quoted exactly
#   scene      installed AGP005B pieces equal the import plan (asset, SHA, slots); load range statement unchanged in both files
# --mutate CASE tampers the loaded data in memory (sha | slot | haulroad | lod | view | flag | bounds | scene); each must fail.
# Usage: python w03int_check.py --package <prep-p1-integration> --report <json outside the packages> [--mutate CASE] [--module DIR]
import sys, os, json, math, hashlib, argparse, struct
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--package', required=True); ap.add_argument('--report', required=True); ap.add_argument('--mutate', default='none')
ap.add_argument('--module', help='ART-WORLD-03 folder holding the frozen packages (default: the folder above --package)'); A = ap.parse_args()
PKG = os.path.realpath(A.package); M = os.path.realpath(A.module) if A.module else os.path.dirname(PKG); ROOT = os.path.realpath(os.path.join(M, '..', '..', '..', '..'))
P0, PREP, MAT, R2 = (os.path.join(M, d) for d in ('staging-p0', 'prep-p1', 'staging-p1-material-sample', 'candidate-p1-terrain-r2'))
REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
under = lambda d, p: os.path.normcase(os.path.commonpath([os.path.realpath(d), p])) == os.path.normcase(os.path.realpath(d))
if any(under(d, REP) for d in (PKG, P0, PREP, MAT, R2)):
    raise SystemExit('the report must be written outside the packages')
sys.path.insert(0, os.path.join(R2, 'source')); sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03p1_fbx_tangents as FT, w03p1_projection as PJ
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); load = lambda p: json.load(open(p, encoding='utf-8')); R = []
AC = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts')


def chk(name, ok, detail):
    R.append({'check': name, 'ok': bool(ok), 'detail': detail}); print('%-9s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False, default=str)[:300]), flush=True)


def sums(d):
    rows = [l.split('  ', 1) for l in open(os.path.join(d, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
    files = {os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/') for dp, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS'}
    return sha(os.path.join(d, 'SHA256SUMS')), [p for h, p in rows if not os.path.isfile(os.path.join(d, p)) or sha(os.path.join(d, p)) != h], sorted(files - {p for _, p in rows})


def val(raw):
    return struct.unpack_from({'L': '<q', 'I': '<i'}[chr(raw[0])], raw, 1)[0]


def sval(raw):
    return raw[5:5 + struct.unpack_from('<I', raw, 1)[0]]


def fbx_info(path):
    f = FT.parse(open(path, 'rb').read()); g = FT.basis(f); top = f['top']; objs = FT.find(top, 'Objects')[0][2]; models = FT.find(objs, 'Model')
    mid = val(models[0][1][0]); mats = {val(m[1][0]): sval(m[1][1]).split(b'\x00')[0].decode() for m in FT.find(objs, 'Material')}
    order = [mats[val(c[1][1])] for c in FT.find(FT.find(top, 'Connections')[0][2], 'C') if val(c[1][2]) == mid and val(c[1][1]) in mats]
    mi = FT.arr(FT.find(FT.find(g['geo'][2], 'LayerElementMaterial')[0][2], 'Materials')[0][1][0])[0]; nt = len(g['cv']) // 3
    if len(mi) != nt:
        mi = np.full(nt, mi[0])
    V = g['V']; B = np.c_[-V[:, 1], V[:, 0], V[:, 2]]
    return {'models': len(models), 'model': sval(models[0][1][1]).split(b'\x00')[0].decode(), 'slots': order, 'tps': {s: int((mi == i).sum()) for i, s in enumerate(order)},
            'triangles': nt, 'vertices': len(V), 'lo': B.min(0), 'hi': B.max(0)}


D = os.path.join(PKG, 'data'); MF = load(os.path.join(PKG, 'manifest.json'))
IX, SL, LM, RF = (load(os.path.join(D, n)) for n in ('assembly-index.json', 'material-slots.json', 'lod-metadata.json', 'source-refs.json'))
C80, C77 = load(os.path.join(AC, 'ART-WORLD-03-terrain-r2-main280.json')), load(os.path.join(AC, 'ART-WORLD-03-terrain-trial-main277.json'))
# ---- tampering (negative controls), in memory only
mu = A.mutate
if mu == 'sha':
    RF['refs'][[r['role'] for r in RF['refs']].index('r2 FBX')]['sha256'] = '0' * 64; IX['terrain'][0]['lods'][0]['sha256'] = '0' * 64
elif mu == 'slot':
    l0 = [t for t in IX['terrain'] if t['staticMesh'] == 'SM_W03_Near_NE'][0]['lods'][0]; l0['slots'] = [s if s != 'MI_W03_DumpRock' else 'MI_W01_MinePitRock' for s in l0['slots']]
elif mu == 'haulroad':
    for t in IX['terrain']:
        for l_ in t['lods']:
            l_['slots'] = ['MI_W03_HaulRoad' if s == 'MI_AGP005B_VHaulRoad' else s for s in l_['slots']]
            l_['trianglesPerSlot'] = {('MI_W03_HaulRoad' if s == 'MI_AGP005B_VHaulRoad' else s): n for s, n in l_['trianglesPerSlot'].items()}
elif mu == 'lod':
    LM['rule']['thresholdsM']['LOD1'] = 25000.0
elif mu == 'view':
    LM['chunks']['SM_W03_Near_SW']['lodAtViews']['padEye'] = 1
elif mu == 'flag':
    MF['flags']['installed'] = True
elif mu == 'bounds':
    LM['chunks']['SM_W03_Far_W']['boxUnionB'][1][2] += 1.0
elif mu == 'scene':
    SL['sceneMaterials']['MI_AGP005B_VPond']['native']['uassetSha256'] = '0' * 64
elif mu != 'none':
    raise SystemExit('unknown --mutate case %s' % mu)
# ---- package
h, bad, extra = sums(PKG); dh = {n: sha(os.path.join(D, n)) for n in sorted(os.listdir(D))}
rows = sum(1 for l in open(os.path.join(PKG, 'SHA256SUMS'), encoding='utf-8') if l.strip()); total = sum(len(fs) for _, _, fs in os.walk(PKG))
cnt = MF['counts']['payloadFiles'] == rows and MF['counts']['totalFilesWithSHA256SUMS'] == total == rows + 1
chk('package', not bad and not extra and dh == MF['data'] and cnt, {'SHA256SUMS': h, 'payloadFiles': rows, 'totalFiles': total, 'countsMatchManifest': cnt, 'bad': bad, 'extra': extra,
                                                                      'dataHashesMatchManifest': dh == MF['data']})
# ---- flags
fl = MF['flags']
chk('flags', fl.get('deliveryPrepOnly') is True and not any(fl.get(k) for k in ('formalLod', 'unrealVerified', 'gpuVerified', 'installed'))
    and C80['formalLodPackageHeld'] is True and C80['formalTerrainReplacementAllowed'] is False and 'held' in IX['status'], {'flags': fl, 'MAIN280held': C80['formalLodPackageHeld'], 'replacementAllowed': C80['formalTerrainReplacementAllowed']})
# ---- refs
miss = [r['path'] for r in RF['refs'] if not os.path.isfile(os.path.join(ROOT, r['path'])) or sha(os.path.join(ROOT, r['path'])) != r['sha256']]
fz = {os.path.basename(d): sums(d) for d in (P0, PREP, MAT, R2)}
chk('refs', not miss and all(not b and not e for _, b, e in fz.values()) and {k: v[0] for k, v in fz.items()} == MF['frozen'],
    {'refs': len(RF['refs']), 'mismatch': miss[:6], 'frozen': {k: v[0] for k, v in fz.items()}, 'frozenBadOrExtra': {k: v[1] + v[2] for k, v in fz.items() if v[1] or v[2]}})
# ---- assembly
P0P = {p['unit']: p for p in load(os.path.join(P0, 'manifest.json'))['pieces']}; errs = []; FI = {}
for t in IX['terrain']:
    u = t['staticMesh']; los, his = [], []
    if t['pivot_ue_cm'] != [0, 0, 0] or t['rotation_ue'] != [0, 0, 0] or t['scale'] != [1, 1, 1] or t['collision'] != 'NoCollision':
        errs.append('%s transform / collision' % u)
    if t['replacesP0']['sha256'] != P0P[u]['sha256']:
        errs.append('%s replaced P0 SHA' % u)
    for l_ in t['lods']:
        p = os.path.join(ROOT, l_['fbx']); fi = FI[(u, l_['lod'])] = fbx_info(p); los.append(fi['lo']); his.append(fi['hi'])
        bd = max(float(np.abs(np.array(l_['boundsB'][0]) - fi['lo']).max()), float(np.abs(np.array(l_['boundsB'][1]) - fi['hi']).max()))
        if sha(p) != l_['sha256'] or fi['models'] != 1 or fi['model'] != u or fi['slots'] != l_['slots'] or fi['tps'] != l_['trianglesPerSlot'] \
                or fi['triangles'] != l_['triangles'] or fi['vertices'] != l_['vertices'] or bd > 1e-3 or not set(l_['slots']) <= set(t['unifiedSlots']):
            errs.append('%s LOD%d' % (u, l_['lod']))
    ub = max(float(np.abs(np.array(t['boxUnionB'][0]) - np.min(los, 0)).max()), float(np.abs(np.array(t['boxUnionB'][1]) - np.max(his, 0)).max()))
    if ub > 1e-3 or sorted(l_['lod'] for l_ in t['lods']) != [0, 1, 2]:
        errs.append('%s union box / LOD set' % u)
chk('assembly', not errs and len(IX['terrain']) == 8, {'chunks': len(IX['terrain']), 'fbx': sum(len(t['lods']) for t in IX['terrain']), 'errors': errs})
# ---- slots
mats = SL['materials']; serr = []; used = {}
for t in IX['terrain']:
    for l_ in t['lods']:
        for s, n in l_['trianglesPerSlot'].items():
            used.setdefault(s, {}).setdefault(t['staticMesh'], {})['LOD%d' % l_['lod']] = n
    pm = SL['perMesh'][t['staticMesh']]
    if pm['unifiedSlots'] != t['unifiedSlots'] or any(pm['lodSectionToUnifiedSlot']['LOD%d' % l_['lod']] != {s: t['unifiedSlots'].index(s) for s in l_['slots']} for l_ in t['lods'] if all(s in t['unifiedSlots'] for s in l_['slots'])):
        serr.append('%s section map' % t['staticMesh'])
for s, u_ in used.items():
    if s not in mats or mats[s]['usedBy'] != u_:
        serr.append('%s entry / counts' % s)
a274 = load(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'MiningMaterials274-20261031', 'native-20261031-213640-1d70c730', 'assets.json'))
for s, m in mats.items():
    nv = m['native']
    if nv['installed']:
        if nv['productionAsset'] != '/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/' + s or sha(os.path.join(ROOT, nv['uasset'])) != nv['uassetSha256']:
            serr.append('%s installed asset' % s)
    elif nv['productionAsset'] is not None or a274.get(nv['isolatedHost']['asset'].replace('/', '\\')) != nv['isolatedHost']['sha256']:
        serr.append('%s isolated-host asset' % s)
kept = {p['unit']: p for p in IX['sceneContext']['p0Kept']}; scene_used = {}
for u in kept:
    for s, n in P0P[u]['triangleSlots'].items():
        scene_used.setdefault(s, {})[u] = n
for s, m in SL['sceneMaterials'].items():
    nv = m['native']
    if not nv['installed'] or nv['productionAsset'] != '/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/' + s or sha(os.path.join(ROOT, nv['uasset'])) != nv['uassetSha256']:
        serr.append('scene %s installed asset' % s)
if {s: m['usedBy'] for s, m in SL['sceneMaterials'].items()} != scene_used or any(kept[u]['sha256'] != P0P[u]['sha256'] or kept[u]['slots'] != P0P[u]['slots'] for u in kept):
    serr.append('scene pieces / slots')
hr = 'MI_W03_HaulRoad' in used or 'MI_W03_HaulRoad' in mats or 'MI_W03_HaulRoad' in SL['sceneMaterials']
road = mats.get('MI_AGP005B_VHaulRoad', {}).get('native', {}).get('installed') is True
dump = set(used.get('MI_W03_DumpRock', {})) == {'SM_W03_Near_NE'}
chk('slots', not serr and not hr and road and dump, {'terrainMaterials': sorted(mats), 'sceneMaterials': sorted(SL['sceneMaterials']), 'errors': serr, 'haulRoadUsed': hr,
                                                     'roadsOnInstalledVHaulRoad': road, 'dumpRockOnlyNearNE': dump})
# ---- lod
rule, FL = LM['rule'], C77['decisions']['farLod']; lerr = []
if rule['thresholdsM'] != {'LOD1': 30000.0, 'LOD2': 100000.0} or {s['lod']: s['referenceMinDistanceM'] for s in FL['switches']} != {1: 30000, 2: 100000}:
    lerr.append('thresholds')
for k in ('scaling', 'distanceMeasure', 'hysteresis', 'fallback', 'reference'):
    if rule[k] != FL[k]:
        lerr.append('rule.' + k)
if not any('E281-N01' in s and 'keep the current LOD' in s for s in rule['selection']) or set(LM['measurementNotes'].get('errata', {})) != {'E281-N01', 'E281-N02', 'E281-N03'}:
    lerr.append('MAIN281 errata')
KF = load(os.path.join(P0, 'data', 'keyframes.json'))['keyframes']; views = {'padEye': (np.array([0.0, 0.0, K.GG + 1.7]), 52.0)}
views.update({f['id']: (np.array(f['cameraB'], float), float(f.get('hfovDeg', 52.0))) for f in KF}); TH = {1: 30000.0, 2: 100000.0}; worst = 0.0
for t in IX['terrain']:
    u = t['staticMesh']; c = LM['chunks'][u]; lo, hi = np.array(c['boxUnionB'][0]), np.array(c['boxUnionB'][1])
    if c['boxUnionB'] != t['boxUnionB']:
        lerr.append('%s box differs from the assembly' % u)
    for v, (p, hf) in views.items():
        d = float(PJ.box_dist(p[None, :], lo, hi)[0]); s = PJ.scale(hf, 1920); want = 0 if d < TH[1] * s else (1 if d < TH[2] * s else 2)
        if c['lodAtViews'].get(v) != want or want != 0 or abs(c['viewDistancesM'].get(v, -1) - d) > 0.1:
            lerr.append('%s view %s' % (u, v))
    for r in c['lods']:
        px = max(x['px'] for x in r['measuredPxAtThreshold']['perSetup']); worst = max(worst, px)
        if px > 1.0 or len(r['measuredPxAtThreshold']['perSetup']) != 6 or r['earliest1pxDistanceM'] is None or r['earliest1pxDistanceM'] > TH[r['lod']] or r['switchFromM'] != TH[r['lod']]:
            lerr.append('%s LOD%d measurement' % (u, r['lod']))
mn = LM['measurementNotes']
if mn['independentTriangleEdges0536']['px'] != C80['gpuScope']['independentTriangleEdgesMaxPx'] or mn['unrealRequestedPoint0923']['px'] != C80['gpuScope']['projectionDeltaPx'] or '0.46' not in mn['rasterSkyline046']:
    lerr.append('MAIN280 quotes')
chk('lod', not lerr, {'errors': lerr[:10], 'worstMeasuredPx': worst})
# ---- scene
IP = load(os.path.join(ROOT, 'Starship-Unreal-Lab', 'SourceData', 'SurfacePorts162', 'import-plan.json')); MINE = {p['name']: p for p in [x for x in IP['ports'] if x['id'] == 'mine_surface'][0]['pieces']}
sc = IX['sceneContext']['installedAGP005B']
scerr = [p['name'] for p in sc if p['name'] not in MINE or p['asset'] != MINE[p['name']]['asset'] or p['fbxSha256'] != MINE[p['name']]['sha256'] or p['slots'] != MINE[p['name']]['slots']]
chk('scene', not scerr and len(sc) == len(MINE) and IX['loadRange'] == LM['loadRange'] and 'unchanged' in IX['loadRange'] and 'replacementRule' in IX['sceneContext'],
    {'installedPieces': len(sc), 'mismatch': scerr, 'loadRangeUnchanged': IX['loadRange'] == LM['loadRange']})
ok = all(r['ok'] for r in R)
json.dump({'package': os.path.basename(PKG), 'mutate': mu, 'ok': ok, 'checks': R}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03INT_CHECK', 'OK' if ok else 'FAILED', [r['check'] for r in R if not r['ok']], flush=True)
sys.exit(0 if ok else 1)
