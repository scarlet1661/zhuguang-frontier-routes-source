# ART-WORLD-03 P1 integration prep (Claude, MAIN280): builds the read-only delivery-preparation folder prep-p1-integration/ for the
# complete mine scene - assembly index, actual material slot names -> material instances, LOD metadata by nearest bounding-box
# distance, and SHA references for every source file and resource. Reuses the frozen r2 package (a65e111 / run-15 geometry,
# commit f6fdcd0) and the delivered textures by path + SHA; nothing is regenerated, copied, re-reduced or installed. Fail-stop:
#   1 guard      the target is new and outside every frozen package and this kit
#   2 frozen     staging-p0, prep-p1, staging-p1-material-sample, candidate-p1-terrain-r2 match their SHA256SUMS and the pins
#   3 contracts  MAIN269 / 271 / 274 / 277 / 280 read; MAIN280: no blocking repair, formal package held, replacement not allowed
#   4 index      24 FBX of the r2 package: model, actual slot order, triangles per slot, vertices, bounds (B and UE cm); the P0
#                paint / refs and the installed AGP005B pieces as scene context (paths + SHA only)
#   5 slots      slot -> MI: delivered sample definitions + texture SHA, installed AGP005B MIs (asset path + .uasset SHA, read
#                only), MAIN274 isolated-host assets; DumpRock on dump faces, installed VHaulRoad on roads, no MI_W03_HaulRoad
#   6 lod        per chunk: box over all three LODs, height change vs LOD0 on the check rasters (near 1 m, far 8 m), measured
#                worst projected px at the scaled thresholds (42 / 52 / 76 deg x 720p / 1080p), the earliest 1 px distance at the
#                reference setup (actual projection, bisection), distances and LOD at the pad eye and the P0 keyframes
#   7 refs       every input with path and SHA-256
#   8 package    README, source/ (this kit), manifest, SHA256SUMS, re-read
# Usage: python w03int_build.py --readme <README.md> --out <new dir>
import sys, os, json, math, hashlib, shutil, argparse, struct
import numpy as np
KIT = os.path.dirname(os.path.realpath(__file__)); M = os.path.dirname(KIT); ROOT = os.path.realpath(os.path.join(M, '..', '..', '..', '..'))
P0, PREP, MAT, R2 = (os.path.join(M, d) for d in ('staging-p0', 'prep-p1', 'staging-p1-material-sample', 'candidate-p1-terrain-r2'))
PINS = {'staging-p0': 'd9e6c04315d528c1dfa86cad5fa43518930d13b3561b859e298cd7dcd8d08de0', 'prep-p1': 'eba62e775842284380fe27bfa6eb24ae1fb6c3cc993e3691dba98f602b6d985c',
        'staging-p1-material-sample': '0862c1ee0980721141c39b05ea301035ff275a610138b0eafb686bb799f4bf58',
        'candidate-p1-terrain-r2': '15645308bf5681717b2bcbd5cd575b2a95f1418b4edbe46f2bcb8fe76aa18916'}
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); AC = os.path.join(LAB, 'Docs', 'ArtContracts'); EV = os.path.join(LAB, 'Automation', 'Evidence')
CONTRACTS = {'MAIN269': 'ART-WORLD-03-mining-surroundings-main269.json', 'MAIN271': 'ART-WORLD-03-P1-prep-main271.json', 'MAIN274': 'ART-WORLD-03-material-sample-main274.json',
             'MAIN277': 'ART-WORLD-03-terrain-trial-main277.json', 'MAIN280': 'ART-WORLD-03-terrain-r2-main280.json', 'MAIN281': 'ART-WORLD-03-candidate-r2-main281-review.json'}
EVIDENCE = {'MAIN274 review': os.path.join(EV, 'MiningMaterials274-20261031', 'review.json'),
            'MAIN274 isolated-host assets': os.path.join(EV, 'MiningMaterials274-20261031', 'native-20261031-213640-1d70c730', 'assets.json'),
            'MAIN277 review': os.path.join(EV, 'MiningTrial277-20261031', 'review.json'), 'MAIN280 review': os.path.join(EV, 'MiningTrial280-20261101', 'review.json'),
            'MAIN280 native basis': os.path.join(EV, 'MiningTrial280-20261101', 'native-basis.json'),
            'MAIN280 independent silhouette': os.path.join(EV, 'MiningTrial280-20261101', 'independent-silhouette.json'),
            'MAIN280 GPU review': os.path.join(EV, 'MiningTrial280-20261101', 'gpu-review.json'), 'MAIN281 review': os.path.join(EV, 'MiningPackage281-20261101', 'review.json')}
