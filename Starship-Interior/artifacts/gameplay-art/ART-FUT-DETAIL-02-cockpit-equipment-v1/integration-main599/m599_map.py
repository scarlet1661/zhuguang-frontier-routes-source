# ART-FUT-DETAIL-02 integration-main599 (Claude, MAIN599): read-only reuse map of the frozen staging-p1 (centre display shell, 9 parts) and
# staging-p2 (left display shell, 9 parts) against the CURRENT sources. Nothing is built, baked or rendered; no package, Unreal asset or
# save is written; no frozen resource is copied.
# Reads: the MAIN599 contract and the original DETAIL-02 contract, the three packages (SHA256SUMS, manifest, check / proposal / atlas-proof
# data, FBX headers and UV0 ranges, the six atlas PNG files), SourceData (import-manifest, runtime-bindings, runtime-cabin-bindings, batch FBX
# hashes), every plugin source file that swaps a mesh or a material, the two runtime sign tables, the play map (byte search for mesh names
# only), the native .uasset files (hash and time only), and the earlier engineering review files about these packages (hash only).
# New read-only measurements, all light: UV0 range per candidate FBX, per-channel comparison of the two EquipA atlas versions, box distances
# from the manifest, and one sampled distance per neighbour (candidate LOD0 vertices, triangle centres and edge midpoints against the
# neighbour's bake-time source triangles; d03_geom.closest_on_tris, the helper of the accepted DETAIL-02 / 03 checks) to tell real occluders
# inside the 15 cm bake distance from large shells whose boxes merely overlap. The package geometry checks are quoted, not repeated.
# Usage: python m599_map.py <game root> <out json>
import os, sys, json, re, hashlib, time, datetime
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
GAME, OUTP = sys.argv[1:3]
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
D02REL = 'ART-FUT-DETAIL-02-cockpit-equipment-v1'; D02 = os.path.join(GA, D02REL)
SD = os.path.join(LAB, 'SourceData'); SRC = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
MESH = os.path.join(LAB, 'Content', 'Wayfarer', 'Meshes'); EV = os.path.join(LAB, 'Automation', 'Evidence')
sys.path.insert(0, os.path.join(D02, 'staging-p2', 'source')); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
import fbx_raw
from fbx_raw import model_mesh
from d03_geom import closest_on_tris
_parse = fbx_raw.parse_fbx; _parsed = {}
def _cached(path):
    if path not in _parsed: _parsed[path] = _parse(path)
    return _parsed[path]
fbx_raw.parse_fbx = _cached
def world_tris(path, model, origin):
    m = model_mesh(path, model); V = np.array(m['vertices'], float) * [100, -100, 100] + origin
    return V[np.array([[q[0], q[k], q[k + 1]] for q in m['polygons'] for k in range(1, len(q) - 1)], int)]
def sample_points(TR): return np.vstack([TR.reshape(-1, 3), TR.mean(1), (TR[:, 0] + TR[:, 1]) / 2, (TR[:, 1] + TR[:, 2]) / 2, (TR[:, 2] + TR[:, 0]) / 2])
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def J(p): return json.load(open(p, encoding='utf-8'))
def rel(p): return os.path.relpath(p, GAME).replace('\\', '/')
def mt(p): return time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(p)))
def r3(v): return [round(float(x), 3) for x in v]
def boxdist(a0, a1, b0, b1): return float(np.linalg.norm(np.maximum(0, np.maximum(np.array(a0) - np.array(b1), np.array(b0) - np.array(a1)))))

CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FUT-DETAIL-02-reuse-main599.json'); CON = J(CONP); OCP = CON['originalContract']['path']; OC = J(OCP)
MAN = J(os.path.join(SD, 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; LABELS = MAN['labels']
RB = {a['actor']: a for a in J(os.path.join(SD, 'runtime-bindings.json'))['actors']}; CAB = J(os.path.join(SD, 'runtime-cabin-bindings.json'))
REF = {p['id']: p for p in CON['parts']}; GROUPS = (('P1', 'main', 'staging-p1', 'p1'), ('P2', 'backup', 'staging-p2', 'p2'))
IDS = CON['main']['parts'] + CON['backup']['parts']; PROT = [p['id'] for p in CON['protected']]
def box(i): return PARTS[i]['boundsMin'], PARTS[i]['boundsMax']
def dist_to(ids, lo, hi): return min(boxdist(*box(i), lo, hi) for i in ids)

# ---------------------------------------------------------------- packages: every listed file against its SHA256SUMS line, today
PK = {}; SUMS = {}
for g in ('staging-p1', 'staging-p2', 'staging-p1-notes-r1'):
    P = os.path.join(D02, g); s = os.path.join(P, 'SHA256SUMS.txt'); lines = [l.rstrip('\n').split('  ', 1) for l in open(s, encoding='utf-8') if l.strip()]
    bad = [f for h, f in lines if not os.path.exists(os.path.join(P, *f.split('/'))) or sha(os.path.join(P, *f.split('/'))) != h]
    SUMS[g] = {f: h for h, f in lines}; mp = os.path.join(P, 'manifest.json')
    PK[g] = {'path': rel(P), 'sha256sums': sha(s), 'sha256sumsSameAsContract': sha(s) == CON['packages'][g]['sumsSHA256'], 'listedFiles': len(lines), 'listedFilesNotMatchingToday': bad,
             'manifestSha256': sha(mp) if os.path.exists(mp) else None, 'manifestSameAsContract': (sha(mp) == CON['packages'][g].get('manifestSHA256')) if CON['packages'][g].get('manifestSHA256') else None}
    assert not bad and PK[g]['sha256sumsSameAsContract'], (g, bad)

# ---------------------------------------------------------------- current state: sources, map, code swaps
oc_hashes = {k: {'sha256Now': sha(os.path.join(LAB, *k.split('/'))), 'sameAsOriginalContract': sha(os.path.join(LAB, *k.split('/'))) == v} for k, v in OC.get('sourceHashes', {}).items()}
UMP = os.path.join(LAB, 'Content', 'Wayfarer', 'Maps', 'WayfarerPlay.umap'); um = open(UMP, 'rb').read()
def meshname(i): return '%s_%s' % (PARTS[i]['fbx'][:-4], i)
def inmap(i): return meshname(i).encode('ascii') in um
srcfiles = {f: open(os.path.join(SRC, f), encoding='utf-8', errors='replace').read() for f in sorted(os.listdir(SRC)) if f.endswith(('.h', '.inl', '.cpp'))}
swaps = {}
for f, t in srcfiles.items():
    if 'SetStaticMesh' in t or 'SetMaterial(' in t or 'CreateAndSetMaterialInstanceDynamic' in t:
        ids = sorted(set(re.findall(r'TEXT\("(part_\d{5})"\)', t)))
        if ids: swaps[f] = ids
swapped = {i: f for f, v in swaps.items() for i in v}
naming = sorted(f for f, t in srcfiles.items() if any(i in t for i in IDS + PROT))
FA = srcfiles['WayfarerFreightArt.h']
SIGNS = [{'name': a, 'hiddenLabel': b, 'lo': (np.array([float(x) for x in c.split(',')]) + [float(x) for x in d.split(',')]).tolist(), 'hi': (np.array([float(x) for x in c.split(',')]) + [float(x) for x in e.split(',')]).tolist()}
         for a, b, c, d, e in re.findall(r'\{TEXT\("(SIGN_\w+)"\),TEXT\("(text_part_\d+)"\),FVector\(([^)]*)\),FVector\(([^)]*)\),FVector\(([^)]*)\)\}', FA)]
S226 = re.findall(r'\{TEXT\("(text_part_\d+)"\),TEXT\("([^"]*)"\)', srcfiles.get('WayfarerSigns226.inl', ''))
LAB226 = {a: b for a, b in S226}

# ---------------------------------------------------------------- EquipA atlas: two versions, one source
TEX = ('T_K01_EquipA_BaseColor.png', 'T_K01_EquipA_Normal.png', 'T_K01_EquipA_ORM.png'); texrows = []
for t in TEX:
    a = np.asarray(Image.open(os.path.join(D02, 'staging-p1', 'textures', t))).astype(np.int64); b = np.asarray(Image.open(os.path.join(D02, 'staging-p2', 'textures', t))).astype(np.int64)
    if a.ndim == 2: a = a[:, :, None]; b = b[:, :, None]
    assert a.shape == b.shape, (t, a.shape, b.shape); W = a.shape[1]; H = W // 2; dl = np.abs(a[:, :H] - b[:, :H]); dr = np.abs(a[:, H:] - b[:, H:])
    texrows.append({'file': t, 'sizePx': [int(a.shape[1]), int(a.shape[0])], 'channels': int(a.shape[2]),
                    'stagingP1Sha256': SUMS['staging-p1']['textures/' + t], 'stagingP2Sha256': SUMS['staging-p2']['textures/' + t], 'fileHashesIdentical': SUMS['staging-p1']['textures/' + t] == SUMS['staging-p2']['textures/' + t],
                    'leftHalfU0to0.5': {'maxAbsDifferencePerChannel': dl.reshape(-1, a.shape[2]).max(0).tolist(), 'differingTexels': int((dl.max(2) > 0).sum())},
                    'rightHalfU0.5to1': {'differingTexels': int((dr.max(2) > 0).sum()), 'ofTexels': int(dr.shape[0] * dr.shape[1]), 'distinctValuesInStagingP1': int(len(np.unique(a[:, H:].reshape(-1, a.shape[2]), axis=0)))}})
AP = J(os.path.join(D02, 'staging-p2', 'data', 'atlas-proof.json'))

# ---------------------------------------------------------------- per part
out_groups = {}; uvspan = {}; SAMP = {}
for G, role_, pkg, pre in GROUPS:
    SAMP[G] = {'pts': [], 'role': []}
    P = os.path.join(D02, pkg); man = J(os.path.join(P, 'manifest.json')); chk = J(os.path.join(P, 'data', pre + '-check.json')); rows = []
    bymap = {}
    for m in man['mapping']: bymap.setdefault(m['partId'], []).append(m)
    us = []
    for pid in CON[role_]['parts']:
        p = PARTS[pid]; r = REF[pid]; nat = os.path.join(MESH, r['nativeAsset'].rsplit('/', 1)[1] + '.uasset'); natsha = sha(nat); lods = []
        for m in sorted(bymap[pid], key=lambda x: x['lod']):
            f = os.path.join(P, *m['fbx'].split('/')); name = os.path.splitext(os.path.basename(f))[0]; mm = model_mesh(f, name); uv = np.array(mm['uvs']['UVMap'], float); cf = chk['files'][name]
            assert len(mm['polygons']) == m['triangles'] == cf['triangles'] and mm['materials'] == [m['materialSlot']], name
            assert np.abs(np.array(m['originUeCm']) - p['origin']).max() == 0.0, name
            us += [uv[:, 0].min(), uv[:, 0].max()]
            if m['lod'] == 0:
                pts = sample_points((np.array(mm['vertices'], float) * [100, -100, 100] + p['origin'])[np.array(mm['polygons'], int)]); SAMP[G]['pts'].append(pts); SAMP[G]['role'] += [m['role']] * len(pts)
            lods.append({'lod': m['lod'], 'fbx': rel(f), 'sha256': SUMS[pkg][m['fbx']], 'model': name, 'triangles': m['triangles'], 'materialSlots': mm['materials'], 'uvLayers': list(mm['uvs']),
                         'lclRotation': [float(x) for x in mm['lcl'].get('Lcl Rotation', [0, 0, 0])], 'lclSameAsSourceBatchModel': cf.get('lclSameAsBatch'), 'outsideOwnBoxCm': cf.get('outsideOwnBoxCm'),
                         'uv0': {'uMin': round(float(uv[:, 0].min()), 5), 'uMax': round(float(uv[:, 0].max()), 5), 'vMin': round(float(uv[:, 1].min()), 5), 'vMax': round(float(uv[:, 1].max()), 5)}})
        role = bymap[pid][0]['role']; l0 = 'SM_K01_%s_%s_LOD0' % (p['name'], role); lodrep = chk['lod'].get(l0, {})
        rows.append({'id': pid, 'sourceId': p['sourceId'], 'name': p['name'], 'sourcePath': p['sourcePath'], 'role': role,
                     'source': {'fbx': rel(os.path.join(SD, 'FBX', p['fbx'])), 'model': pid, 'triangles': p['triangles'], 'slots': p['slots'], 'shadow': p['shadow'], 'originUeCm': p['origin'], 'boundsMinUeCm': p['boundsMin'], 'boundsMaxUeCm': p['boundsMax'],
                                'parent': r['parent'], 'sourceTransformRowMajorSourceMetres': r['sourceTransform'], 'manifestEntrySameAsMain599Contract': all(p[k] == r[k] for k in p)},
                     'current': {'actorTag': pid, 'nativeAsset': r['nativeAsset'], 'nativeFile': rel(nat), 'nativeFileSha256': natsha, 'nativeFileTime': mt(nat), 'sameAsOriginalContractNative': natsha == r['nativeSha256'], 'sameAsMain599ContractCurrent': natsha == r['currentNativeSHA256'],
                                 'referencedByCurrentMap': inmap(pid), 'parent': r['currentParent'], 'runtimeBinding': {k: RB[pid][k] for k in ('node', 'kind', 'mechanism', 'collisionEnabled', 'blocksPawn')}, 'runtimeBindingSameAsContract': all(RB[pid][k] == r['currentRuntime'][k] for k in r['currentRuntime']),
                                 'cabinBindingItem': any(it['id'] == pid for it in CAB['items']), 'runtimeMeshOrMaterialSwapInCode': swapped.get(pid)},
                     'candidate': {'package': PK[pkg]['path'], 'lods': lods, 'lodReport': lodrep, 'allowedBoundary': 'own source box (boundsMinUeCm / boundsMaxUeCm above); largest excursion of the three files %.4f cm' % max(x['outsideOwnBoxCm'] or 0 for x in lods),
                                   'contactsLod0FromPackageCheck': [{'with': c.get('with'), 'name': c.get('name'), 'newMinDistCm': c['new']['minDistCm'], 'originalMinDistCm': c['original']['minDistCm'], 'kind': c['kind']} for c in chk['contacts'].get(l0, [])]},
                     'binding': {'mesh': 'one private static mesh from the three files above (LOD0 / LOD1 / LOD2), bound on the actor tagged %s in place of %s' % (pid, r['nativeAsset']), 'placement': 'unchanged: world UE cm = file vertex x (100, -100, 100) + originUeCm; same parent %s, same component transform, Lcl Rotation (0, 0, 180) as the source batch model' % r['parent'],
                                 'slot': 'slot 0 = MI_K01_EquipA (private material instance; the source slot was %s)' % ', '.join(p['slots']), 'collision': 'none before and after (runtime-bindings: collisionEnabled false, blocksPawn false); the candidate FBX carries no UCX', 'mechanism': 'none (runtime-bindings: mechanism false; not a cabin-binding item)', 'shadow': 'as the source part (shadow %s)' % str(p['shadow']).lower()},
                     'rollback': {'mesh': r['nativeAsset'], 'overrideMaterials': 0, 'sourceSlots': p['slots'], 'note': 'the source native file is untouched by a private import, so rollback is the original mesh path with zero override materials'},
                     'status': 'pending engineering'})
    uvspan[G] = (min(us), max(us))
    out_groups[G] = {'role': role_, 'goalFromContract': CON[role_]['goal'], 'package': PK[pkg]['path'], 'parent': sorted(set(REF[i]['parent'] for i in CON[role_]['parts'])), 'parts': rows,
                     'triangles': {'candidateByLod': chk['triangles'].get(G, chk['triangles'].get('byLod')), 'sourceTotal': chk['triangles'].get('originalP1', chk['triangles'].get('original'))},
                     'packageCheck': {'file': rel(os.path.join(P, 'data', pre + '-check.json')), 'sha256': SUMS[pkg]['data/%s-check.json' % pre], 'pass': chk['pass'], 'failures': chk['failures'], 'display': chk['display'], 'coplanarPairs': len(chk['coplanar']), 'uvAtlas': chk.get('uvAtlasP1', chk.get('uvAtlas'))},
                     'uv0Span': {'uMin': round(float(uvspan[G][0]), 5), 'uMax': round(float(uvspan[G][1]), 5)}}
assert uvspan['P1'][1] <= 0.5 and uvspan['P2'][0] >= 0.5, uvspan
gapP1 = (0.5 - uvspan['P1'][1]) * 2048; gapP2 = (uvspan['P2'][0] - 0.5) * 2048

# ---------------------------------------------------------------- AO: bake-time occluders against today
bake = {}
for pkg, f in (('staging-p1', 'p1_bake.py'), ('staging-p2', 'shell_bake.py')):
    t = open(os.path.join(D02, pkg, 'source', f), encoding='utf-8').read(); bake[pkg] = {'script': rel(os.path.join(D02, pkg, 'source', f)), 'aoDistanceM': [float(x) for x in re.findall(r'light_settings\.distance\s*=\s*([\d.]+)', t)],
                                                                                         'atlasFileTime': mt(os.path.join(D02, pkg, 'textures', 'T_K01_EquipA_ORM.png')), 'manifestDate': J(os.path.join(D02, pkg, 'manifest.json')).get('date')}
AOCM = 15.0; BAKEDAY = '2026-10-27'
def ctx(p): return 'boundsMin' in p and p['boundsMax'][0] >= 640 and p['boundsMin'][0] <= 900 and abs(p['boundsMin'][1] + p['boundsMax'][1]) / 2 <= 240
minute = {}
for f in os.listdir(MESH): minute[mt(os.path.join(MESH, f))] = minute.get(mt(os.path.join(MESH, f)), 0) + 1
# the one neighbour whose native asset was replaced in place after the bake day: the canopy struts of ART-OPT-02 (MAIN381 / MAIN382)
OPT2 = os.path.join(GA, 'ART-OPT-02-model-detail-v1', 'candidate-p1', 'fbx', 'batch_010_part_01838.fbx'); OPT2REV = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-OPT-02-struts-main381-review.json'); OPT2TOOL = os.path.join(LAB, 'Tools', 'Review382', 'native.py')
INPLACE = {'part_01838': {'what': 'ART-OPT-02 canopy struts, section C-prime: the two zero-thickness strut strips (source faces 68-71) became closed prisms 1 cm deep toward the pilot on the same back corners',
                          'candidateFbx': rel(OPT2), 'candidateFbxSha256': sha(OPT2), 'review': rel(OPT2REV), 'reviewSha256': sha(OPT2REV), 'installer': rel(OPT2TOOL), 'nativeHashBeforeInstallPerInstaller': re.search(r"OLD='([0-9a-f]{64})'", open(OPT2TOOL, encoding='utf-8').read()).group(1)}}
neigh = {}; boxonly = {}; changed = []
for G, role_, pkg, pre in GROUPS:
    ids = CON[role_]['parts']; rows = []; far = []; S = np.vstack(SAMP[G]['pts']); SR = np.array(SAMP[G]['role'])
    for q, p in PARTS.items():
        if q in ids or 'boundsMin' not in p: continue
        d = dist_to(ids, p['boundsMin'], p['boundsMax'])
        if d > AOCM: continue
        nat = os.path.join(MESH, meshname(q) + '.uasset'); fb = os.path.join(SD, 'FBX', p['fbx']); dq = closest_on_tris(S, world_tris(fb, q, p['origin'])); sd = float(dq.min())
        if sd > AOCM: far.append({'part': q, 'name': p['name'], 'sampledSurfaceDistanceCm': round(sd, 2), 'otherGroupOfThisMap': q in IDS}); continue
        row = {'part': q, 'name': p['name'], 'sampledSurfaceDistanceCm': round(sd, 2), 'candidateSamplesWithin15Cm': int((dq <= AOCM).sum()), 'ofSamples': len(S), 'inBakeContextRule': bool(ctx(p)), 'sourceFbx': p['fbx'], 'sourceFbxTime': mt(fb), 'nativeFileTime': mt(nat),
               'nativeFilesWrittenInThatMinute': minute[mt(nat)], 'referencedByCurrentMap': inmap(q), 'runtimeMeshOrMaterialSwapInCode': swapped.get(q), 'cabinBindingItem': any(it['id'] == q for it in CAB['items']), 'mechanism': RB[q]['mechanism'] if q in RB else None, 'collisionEnabled': RB[q]['collisionEnabled'] if q in RB else None}
        row['geometryChangedSinceBake'] = (not row['referencedByCurrentMap']) or bool(row['runtimeMeshOrMaterialSwapInCode']) or q in INPLACE
        row['evidence'] = ('replaced in place after the bake, see changedOccluders' if q in INPLACE else 'source native file of the import day, never rewritten' if row['nativeFileTime'][:10] < BAKEDAY else
                           'native file rewritten %s together with %d other native mesh files (bulk re-save; a file date alone is not a geometry change), same asset path in the map, no swap in code' % (row['nativeFileTime'], row['nativeFilesWrittenInThatMinute'] - 1))
        rows.append(row)
        if q in INPLACE:
            dn = closest_on_tris(S, world_tris(OPT2, 'part_01838', p['origin'])); w = (dq <= AOCM) | (dn <= AOCM)
            changed.append(dict(INPLACE[q], group=G, part=q, name=p['name'], nativeFileSha256Now=sha(nat), nativeFileTime=mt(nat), inTheBake='the source strips (bake-time geometry)',
                                sampledDistanceCm={'bakeTimeGeometry': round(sd, 2), 'installedCandidateFbx': round(float(dn.min()), 2)}, candidateSamplesWithin15Cm={'bakeTimeGeometry': int((dq <= AOCM).sum()), 'installedCandidateFbx': int((dn <= AOCM).sum()), 'ofSamples': len(S)},
                                affectedRegion={'roles': sorted(set(SR[w].tolist())), 'xUeCm': [round(float(S[w][:, 0].min()), 1), round(float(S[w][:, 0].max()), 1)], 'yUeCm': [round(float(S[w][:, 1].min()), 1), round(float(S[w][:, 1].max()), 1)], 'zUeCm': [round(float(S[w][:, 2].min()), 1), round(float(S[w][:, 2].max()), 1)]},
                                largestDistanceChangeOnThoseSamplesCm=round(float(np.abs(dq[w] - dn[w]).max()), 3),
                                reading='the occluder the bake saw is still there (the strip is now the back face of the prism) and came at most that much closer; nothing the bake shadowed has gone, so there is no stale shadow, only a hair of missing occlusion at the far end of the 15 cm range'))
    neigh[G] = sorted(rows, key=lambda x: (x['sampledSurfaceDistanceCm'], x['part'])); boxonly[G] = sorted(far, key=lambda x: x['part'])
notinbake = []
for it in CAB['items']:
    d = dist_to(IDS, it['boundsMin'], it['boundsMax'])
    if d <= AOCM: notinbake.append({'kind': 'cabin-binding item', 'id': it['id'], 'name': it['name'], 'existing': it['existing'], 'boxDistanceCm': round(d, 2)})
for s in SIGNS:
    d = dist_to(IDS, s['lo'], s['hi'])
    if d <= AOCM: notinbake.append({'kind': 'runtime sign mesh (WayfarerFreightArt.h)', 'id': s['name'], 'hidesSourceLabel': s['hiddenLabel'], 'boxUeCm': [r3(s['lo']), r3(s['hi'])], 'boxDistanceCm': round(d, 2), 'nearestPart': min(IDS, key=lambda i: boxdist(*box(i), s['lo'], s['hi']))})
labels_near = []
for L in LABELS:
    d = dist_to(IDS, L['boundsMin'], L['boundsMax'])
    if d <= 8: labels_near.append({'label': L['id'], 'sourceText': L['text'], 'boxUeCm': [r3(L['boundsMin']), r3(L['boundsMax'])], 'boxDistanceCm': round(d, 2), 'nearestPart': min(IDS, key=lambda i: boxdist(*box(i), L['boundsMin'], L['boundsMax'])),
                                   'shownBy': next((s['name'] for s in SIGNS if s['hiddenLabel'] == L['id']), 'Signs226 text widget' if L['id'] in LAB226 else 'source label')})
gap12 = min(x['sampledSurfaceDistanceCm'] for G in boxonly for x in boxonly[G] if x['otherGroupOfThisMap'])
assert not any(x['otherGroupOfThisMap'] for G in neigh for x in neigh[G] if 'otherGroupOfThisMap' in x) and gap12 > AOCM, gap12
allc = []
for root, ds, fs in os.walk(os.path.join(LAB, 'Content')): allc += [os.path.join(root, f) for f in fs]
R3P = os.path.join(GA, 'ART-FUT-DETAIL-01-console-shell-v1-r3', 'staging'); r3rev = os.path.join(EV, 'ConsoleR3-20261027', 'gpu-review202.json')
shell = {'whatTheBuildHeadersCall': 'ConsoleBridge r3 (p1_build.py line 3, shell_build.py line 5)', 'package': rel(R3P), 'sha256sums': sha(os.path.join(R3P, 'SHA256SUMS.txt')), 'packageFlagInstalled': J(os.path.join(R3P, 'manifest.json'))['installed'],
         'contentFilesNamedConsoleShell': [rel(c) for c in allc if 'consoleshell' in os.path.basename(c).lower()], 'mapNamesConsoleShell': b'ConsoleShell' in um, 'mapReferencesOriginalConsoleBridge': inmap('part_00076'),
         'engineeringReview': {'file': rel(r3rev), 'sha256': sha(r3rev), 'artInstalled': J(r3rev).get('artInstalled')},
         'reading': 'the DETAIL-01 console shell was reviewed in isolation and never installed: the console under both displays is the source ConsoleBridge today, the same mesh the two AO bakes used'}
unexplained = [dict(x, group=G) for G in neigh for x in neigh[G] if x['geometryChangedSinceBake'] and x['part'] not in INPLACE]; stale = unexplained

# ---------------------------------------------------------------- protections
texts = []
for t in CAB['texts']:
    if t['key'] in ('instrument0', 'instrument1'):
        o = next(x for x in OC['displayTextPlanes'] if x['key'] == t['key'])
        texts.append({'key': t['key'], 'path': t['path'], 'positionUeCm': r3(t['position']), 'normal': r3(t['normal']), 'widthCm': round(t['width'], 2), 'heightCm': round(t['height'], 2), 'rows': t.get('rows'), 'hide': t['hide'],
                      'sameAsOriginalContractPlane': all(t[k] == o[k] for k in ('position', 'normal', 'up', 'width', 'height', 'hide')), 'packageSightLineCheck': 'seated eye (725, 0, 187) to the text area: %d rays, %d blocked (%s)' % ((out_groups['P1'] if t['key'] == 'instrument0' else out_groups['P2'])['packageCheck']['display']['textRays'], (out_groups['P1'] if t['key'] == 'instrument0' else out_groups['P2'])['packageCheck']['display']['textRaysBlocked'], 'staging-p1' if t['key'] == 'instrument0' else 'staging-p2')})
prot = []
for p in CON['protected']:
    q = p['id']; nat = os.path.join(MESH, meshname(q) + '.uasset')
    prot.append({'part': q, 'name': p['name'], 'sourcePath': p['sourcePath'], 'slots': p['slots'], 'triangles': p['triangles'], 'boundsMinUeCm': p['boundsMin'], 'boundsMaxUeCm': p['boundsMax'], 'manifestEntrySameAsContract': all(PARTS[q][k] == p[k] for k in PARTS[q]),
                 'nativeFileSha256': sha(nat), 'nativeFileTime': mt(nat), 'referencedByCurrentMap': inmap(q), 'runtimeMeshOrMaterialSwapInCode': swapped.get(q), 'inEitherPackage': False, 'boxDistanceToP1Cm': round(dist_to(CON['main']['parts'], p['boundsMin'], p['boundsMax']), 2), 'boxDistanceToP2Cm': round(dist_to(CON['backup']['parts'], p['boundsMin'], p['boundsMax']), 2)})
controls = []
for q, a in RB.items():
    if q in PARTS and 'boundsMin' in PARTS[q] and q not in IDS and (a['mechanism'] or a['collisionEnabled']):
        d = dist_to(IDS, *box(q))
        if d <= AOCM: controls.append({'part': q, 'name': PARTS[q]['name'], 'mechanism': a['mechanism'], 'collisionEnabled': a['collisionEnabled'], 'blocksPawn': a['blocksPawn'], 'boxDistanceCm': round(d, 2), 'referencedByCurrentMap': inmap(q)})

# ---------------------------------------------------------------- earlier engineering evidence (cited, not re-proven)
prior = []
for d, f, keys in (('CockpitP1-20261027', 'review.json', ('task', 'cpuPassed', 'nativeImportReloadPassed', 'gpuVerified', 'installed', 'remaining')), ('CockpitBatches-20261028', 'review.json', ('task', 'state', 'cpuPassed', 'nativeImportReopenPassed', 'automaticLODIntendedDistancePassed', 'automaticLODNote', 'installed'))):
    q = os.path.join(EV, d, f)
    if os.path.exists(q): j = J(q); prior.append({'file': rel(q), 'sha256': sha(q), 'quoted': {k: j.get(k) for k in keys}})

edge2 = min(((l['uv0']['uMin'], r['id'], r['role'], l['lod']) for r in out_groups['P2']['parts'] for l in r['candidate']['lods'])); edge1 = max(((l['uv0']['uMax'], r['id'], r['role'], l['lod']) for r in out_groups['P1']['parts'] for l in r['candidate']['lods']))
hood = {G: next(r['candidate']['lodReport'] for r in out_groups[G]['parts'] if r['role'] == 'Hood') for G in out_groups}; ch = changed[0]['affectedRegion'] if changed else None
CHECKS = [
 {'id': 'E599-01', 'topic': 'screen sight lines', 'look': 'seat eye (725, 0, 187), FOV 76, forward and tilted to (846, 0, 94), 16:9 and 16:10: all five rows of instrument0 (117.0 x 58.5 cm) and instrument1 (60.3 x 30.6 cm) readable, no shell edge over either display rectangle',
  'packageFact': '231 rays per display from the seat eye to the text area, 0 blocked; no new vertex closer than 0.35 cm in front of either screen face; the MAIN203 review counted 0 blocked at LOD0 / 1 / 2 for P1'},
 {'id': 'E599-02', 'topic': 'slot around the glass', 'look': 'compare with the before capture from the same oblique view; do not judge the after picture alone',
  'packageFact': 'inherited and not changed: each screen face sits 0.85 cm in front of its bezel (P1-PR-01 / P2-PR-01 not implemented; needs a bezel box change or a protected screen-face move)'},
 {'id': 'E599-03', 'topic': 'handle fit', 'look': 'both handles of both displays: no flicker or light leak along the rail where it meets the bezel side; the handle should read as mounted on the bezel',
  'packageFact': 'rail to bezel side <= 0.05 cm (0.15 cm gap on the source parts); standoffs still stop 1.7 cm short of the housing front (inherited, P1-PR-02 / P2-PR-02 not implemented); every part stays inside its own source box (largest excursion 0.0000 cm)'},
 {'id': 'E599-04', 'topic': 'hood edges', 'look': 'seated view: outline unchanged; lower or standing views: the open underside, the turned-down front lip and the two end gussets read as sheet metal, with no see-through gap at the hood ends; at LOD2 distance the hood ends keep their gussets',
  'packageFact': 'hood is a 0.4 cm sheet inside the source 2.5 cm slab box; LOD report P1 %s, P2 %s; P2 gusset outer face and plate end were pulled inside the tilted box without pressing vertices back' % (json.dumps(hood['P1']), json.dumps(hood['P2']))},
 {'id': 'E599-05', 'topic': 'LOD', 'look': 'far views: handles and hood at LOD2 show flat single-colour areas by design; judge them only at the distance where LOD2 is actually selected',
  'packageFact': 'LOD2 handles 31.34 % and LOD2 hood 4.54 % of area use one collapsed colour (notes r1); MAIN206 left the intended 4 m / 8 m switching unverified (4.5 m stayed LOD0), so dynamic LOD is not claimed by this map'},
 {'id': 'E599-06', 'topic': 'atlas import', 'look': 'import the three staging-p2 files once: BaseColor sRGB, Normal linear tangent-space DirectX (green down), ORM linear (R AO / G roughness / B metallic); at distance check %s (%s) for a light or dark fringe' % (edge2[1], edge2[2]),
  'packageFact': 'the P2 island nearest the centre line is %.1f px from u = 0.5 at 2048 (%s %s LOD%d); the nearest P1 island is %.1f px away on its side (%s %s LOD%d); islands inside a half are >= 8 px apart' % (gapP2, edge2[1], edge2[2], edge2[3], gapP1, edge1[1], edge1[2], edge1[3])},
 {'id': 'E599-07', 'topic': 'AO against the current neighbours', 'look': 'nothing to rebake; if a doubt comes up it can only be at the centre housing, UE cm x %s, y %s, z %s (the corner nearest the right canopy strut)' % ((ch['xUeCm'], ch['yUeCm'], ch['zUeCm']) if ch else ('-', '-', '-')),
  'packageFact': 'ORM red holds AO baked to 15 cm with the source cockpit around; the only neighbour changed since is the canopy strut pair (14.37 cm then, 14.00 cm now); the runtime sign SIGN_ConsoleComms lies 3.49 cm (box) from the left housing and was not in the bake scene; the DETAIL-01 console shell r3 is not installed'},
 {'id': 'E599-08', 'topic': 'unchanged neighbours', 'look': 'screen faces, console bridge and inserts, the six CockpitMesh_1216-1221 parts around the left display, the console signs and both text planes look as before',
  'packageFact': 'contact class of every pair is the same as on the source parts except handle to bezel (E599-03); no coplanar overlap above 0.01 mm2; none of the 18 parts has collision or a mechanism'}]

MAP = {
 'schema': 'main599-replacement-map/1', 'task': 'MAIN599', 'author': 'Claude', 'generatedAt': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
 'kind': 'read-only reuse map of two frozen packages against the current sources; no resource was authored, copied, rebuilt, baked or rendered',
 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'originalContract': {'path': rel(OCP), 'sha256': sha(OCP), 'sameAsMain599Contract': sha(OCP) == CON['originalContract']['sha256']},
 'coordinates': 'UE cm, ship origin; candidate and source FBX: world = file vertex x (100, -100, 100) + originUeCm',
 'packages': PK,
 'currentState': {'sourceHashesOfTheOriginalContract': oc_hashes, 'sourceFbx': {'file': rel(os.path.join(SD, 'FBX', 'batch_000.fbx')), 'sha256': sha(os.path.join(SD, 'FBX', 'batch_000.fbx')), 'time': mt(os.path.join(SD, 'FBX', 'batch_000.fbx')), 'holdsAll18Parts': all(PARTS[i]['fbx'] == 'batch_000.fbx' for i in IDS)},
                  'runtimeBindings': {'file': rel(os.path.join(SD, 'runtime-bindings.json')), 'sha256': sha(os.path.join(SD, 'runtime-bindings.json'))},
                  'playMap': {'file': rel(UMP), 'sha256': sha(UMP), 'time': mt(UMP), 'method': 'byte search for the native mesh name batch_NNN_part_NNNNN', 'originalMeshNamesPresent': {'the18': sum(inmap(i) for i in IDS), 'protected': sum(inmap(i) for i in PROT)}, 'absentControl': {'part_00240': inmap('part_00240')}},
                  'runtimeMeshOrMaterialSwapsInCode': {f: {'parts': len(v), 'touchesThe18': sorted(set(v) & set(IDS)), 'touchesProtected': sorted(set(v) & set(PROT))} for f, v in swaps.items()},
                  'pluginSourceFilesNamingThe18OrProtected': naming,
                  'reading': 'all 18 parts are the source import today: native file hashes equal the original-contract values, the play map references the 18 original mesh names, no plugin source file names them, none is a cabin-binding item, a mechanism or a collider',
                  'liveComponentState': 'pending engineering: the mesh and override materials actually bound on each of the 18 actors can only be read in the running map'},
 'sharedTexture': {'materialSlot': 'MI_K01_EquipA', 'singleSource': {'directory': PK['staging-p2']['path'] + '/textures', 'files': [{'file': PK['staging-p2']['path'] + '/textures/' + t, 'sha256': SUMS['staging-p2']['textures/' + t]} for t in TEX],
                                                                        'colourSpaces': J(os.path.join(D02, 'staging-p2', 'manifest.json'))['textures']},
                   'notASource': {'directory': PK['staging-p1']['path'] + '/textures', 'why': 'left half only; its right half is the neutral fill, so importing it under the same asset names would blank the nine P2 parts'},
                   'comparedToday': texrows, 'packageProof': {'file': PK['staging-p2']['path'] + '/data/atlas-proof.json', 'sha256': SUMS['staging-p2']['data/atlas-proof.json'], 'content': AP},
                   'uvPartition': {'P1': 'UV0 of all 27 files inside u %.5f .. %.5f (left half)' % uvspan['P1'], 'P2': 'UV0 of all 27 files inside u %.5f .. %.5f (right half)' % uvspan['P2'],
                                   'emptyBandAcrossTheCentreLinePx2048': {'P1Side': round(gapP1, 1), 'P2Side': round(gapP2, 1)}, 'uv1': 'second layer SourceProjection on every file (kept from the source projection; not used by the atlas)'},
                   'compatibility': 'one material instance with the three staging-p2 files serves both groups; P1 alone can be bound with it because the left half is identical texel for texel to the frozen P1 atlas',
                   'otherSetsOfThisPackage': 'staging-p3 / staging-p4 use a separate EquipB set and are outside this map'},
 'aoAndNeighbours': {'bake': bake, 'bakeContextRule': 'manifest parts with boundsMax.x >= 640, boundsMin.x <= 900 and |y centre| <= 240, placed from the SourceData batch FBX files; the nine new LOD0 parts of the same group occlude each other; the replaced originals are hidden',
                     'method': 'manifest parts whose box is within 15 cm of a group part, then the sampled distance from the group LOD0 candidates (vertices, triangle centres, edge midpoints) to the bake-time source triangles of that part',
                     'occludersWithin15Cm': neigh, 'boxOverlapOnlyFartherThan15Cm': boxonly, 'sampledGapBetweenTheTwoGroupsCm': round(gap12, 2),
                     'changedOccluders': changed, 'notInTheBakeScene': notinbake, 'sourceLabelsWithin8Cm': labels_near, 'consoleShell': shell,
                     'staleShadows': stale,
                     'result': ('no stale shadow to report. P2: all %d occluders inside the bake distance are the source geometry of the bake day (%s). P1: %d of %d likewise; the one changed occluder is the canopy strut pair (changedOccluders), still in place and at most %.2f cm closer on %d of %d samples'
                                % (len(neigh['P2']), BAKEDAY, len(neigh['P1']) - len(changed), len(neigh['P1']), changed[0]['largestDistanceChangeOnThoseSamplesCm'], changed[0]['candidateSamplesWithin15Cm']['installedCandidateFbx'], changed[0]['candidateSamplesWithin15Cm']['ofSamples'])) if not stale and len(changed) == 1 else 'see staleShadows / changedOccluders',
                     'installGranularity': 'each group carries the mutual occlusion of its own nine new parts, so a group is bound whole; the two groups are %.2f cm apart (sampled), beyond the bake distance, and do not occlude each other in the bake' % gap12},
 'protections': {'parts': prot, 'displayTextPlanes': texts, 'controlsAndCollidersWithin15Cm': controls,
                 'screenFaceRule': 'both packages: no new vertex inside the screen-face rectangle closer than 0.35 cm in front of the face, no screen-face corner or edge midpoint inside a new solid (package checks, display block of each group)',
                 'untouchedByBothPackages': 'screen faces part_00088 / part_00121, text planes instrument0 / instrument1, display rectangles, console bridge and returns, controls, collision, navigation, gameplay'},
 'groups': out_groups,
 'closedFindingsCarriedFromNotesR1': {'package': PK['staging-p1-notes-r1']['path'], 'sha256sums': PK['staging-p1-notes-r1']['sha256sums'],
                                       'implementedInsideOwnBoxes': ['hood as a 0.4 cm sheet with a turned-down front lip and end gussets, open underneath (P1-PR-03; P2-IM-01)', 'handle rail touching the bezel side: gap 0.15 cm before, <= 0.05 cm now (P2-IM-02 the same)', 'atlas split: P1 left half, P2 right half (P1-PR-04)'],
                                       'notImplementedNeedsAuthorisation': ['P1-PR-01 / P2-PR-01: the screen face sits 0.85 cm in front of the bezel (inherited)', 'P1-PR-02 / P2-PR-02: the handle standoffs stop 1.7 cm short of the housing front (inherited)'],
                                       'lodTexelNote': 'LOD2 handles 31.34 % and LOD2 hood 4.54 % of area use a collapsed single colour (far-distance compromise, not validated on GPU)',
                                       'proposals': [PK['staging-p1']['path'] + '/data/proposals-p1.json', PK['staging-p2']['path'] + '/data/proposals-p2.json']},
 'earlierEngineeringEvidence': prior,
 'engineeringCheckPoints': CHECKS,
 'pendingEngineering': ['private import and reopen of the 54 FBX and the three staging-p2 textures', 'mesh and override materials actually bound on the 18 actors in the running map', 'ordinary same-build before / after capture at the normal seat distance', 'dynamic LOD switching', 'the install decision for each group'],
 'result': 'both groups mapped; no incompatibility found; all 18 parts stay pending engineering (private import, live component state, ordinary same-build capture)'}
json.dump(MAP, open(OUTP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('written', OUTP, os.path.getsize(OUTP))
print('uv span', {k: [round(float(x), 5) for x in v] for k, v in uvspan.items()}, 'gap px', round(gapP1, 1), round(gapP2, 1), '| group gap cm', round(gap12, 2))
for r in texrows: print('TEX', r['file'], r['sizePx'], r['channels'], 'same file', r['fileHashesIdentical'], 'left', r['leftHalfU0to0.5'], 'right', r['rightHalfU0.5to1'])
for G in neigh: print(G, 'occluders', len(neigh[G]), [(x['part'], x['name'][:18], x['sampledSurfaceDistanceCm'], x['candidateSamplesWithin15Cm'], x['nativeFileTime'], x['nativeFilesWrittenInThatMinute'], x['geometryChangedSinceBake']) for x in neigh[G]], '| box only', [(x['part'], x['sampledSurfaceDistanceCm']) for x in boxonly[G]])
print('changed', json.dumps(changed, ensure_ascii=False)); print('stale', stale); print('not in bake', notinbake); print('labels', labels_near); print('controls', controls); print('texts', [(t['key'], t['sameAsOriginalContractPlane']) for t in texts])
print('swaps', {f: (len(v), sorted(set(v) & set(IDS + PROT))) for f, v in swaps.items()}, '| naming', naming); print('shell', {k: shell[k] for k in ('sha256sums', 'packageFlagInstalled', 'contentFilesNamedConsoleShell', 'mapNamesConsoleShell', 'mapReferencesOriginalConsoleBridge')}, shell['engineeringReview']['artInstalled'])
print('parts', {G: [(r['id'], r['role'], r['current']['sameAsOriginalContractNative'], r['current']['referencedByCurrentMap'], r['current']['runtimeBindingSameAsContract'], r['source']['manifestEntrySameAsMain599Contract'], [l['triangles'] for l in r['candidate']['lods']]) for r in out_groups[G]['parts']] for G in out_groups})
print('prior', [(p['file'], p['quoted'].get('installed')) for p in prior]); print('oc hashes', {k: v['sameAsOriginalContract'] for k, v in oc_hashes.items()})