IMPORT_PLAN = os.path.join(LAB, 'SourceData', 'SurfacePorts162', 'import-plan.json'); ASSET_ROOT_MI = '/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/'
MI_DIR = os.path.join(LAB, 'Content', 'Wayfarer', 'Runtime', 'SurfacePorts162', 'AGP005B', 'Materials')
ap = argparse.ArgumentParser(); ap.add_argument('--readme', required=True); ap.add_argument('--out', required=True); A = ap.parse_args(); OUT = os.path.realpath(A.out)
sys.path.insert(0, os.path.join(R2, 'source')); sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, w03p1_fbx_tangents as FT, w03p1_projection as PJ
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(os.path.realpath(p), ROOT).replace(os.sep, '/')
under = lambda d, p: os.path.normcase(os.path.commonpath([os.path.realpath(d), p])) == os.path.normcase(os.path.realpath(d))
load = lambda p: json.load(open(p, encoding='utf-8'))
SETUPS = [(h, w) for h in (42.0, 52.0, 76.0) for w in (1280, 1920)]; NEAR = ['SM_W03_Near_SW', 'SM_W03_Near_SE', 'SM_W03_Near_NW', 'SM_W03_Near_NE']
FAR = ['SM_W03_Far_S', 'SM_W03_Far_E', 'SM_W03_Far_N', 'SM_W03_Far_W']


def need(ok, what):
    if not ok:
        raise SystemExit('build stopped: %s' % what)
    print('OK', what, flush=True)


def sums(d):
    rows = [l.split('  ', 1) for l in open(os.path.join(d, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
    files = {os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/') for dp, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS'}
    return sha(os.path.join(d, 'SHA256SUMS')), [p for h, p in rows if not os.path.isfile(os.path.join(d, p)) or sha(os.path.join(d, p)) != h], sorted(files - {p for _, p in rows})


def ue_box(lo, hi):                                     # B frame metres -> UE cm (x = B.y, y = B.x)
    return [[round(100 * lo[1], 2), round(100 * lo[0], 2), round(100 * lo[2], 2)], [round(100 * hi[1], 2), round(100 * hi[0], 2), round(100 * hi[2], 2)]]


def val(raw):
    return struct.unpack_from({'L': '<q', 'I': '<i'}[chr(raw[0])], raw, 1)[0]


def sval(raw):
    return raw[5:5 + struct.unpack_from('<I', raw, 1)[0]]


def fbx_info(path):
    """model name, materials in the model's connection order (= slot names), triangles per slot, B-frame vertices and faces"""
    f = FT.parse(open(path, 'rb').read()); g = FT.basis(f); top = f['top']; objs = FT.find(top, 'Objects')[0][2]; models = FT.find(objs, 'Model')
    need(len(models) == 1, '%s holds one model' % os.path.basename(path))
    mid = val(models[0][1][0]); mats = {val(m[1][0]): sval(m[1][1]).split(b'\x00')[0].decode() for m in FT.find(objs, 'Material')}
    order = [mats[val(c[1][1])] for c in FT.find(FT.find(top, 'Connections')[0][2], 'C') if val(c[1][2]) == mid and val(c[1][1]) in mats]
    mi = FT.arr(FT.find(FT.find(g['geo'][2], 'LayerElementMaterial')[0][2], 'Materials')[0][1][0])[0]; nt = len(g['cv']) // 3
    if len(mi) != nt:                                    # MappingInformationType AllSame
        mi = np.full(nt, mi[0])
    V = g['V']; B = np.c_[-V[:, 1], V[:, 0], V[:, 2]]
    return {'model': sval(models[0][1][1]).split(b'\x00')[0].decode(), 'slots': order, 'trianglesPerSlot': {s: int((mi == i).sum()) for i, s in enumerate(order)},
            'triangles': nt, 'vertices': len(V), 'B': B, 'F': g['cv'].reshape(-1, 3).astype(np.int64), 'zeroTangents': FT.stats(g)['zeroTangents']}


# ---- 1 guard, 2 frozen, 3 contracts
need(not os.path.exists(OUT) and not any(under(d, OUT) for d in (P0, PREP, MAT, R2, KIT)), 'target %s is new and outside the frozen packages and the kit' % os.path.basename(OUT))
FZ = {os.path.basename(d): sums(d) for d in (P0, PREP, MAT, R2)}
need(all(not b and not e for _, b, e in FZ.values()) and {k: v[0] for k, v in FZ.items()} == PINS, 'four frozen packages unchanged and equal to their pins')
C = {k: load(os.path.join(AC, v)) for k, v in CONTRACTS.items()}; C80, C77 = C['MAIN280'], C['MAIN277']
need(all(C[k]['blockingAuthorRepairs'] == [] and C[k]['formalLodPackageHeld'] is True and C[k]['formalTerrainReplacementAllowed'] is False for k in ('MAIN280', 'MAIN281'))
     and C['MAIN281']['packageSha256sums'] == PINS['candidate-p1-terrain-r2'], 'MAIN280 / MAIN281: no blocking repair, formal LOD package held, no replacement, r2 package pin')
need(all(os.path.isfile(p) for p in list(EVIDENCE.values()) + [IMPORT_PLAN]), 'evidence receipts and the installed import plan present')
FL = C77['decisions']['farLod']; TH = {s['lod']: float(s['referenceMinDistanceM']) for s in FL['switches']}; need(TH == {1: 30000.0, 2: 100000.0}, 'MAIN277 thresholds 30 / 100 km')
R2M, P0M, MATM, IP = load(os.path.join(R2, 'manifest.json')), load(os.path.join(P0, 'manifest.json')), load(os.path.join(MAT, 'manifest.json')), load(IMPORT_PLAN)
MP = load(os.path.join(MAT, 'params', 'material_params.json')); KF = load(os.path.join(P0, 'data', 'keyframes.json'))['keyframes']
MINE = [p for p in IP['ports'] if p['id'] == 'mine_surface'][0]; A274 = load(EVIDENCE['MAIN274 isolated-host assets'])
# ---- 4 index (+ per-chunk surfaces for 6)
P0P = {p['unit']: p for p in P0M['pieces']}; R2F = {e['file']: e for e in R2M['fbx']}; terrain, info = [], {}
for unit in NEAR + FAR:
    lods = []
    for lod in (0, 1, 2):
        rf = 'fbx/%s_LOD%d.fbx' % (unit, lod); p = os.path.join(R2, rf); fi = fbx_info(p); info[(unit, lod)] = fi; lo, hi = fi['B'].min(0), fi['B'].max(0)
        need(fi['model'] == unit and sha(p) == R2F[rf]['sha256'] and fi['triangles'] == R2F[rf]['triangles'] and fi['zeroTangents'] == 0, '%s LOD%d model / SHA / triangles / tangents' % (unit, lod))
        lods.append({'lod': lod, 'fbx': rel(p), 'sha256': R2F[rf]['sha256'], 'model': fi['model'], 'triangles': fi['triangles'], 'vertices': fi['vertices'], 'slots': fi['slots'],
                     'trianglesPerSlot': fi['trianglesPerSlot'], 'boundsB': [np.round(lo, 3).tolist(), np.round(hi, 3).tolist()], 'boundsUEcm': ue_box(lo, hi)})
    allB = np.vstack([info[(unit, k)]['B'] for k in (0, 1, 2)]); lo, hi = allB.min(0), allB.max(0); unified = []
    for l_ in lods:
        unified += [s for s in l_['slots'] if s not in unified]
    terrain.append({'staticMesh': unit, 'group': P0P[unit]['group'], 'lods': lods, 'unifiedSlots': unified, 'boxUnionB': [np.round(lo, 3).tolist(), np.round(hi, 3).tolist()],
                    'boxUnionUEcm': ue_box(lo, hi), 'pivot_ue_cm': [0, 0, 0], 'rotation_ue': [0, 0, 0], 'scale': [1, 1, 1], 'collision': 'NoCollision',
                    'replacesP0': {'fbx': rel(os.path.join(P0, P0P[unit]['fbx'])), 'sha256': P0P[unit]['sha256'], 'triangles': P0P[unit]['triangles']},
                    'assetPath': None, 'assetPathNote': 'production path is Codex\'s decision at installation; MAIN274 isolated host used /Game/Mining274/Terrain/' + unit})
reuse = {r['name']: r for r in P0M['reuse']}
context = {'p0Kept': [{'unit': u, 'group': P0P[u]['group'], 'fbx': rel(os.path.join(P0, P0P[u]['fbx'])), 'sha256': P0P[u]['sha256'], 'triangles': P0P[u]['triangles'], 'slots': P0P[u]['slots'],
                       'collision': 'NoCollision', 'note': 'P0 piece used as delivered (single LOD); paint gap over all three terrain LODs passed the r2 lodcheck (paintGap)' if u == 'SM_W03_GroundPaint'
                       else 'P0 piece used as delivered (single LOD); stands on the near chunks, which keep LOD0 within 30 km'} for u in ('SM_W03_GroundPaint', 'SM_W03_NearRefs')],
           'installedAGP005B': [{'name': p['name'], 'asset': p['asset'], 'fbxSha256': p['sha256'], 'slots': p['slots'], 'collision': p['collision'],
                                 'proposedState': reuse[p['name']]['proposedState'], 'note': reuse[p['name']]['note']} for p in MINE['pieces']],
           'replacementRule': 'VistaGround (base polygon) and VistaRidges are replaced by the W03 terrain only when formal replacement is released (MAIN280: formalTerrainReplacementAllowed = false); until then the installed pieces stay and nothing here is placed'}
for r_ in context['installedAGP005B']:
    need(r_['fbxSha256'] == reuse[r_['name']]['sha256'], 'installed %s SHA equals the P0 reuse record' % r_['name'])
INDEX = {'schema': 'w03-p1-integration/assembly/1', 'scene': 'mine_surface', 'task': 'MAIN280', 'status': 'delivery preparation only; not installed; formal LOD package and terrain replacement held',
         'frame': P0M['frame'], 'import': {'format': 'FBX 7400 binary, one model per file', 'units': 'raw metres, UnitScaleFactor 100 (UE cm = 100 x)', 'pivot_ue_cm': [0, 0, 0], 'rotation_ue': [0, 0, 0],
                                            'scale': [1, 1, 1], 'lodScheme': 'traditional LOD0 / LOD1 / LOD2 in one static mesh per chunk, LOD1 / LOD2 from their own FBX (MAIN271 Q1; no Nanite)',
                                            'normalsAndTangents': C77['decisions']['importBasis']['precision'], 'collision': 'NoCollision: no UCX, no auto convex, no complex-as-simple (MAIN271 Q5)',
                                            'lodSelection': 'see lod-metadata.json (nearest bounding-box distance, not UE screen size)'},
         'loadRange': 'unchanged: the existing mine_surface scene lifecycle decides residency; LOD selection never loads, unloads or keeps a chunk resident (MAIN277 fallback, MAIN280 keepGeometryAndEnvironment)',
         'terrain': terrain, 'sceneContext': context,
         'unchanged': ['P0 pit position', 'MAIN257 sun', 'NoCollision', 'port pad', 'routes, doors, stairs, cargo, gameplay', 'existing scene load lifecycle', 'frozen packages', 'saves, Unity, Unreal production']}
# ---- 5 slots
used = {}
for t in terrain:
    for l_ in t['lods']:
        for s, n in l_['trianglesPerSlot'].items():
            used.setdefault(s, {}).setdefault(t['staticMesh'], {})['LOD%d' % l_['lod']] = n
need('MI_W03_HaulRoad' not in used, 'no terrain slot uses MI_W03_HaulRoad')
need(set(used.get('MI_W03_DumpRock', {})) == {'SM_W03_Near_NE'}, 'MI_W03_DumpRock only on the dump chunk Near_NE')
texsha = {t['file']: t['sha256'] for t in MATM['textures']}; mats = {}
for name in sorted(used):
    if name in MP['materials'] and name != 'reuse':
        st = 'Regolith' if MP['materials'][name]['textures'].startswith('Regolith') else 'Rock'; tx = ['textures/T_W03_%s_%s.png' % (st, c) for c in ('BC', 'N', 'ORM')]
        need(all(sha(os.path.join(MAT, f)) == texsha[f] for f in tx), '%s textures match the frozen sample' % name)
        key = 'Content\\Mining274\\Materials\\%s.uasset' % name
        mats[name] = {'kind': 'new textured MI from the delivered material sample (not installed)', 'textureSet': st,
                      'definition': {'path': rel(os.path.join(MAT, 'params', 'material_params.json')), 'sha256': sha(os.path.join(MAT, 'params', 'material_params.json')), 'key': 'materials.' + name},
                      'textures': [{'path': rel(os.path.join(MAT, f)), 'sha256': texsha[f]} for f in tx],
                      'native': {'installed': False, 'productionAsset': None, 'isolatedHost': {'asset': key.replace('\\', '/'), 'sha256': A274[key], 'parent': 'Content/Mining274/Materials/M_W03_Surface.uasset',
                                                                                                 'evidence': rel(EVIDENCE['MAIN274 isolated-host assets'])}},
                      'needsValidTangents': True}
    elif name in MP['materials']['reuse']:
        ua = os.path.join(MI_DIR, name + '.uasset'); need(os.path.isfile(ua) and name in MINE['materials'], 'installed %s present' % name)
        mats[name] = {'kind': 'installed AGP005B flat MI, reused unchanged', 'use': MP['materials']['reuse'][name],
                      'definition': {'path': rel(IMPORT_PLAN), 'sha256': sha(IMPORT_PLAN), 'key': 'ports[mine_surface].materials.' + name, 'value': MINE['materials'][name]},
                      'native': {'installed': True, 'productionAsset': ASSET_ROOT_MI + name, 'uasset': rel(ua), 'uassetSha256': sha(ua)}, 'needsValidTangents': False}
    else:
        need(False, 'slot %s is neither a delivered nor a reuse MI' % name)
    mats[name]['usedBy'] = used[name]; mats[name]['trianglesAllLods'] = sum(sum(v.values()) for v in used[name].values())
scene_mats = {}                                          # the installed AGP005B MIs on the P0 paint / refs pieces kept in the scene
for p in context['p0Kept']:
    for name, n in P0P[p['unit']]['triangleSlots'].items():
        ua = os.path.join(MI_DIR, name + '.uasset'); need(name in MINE['materials'] and os.path.isfile(ua), 'scene slot %s is an installed AGP005B MI' % name)
        e = scene_mats.setdefault(name, {'kind': 'installed AGP005B MI, reused unchanged', 'native': {'installed': True, 'productionAsset': ASSET_ROOT_MI + name, 'uasset': rel(ua), 'uassetSha256': sha(ua)},
                                         'definition': {'path': rel(IMPORT_PLAN), 'key': 'ports[mine_surface].materials.' + name}, 'usedBy': {}})
        e['usedBy'][p['unit']] = n
SLOTS = {'schema': 'w03-p1-integration/material-slots/1', 'slotNames': 'the FBX material names in the model connection order; UE slot names = these names',
         'sceneMaterials': scene_mats,
         'rules': {'dumpFaces': 'MI_W03_DumpRock (waste-dump faces, Near_NE only)', 'roadsAndBenches': 'MI_AGP005B_VHaulRoad, the installed flat MI (MAIN274: MI_W03_HaulRoad stays a candidate, not used)',
                   'gravelAndDam': 'MI_AGP005B_VGravel (installed)', 'naturalGround': 'MI_W01_MoonRegolith', 'pitRock': 'MI_W01_MinePitRock',
                   'vertexColourMasks': 'UseMasks = 0 until P1 masks exist (MAIN274); the r2 FBX carry no colour masks', 'tangents': 'textured MIs need the imported tangents (zero tangents 0 in all 24, MAIN280 native 0)'},
         'materials': mats,
         'perMesh': {t['staticMesh']: {'unifiedSlots': t['unifiedSlots'], 'lodSlotOrder': {'LOD%d' % l_['lod']: l_['slots'] for l_ in t['lods']},
                                       'lodSectionToUnifiedSlot': {'LOD%d' % l_['lod']: {s: t['unifiedSlots'].index(s) for s in l_['slots']} for l_ in t['lods']}} for t in terrain}}
# ---- 6 lod
views = {'padEye': np.array([0.0, 0.0, K.GG + 1.7])}; views.update({f['id']: np.array(f['cameraB'], float) for f in KF}); vh = {f['id']: float(f.get('hfovDeg', 52.0)) for f in KF}; vh['padEye'] = 52.0


def cands(ch, lod, D, n=40):
    return np.argsort(-np.abs(ch['DZ'][lod]) / (D + np.maximum(ch['hq'][lod], 0)))[:n]


def worst(ch, lod, D, hfov, width):
    best = (0.0, None, None, None)
    for k in cands(ch, lod, D):
        px, Cc, pos, Lf = PJ.worst_shot(ch['Q'][lod][k], ch['DZ'][lod][k], D, ch['lo'], ch['hi'], hfov, width)
        if px > best[0]:
            best = (px, Cc, pos, ch['Q'][lod][k])
    return best


def one_px(ch, lod, T):
    f = lambda D: worst(ch, lod, D, 52.0, 1920)[0]; hi_ = T
    if f(hi_) > 1.0:
        return None
    lo_ = hi_ / 2
    while f(lo_) <= 1.0 and lo_ > 1.0:
        hi_, lo_ = lo_, lo_ / 2
    for _ in range(20):
        mid = 0.5 * (lo_ + hi_); lo_, hi_ = (mid, hi_) if f(mid) > 1.0 else (lo_, mid)
    return hi_


lodmeta = {}
for t in terrain:
    unit = t['staticMesh']; near = unit in NEAR; half, cell = (K.NEAR, 1.0) if near else (K.FAR, 8.0)
    U = {k: {'rec': {'unit': unit, 'group': t['group'], 'slots': ['t']}, 'V': info[(unit, k)]['B'], 'F': info[(unit, k)]['F'], 'S': np.zeros(len(info[(unit, k)]['F']), int)} for k in (0, 1, 2)}
    S = {k: VF.Surface({unit: U[k]}, half=half, cell=cell, groups=(t['group'],)) for k in (0, 1, 2)}
    lo, hi = np.array(t['boxUnionB'][0]), np.array(t['boxUnionB'][1]); c = (np.arange(S[0].n) + 0.5) * cell - half; X, Y = np.meshgrid(c, c)
    ch = {'lo': lo, 'hi': hi, 'Q': {}, 'DZ': {}, 'hq': {}}; rows = []
    for lod in (1, 2):
        dz = S[lod].z - S[0].z; fin = np.isfinite(dz); ad = np.abs(dz[fin]); i = int(np.argmax(np.where(fin, np.abs(dz), -1)))
        ok = fin & (np.abs(dz) > 1e-3); Q = np.c_[X[ok], Y[ok], S[0].z[ok]]; ch['Q'][lod], ch['DZ'][lod] = Q, dz[ok]
        ch['hq'][lod] = np.minimum.reduce([Q[:, 0] - lo[0], hi[0] - Q[:, 0], Q[:, 1] - lo[1], hi[1] - Q[:, 1], hi[2] - Q[:, 2]])
        per = []
        for h, w in SETUPS:
            Ts = TH[lod] * PJ.scale(h, w); px, Cc, pos, Qk = worst(ch, lod, Ts, h, w)
            if Qk is None:
                need(False, '%s LOD%d has measurable height changes' % (unit, lod))
            per.append({'hfovDeg': h, 'widthPx': w, 'thresholdM': round(Ts), 'px': round(px, 4), 'pointB': np.round(Qk, 1).tolist(), 'cameraB': np.round(Cc, 1).tolist(), 'pointImagePx': [round(pos[0]), round(pos[1])]})
        e1 = one_px(ch, lod, TH[lod]); wst = max(per, key=lambda r: r['px'])
        rows.append({'lod': lod, 'triangles': t['lods'][lod]['triangles'], 'switchFromM': TH[lod],
                     'heightChangeVsLod0M': {'raster': '%s m cells, %d cells' % (cell, int(fin.sum())), 'max': round(float(ad.max()), 3), 'p99': round(float(np.percentile(ad, 99)), 3),
                                             'atB': [round(float(X.ravel()[i]), 1), round(float(Y.ravel()[i]), 1)]},
                     'measuredPxAtThreshold': {'perSetup': per, 'worst': {k: wst[k] for k in ('hfovDeg', 'widthPx', 'px')}},
                     'earliest1pxDistanceM': None if e1 is None else round(e1), 'earliest1pxNote': 'reference setup 1920 px / 52 deg, actual projection (40 candidate points re-ranked per distance, 144 directions x 9 image positions), bisection'})
        print('LOD %s LOD%d max dz %.3f worst %.4f px (%s deg %s) earliest 1 px %s m' % (unit, lod, ad.max(), wst['px'], wst['hfovDeg'], wst['widthPx'], None if e1 is None else round(e1)), flush=True)
    vd = {v: round(float(PJ.box_dist(p[None, :], lo, hi)[0]), 1) for v, p in views.items()}
    vl = {v: 0 if vd[v] < TH[1] * PJ.scale(vh[v], 1920) else (1 if vd[v] < TH[2] * PJ.scale(vh[v], 1920) else 2) for v in vd}
    lodmeta[unit] = {'boxUnionB': t['boxUnionB'], 'boxUnionUEcm': t['boxUnionUEcm'], 'lod0Triangles': t['lods'][0]['triangles'], 'lods': rows, 'viewDistancesM': vd, 'lodAtViews': vl}
need(all(v == 0 for m in lodmeta.values() for v in m['lodAtViews'].values()), 'pad eye and P0 keyframes select LOD0 on all eight chunks')
need(all(r['measuredPxAtThreshold']['worst']['px'] <= 1.0 for m in lodmeta.values() for r in m['lods']), 'measured px at every scaled threshold <= 1')
FJ = load(os.path.join(R2, 'reports', 'far-jump.json'))
LODMETA = {'schema': 'w03-p1-integration/lod/1',
           'rule': {'thresholdsM': {'LOD1': TH[1], 'LOD2': TH[2]}, 'appliesTo': 'all eight chunks; the near chunks therefore stay LOD0 at the port, on foot and on approach',
                    'reference': FL['reference'], 'scaling': FL['scaling'], 'distanceMeasure': FL['distanceMeasure'], 'hysteresis': FL['hysteresis'], 'fallback': FL['fallback'],
                    'selection': ['s = max(1, widthPx / 1920) * max(1, tan(26 deg) / tan(hfovDeg / 2)); T1 = 30000 s, T2 = 100000 s (metres)',
                                  'd = nearest distance from the camera to the chunk boxUnion (all three LODs, all heights)',
                                  'finer = 0 if d < T1 else 1 if d < T2 else 2; coarser = 0 if d <= 1.10 T1 else 1 if d <= 1.10 T2 else 2',
                                  'if finer < current: current = finer (back to detail at once); elif coarser > current: current = coarser',
                                  'downgrade only beyond 1.10 T, upgrade as soon as below T, keep the current LOD for T <= d <= 1.10 T (E281-N01)',
                                  'unknown viewport or distance: LOD0; pad, walking and approach cameras: LOD0'],
                    'source': 'MAIN277 farLod, kept by MAIN280'},
           'loadRange': INDEX['loadRange'], 'chunks': lodmeta,
           'measurementNotes': {'rasterSkyline046': '0.46 px (CANDIDATE-R2 section 3, frozen text) is the author 8 m height-raster / 160-column skyline sample; not a continuous bound',
                                'independentTriangleEdges0536': {'px': C80['gpuScope']['independentTriangleEdgesMaxPx'], 'configurations': C80['gpuScope']['independentConfigurations'], 'source': 'MAIN280 independent triangle-edge upper envelope'},
                                'unrealRequestedPoint0923': {'px': C80['gpuScope']['projectionDeltaPx'], 'source': 'MAIN280 native SM5 SceneCapture, 1920 x 1080, AA off, explicit LOD pairs'},
                                'farWorstPlace': {k: FJ['lods'][k]['projectedPlace'] for k in FJ['lods']},
                                'perChunkMeasurement': 'this file: maximum of the tested samples (LOD0 -> LODn height changes on the near 1 m / far 8 m rasters, 40 points x 144 directions x 9 image positions), projected without occlusion (conservative per sample); a sampled maximum, not a continuous global bound (E281-N02; continuous reference: MAIN280 triangle-edge envelope 0.536 px); skyline per chunk not repeated (r2 far-jump / switch-check and MAIN280 cover it)',
                                'errata': {'E281-N01': 'r2 package README section 2 reversed the hysteresis; correct: downgrade beyond 1.10 T, upgrade below T, keep the LOD in between (frozen README unchanged)',
                                           'E281-N02': 'r2 package README section 2 called the no-occlusion projection an upper bound; it is the maximum of the tested samples (frozen README unchanged)',
                                           'E281-N03': 'r2 candidate package = 81 hashed payload files + SHA256SUMS = 82 files'},
                                'pending': C80['pending']}}
# ---- 7 refs
refs = [{'role': 'contract ' + k, 'path': rel(os.path.join(AC, v)), 'sha256': sha(os.path.join(AC, v))} for k, v in CONTRACTS.items()]
refs += [{'role': 'frozen package SHA256SUMS', 'path': rel(os.path.join(d, 'SHA256SUMS')), 'sha256': PINS[os.path.basename(d)]} for d in (P0, PREP, MAT, R2)]
refs += [{'role': 'evidence ' + k, 'path': rel(p), 'sha256': sha(p)} for k, p in EVIDENCE.items()]
refs += [{'role': 'installed import plan (mine_surface)', 'path': rel(IMPORT_PLAN), 'sha256': sha(IMPORT_PLAN)}]
refs += [{'role': 'r2 FBX', 'path': l_['fbx'], 'sha256': l_['sha256']} for t in terrain for l_ in t['lods']]
refs += [{'role': 'P0 scene piece', 'path': p['fbx'], 'sha256': p['sha256']} for p in context['p0Kept']]
refs += [{'role': 'texture', 'path': x['path'], 'sha256': x['sha256']} for m in mats.values() for x in m.get('textures', [])]
refs += [{'role': 'material definition', 'path': rel(os.path.join(MAT, 'params', 'material_params.json')), 'sha256': sha(os.path.join(MAT, 'params', 'material_params.json'))}]
refs += [{'role': 'installed MI', 'path': m['native']['uasset'], 'sha256': m['native']['uassetSha256']} for m in list(mats.values()) + list(scene_mats.values()) if m['native']['installed']]
refs += [{'role': 'r2 report', 'path': rel(os.path.join(R2, 'reports', f)), 'sha256': sha(os.path.join(R2, 'reports', f))} for f in sorted(os.listdir(os.path.join(R2, 'reports')))]
refs += [{'role': 'r2 tool (frozen copy)', 'path': rel(os.path.join(R2, 'source', f)), 'sha256': sha(os.path.join(R2, 'source', f))} for f in sorted(os.listdir(os.path.join(R2, 'source')))]
refs += [{'role': 'P0 tool (frozen)', 'path': rel(os.path.join(P0, 'source', f)), 'sha256': sha(os.path.join(P0, 'source', f))} for f in ('w03_kit.py', 'w03_verify.py', 'fbx_raw.py')]
seen = set(); refs = [r for r in refs if not (r['path'] in seen or seen.add(r['path']))]
REFS = {'schema': 'w03-p1-integration/refs/1', 'root': 'paths are relative to the 游戏 repository root', 'commits': {'r2Geometry': 'a65e111 (run-15)', 'r2Package': 'f6fdcd0'}, 'refs': refs}
# ---- 8 package
os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source'))
for n, obj in (('assembly-index.json', INDEX), ('material-slots.json', SLOTS), ('lod-metadata.json', LODMETA), ('source-refs.json', REFS)):
    json.dump(obj, open(os.path.join(OUT, 'data', n), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for f in sorted(x for x in os.listdir(KIT) if x.endswith('.py')):
    shutil.copyfile(os.path.join(KIT, f), os.path.join(OUT, 'source', f))
shutil.copyfile(A.readme, os.path.join(OUT, 'README.md'))
MF = {'asset': 'ART-WORLD-03 石脊矿港 P1 complete-scene delivery preparation (assembly, material slots, LOD metadata, SHA references)', 'task': 'MAIN280 / MAIN281', 'author': 'Claude', 'date': '2026-11-01',
      'status': 'read-only delivery preparation; references the frozen r2 package and delivered textures by SHA; nothing installed, formal LOD package and terrain replacement held',
      'flags': {'deliveryPrepOnly': True, 'formalLod': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
      'contract': {'path': rel(os.path.join(AC, CONTRACTS['MAIN280'])), 'sha256': sha(os.path.join(AC, CONTRACTS['MAIN280']))}, 'frozen': PINS,
      'data': {n: sha(os.path.join(OUT, 'data', n)) for n in sorted(os.listdir(os.path.join(OUT, 'data')))},
      'counts': {'terrainChunks': len(terrain), 'terrainFbx': sum(len(t['lods']) for t in terrain), 'terrainMaterials': len(mats), 'sceneMaterials': len(scene_mats), 'refs': len(refs),
                 'payloadFiles': sum(len(fs) for _, _, fs in os.walk(OUT)) + 1, 'totalFilesWithSHA256SUMS': sum(len(fs) for _, _, fs in os.walk(OUT)) + 2,
                 'note': 'payload = every file hashed in SHA256SUMS (this manifest included); total adds SHA256SUMS itself (E281-N03)'},
      'checker': 'python source/w03int_check.py --package <this dir> --report <json outside the packages> [--mutate <case>]'}
json.dump(MF, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace(os.sep, '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, p)), p) for p in files))
h, bad, extra = sums(OUT); need(not bad and not extra and len(files) == MF['counts']['payloadFiles'], 'SHA256SUMS re-read: %d payload files + SHA256SUMS = %d files, SHA256SUMS %s' % (len(files), len(files) + 1, h))
print('W03INT_BUILD_OK', h, flush=True)
