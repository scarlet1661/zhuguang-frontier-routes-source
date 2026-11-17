# ART-FUT-DETAIL-02 integration-main601 (Claude, MAIN601): read-only reuse delta map of the frozen staging-p3 (16 control parts: stick,
# throttle, switch strip, keys) and staging-p4 (3 console insert pads) against the CURRENT installation, which since MAIN600 carries the
# staging-p1 / p2 display shells. Nothing is built, baked or rendered; no package, Unreal asset or save is written; no frozen resource is copied.
# Reads: the MAIN601 contract, the original DETAIL-02 contract and its P3 / P4 addendum, the packages (SHA256SUMS, manifest, p34-check data,
# FBX), SourceData (import-manifest, runtime-bindings, runtime-cabin-bindings, batch FBX), every plugin source file, the play map (byte
# search for mesh names only), native .uasset files (hash and time only), earlier engineering review files (hash only).
# New read-only measurements, all light: UV0 range and world z range per candidate FBX; byte comparison of the EquipB files; sampled
# distances (candidate LOD0 triangle corners, centres and edge midpoints against a neighbour's triangles; d03_geom.closest_on_tris, the
# helper of the accepted DETAIL-02 / 03 checks) to compare what each AO bake saw with what stands there now. The package geometry checks
# (MAIN204 / MAIN206 evidence) are quoted, not repeated.
# Usage: python m601_map.py <game root> <out json>
import os, sys, json, re, hashlib, time, datetime
import numpy as np
sys.dont_write_bytecode = True
GAME, OUTP = sys.argv[1:3]
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
D02 = os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1'); SD = os.path.join(LAB, 'SourceData'); EV = os.path.join(LAB, 'Automation', 'Evidence')
SRC = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); MESH = os.path.join(LAB, 'Content', 'Wayfarer', 'Meshes')
sys.path.insert(0, os.path.join(D02, 'staging-p3', 'source')); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
import fbx_raw
from fbx_raw import model_mesh
from d03_geom import closest_on_tris
_parse = fbx_raw.parse_fbx; _parsed = {}
def _cached(path):
    if path not in _parsed: _parsed[path] = _parse(path)
    return _parsed[path]
fbx_raw.parse_fbx = _cached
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
def tris_of(path, model, origin):
    m = model_mesh(path, model); V = np.array(m['vertices'], float) * [100, -100, 100] + origin
    return V[np.array([[q[0], q[k], q[k + 1]] for q in m['polygons'] for k in range(1, len(q) - 1)], int)], m
def sample_points(TR): return np.vstack([TR.reshape(-1, 3), TR.mean(1), (TR[:, 0] + TR[:, 1]) / 2, (TR[:, 1] + TR[:, 2]) / 2, (TR[:, 2] + TR[:, 0]) / 2])
AOCM = 15.0; BAKEDAY = '2026-10-27'
def dist(S, TR):
    """distance of every sample to the triangle set; samples farther than 15 cm from the set's box are not measured (inf)"""
    lo, hi = TR.reshape(-1, 3).min(0), TR.reshape(-1, 3).max(0); m = np.linalg.norm(np.maximum(0, np.maximum(lo - S, S - hi)), axis=1) <= AOCM; d = np.full(len(S), np.inf)
    if m.any(): d[m] = closest_on_tris(S[m], TR)
    return d

CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FUT-DETAIL-02-controls-reuse-main601.json'); CON = J(CONP); OCP = CON['originalContract']['path']; OC = J(OCP); ADP = CON['addendum']['path']; ADD = J(ADP)
MAN = J(os.path.join(SD, 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; LABELS = MAN['labels']; BYNAME = {p['name']: p['id'] for p in MAN['parts']}
RBJ = J(os.path.join(SD, 'runtime-bindings.json')); RB = {a['actor']: a for a in RBJ['actors']}; CAB = J(os.path.join(SD, 'runtime-cabin-bindings.json'))
REF = {p['id']: p for p in CON['parts']}; GROUPS = (('P3', 'main', 'staging-p3'), ('P4', 'backup', 'staging-p4'))
P3 = CON['main']['parts']; P4 = CON['backup']['parts']; IDS = P3 + P4; RINGS = CON['protected']['hiddenOriginalRings']; BARS = ADD['throttleSupport']['protectedBarParts']
DISP = sorted(CON['protected']['acceptedDisplayParts']); PROT = [p['id'] for p in CON['protected']['original']]
def box(i): return PARTS[i]['boundsMin'], PARTS[i]['boundsMax']
def dist_to(ids, lo, hi): return min(boxdist(*box(i), lo, hi) for i in ids)
def meshname(i): return '%s_%s' % (PARTS[i]['fbx'][:-4], i)
def native(i): return os.path.join(MESH, meshname(i) + '.uasset')
_src = {}
def src_tris(q):
    if q not in _src: _src[q] = tris_of(os.path.join(SD, 'FBX', PARTS[q]['fbx']), q, PARTS[q]['origin'])[0]
    return _src[q]

# ---------------------------------------------------------------- packages
PK = {}; SUMS = {}
for g in ('staging-p3', 'staging-p4', 'staging-p1', 'staging-p2'):
    P = os.path.join(D02, g); s = os.path.join(P, 'SHA256SUMS.txt'); lines = [l.rstrip('\n').split('  ', 1) for l in open(s, encoding='utf-8') if l.strip()]
    bad = [f for h, f in lines if not os.path.exists(os.path.join(P, *f.split('/'))) or sha(os.path.join(P, *f.split('/'))) != h]; SUMS[g] = {f: h for h, f in lines}; mp = os.path.join(P, 'manifest.json'); assert not bad, (g, bad)
    PK[g] = {'path': rel(P), 'sha256sums': sha(s), 'listedFiles': len(lines), 'listedFilesNotMatchingToday': bad, 'manifestSha256': sha(mp)}
    if g in CON['packages']:
        PK[g]['sha256sumsSameAsContract'] = PK[g]['sha256sums'] == CON['packages'][g]['sumsSHA256']; PK[g]['manifestSameAsContract'] = PK[g]['manifestSha256'] == CON['packages'][g]['manifestSHA256']; assert PK[g]['sha256sumsSameAsContract'] and PK[g]['manifestSameAsContract'], g
    else: PK[g]['role'] = 'installed at MAIN600 (display shells); read only for the AO comparison'
MANI = {g: J(os.path.join(D02, g, 'manifest.json')) for g in PK}; CHK = J(os.path.join(D02, 'staging-p3', 'data', 'p34-check.json'))
chk_same = sha(os.path.join(D02, 'staging-p3', 'data', 'p34-check.json')) == sha(os.path.join(D02, 'staging-p4', 'data', 'p34-check.json'))

# ---------------------------------------------------------------- current state: map, code, bindings
UMP = os.path.join(LAB, 'Content', 'Wayfarer', 'Maps', 'WayfarerPlay.umap'); um = open(UMP, 'rb').read()
def inmap(i): return meshname(i).encode('ascii') in um
srcfiles = {f: open(os.path.join(SRC, f), encoding='utf-8', errors='replace').read() for f in sorted(os.listdir(SRC)) if f.endswith(('.h', '.inl', '.cpp'))}
swaps = {}
for f, t in srcfiles.items():
    if 'SetStaticMesh' in t or 'SetMaterial(' in t or 'CreateAndSetMaterialInstanceDynamic' in t:
        ids = sorted(set(re.findall(r'TEXT\("(part_\d{5})"\)', t)))
        if ids: swaps[f] = ids
swapped = {}
for f, v in swaps.items():
    for i in v: swapped.setdefault(i, []).append(f)
WATCH = IDS + RINGS + BARS; SIDS = {PARTS[i]['sourceId']: i for i in WATCH}; NAMES = {PARTS[i]['name']: i for i in WATCH}
def named_in(t): return sorted(set([i for i in WATCH if i in t] + [i for n, i in NAMES.items() if re.search(r'\b%s\b' % re.escape(n), t)] + [i for s, i in SIDS.items() if re.search(r'\b%s\b' % re.escape(s), t)]))
naming = {f: named_in(t) for f, t in srcfiles.items() if named_in(t)}
# engineering's own selector of this round (MAIN602) may already exist: a guarded mesh swap of the 16 P3 parts to private assets, nothing else
ENG = sorted(f for f in naming if f.startswith('WayfarerControls602')); naming_other = {f: v for f, v in naming.items() if f not in ENG}
eng_txt = ' '.join(srcfiles[f] for f in ENG); eng_moves = bool(re.search(r'SetRelative|SetWorld(Location|Rotation|Transform)|AddLocal|AddRelative|AttachTo', srcfiles.get('WayfarerControls602.h', '')))
selector602 = {'files': {f: sha(os.path.join(SRC, f)) for f in ENG}, 'names': sorted(set(i for f in ENG for i in naming[f])), 'privatePath': sorted(set(re.findall(r'/Game/Wayfarer/Inspection602/[A-Za-z]+', eng_txt))), 'movesOrAttachesComponents': eng_moves,
               'reading': 'engineering isolated selector written during this task: it swaps the static mesh of the named actors when its guard finds the source mesh, NoCollision and zero override materials; a mesh swap, not a movement binding' if ENG else 'not present when this map was generated'}
NAMING_TXT = ('no plugin source file names them' if not naming else 'the only plugin source files naming them are %s (engineering MAIN602 mesh selector and its audit)' % ', '.join(ENG) if not naming_other else 'plugin source files naming them: %s' % ', '.join(sorted(naming)))
motion_txt = json.dumps(RBJ['motion']); oracle = {f: named_in(open(os.path.join(SD, f), encoding='utf-8').read()) for f in sorted(os.listdir(SD)) if f.endswith('unity-oracle.json')}
FA = srcfiles['WayfarerFreightArt.h']
SIGNS = [{'name': a, 'hiddenLabel': b, 'lo': (np.array([float(x) for x in c.split(',')]) + [float(x) for x in d.split(',')]).tolist(), 'hi': (np.array([float(x) for x in c.split(',')]) + [float(x) for x in e.split(',')]).tolist()}
         for a, b, c, d, e in re.findall(r'\{TEXT\("(SIGN_\w+)"\),TEXT\("(text_part_\d+)"\),FVector\(([^)]*)\),FVector\(([^)]*)\),FVector\(([^)]*)\)\}', FA)]
minute = {}
for f in os.listdir(MESH): minute[mt(os.path.join(MESH, f))] = minute.get(mt(os.path.join(MESH, f)), 0) + 1
D600H = os.path.join(SRC, 'WayfarerCockpit600.h'); D600A = os.path.join(EV, 'Cockpit600', 'asset-installation.json'); a600 = J(D600A)
displays = {'selector': rel(D600H), 'selectorSha256': sha(D600H), 'selectorNamesAll18': all(i in srcfiles['WayfarerCockpit600.h'] for i in DISP), 'installation': rel(D600A), 'installationSha256': sha(D600A), 'installationSaysInstalled': a600.get('installed'),
            'privateAssets': len(a600.get('assets', {})), 'privateAssetsPresentWithRecordedHash': sum(os.path.exists(os.path.join(LAB, *k.split('/'))) and sha(os.path.join(LAB, *k.split('/'))) == v for k, v in a600.get('assets', {}).items()),
            'reading': 'the 18 display parts of staging-p1 / p2 are swapped in at runtime by the MAIN600 selector; their source native files and the map entries stay the originals, so rollback of the displays is independent of this map'}

# ---------------------------------------------------------------- EquipB: one set, shared by both packages
TEX = ('T_K01_EquipB_BaseColor.png', 'T_K01_EquipB_Normal.png', 'T_K01_EquipB_ORM.png')
texrows = [{'file': t, 'stagingP3Sha256': SUMS['staging-p3']['textures/' + t], 'stagingP4Sha256': SUMS['staging-p4']['textures/' + t], 'byteIdentical': SUMS['staging-p3']['textures/' + t] == SUMS['staging-p4']['textures/' + t], 'sameAsPackageManifest': MANI['staging-p3']['atlas']['sha256']['textures/' + t] == SUMS['staging-p3']['textures/' + t]} for t in TEX]
assert all(r['byteIdentical'] and r['sameAsPackageManifest'] for r in texrows)

# ---------------------------------------------------------------- per part; LOD0 samples of the candidates and of the installed displays
SAMP = {}; NEW0 = {}
def add_samples(G, pid, TR):
    pts = sample_points(TR); SAMP.setdefault(G, {'pts': [], 'part': []}); SAMP[G]['pts'].append(pts); SAMP[G]['part'] += [pid] * len(pts); NEW0[pid] = TR
out_groups = {}; zr = {}
for G, role_, pkg in GROUPS:
    P = os.path.join(D02, pkg); rows = []; bymap = {}
    for m in MANI[pkg]['mapping']: bymap.setdefault(m['partId'], []).append(m)
    assert sorted(bymap) == sorted(CON[role_]['parts']), G
    for pid in CON[role_]['parts']:
        p = PARTS[pid]; r = REF[pid]; nat = native(pid); natsha = sha(nat); lods = []
        for m in sorted(bymap[pid], key=lambda x: x['lod']):
            f = os.path.join(P, *m['fbx'].split('/')); name = os.path.splitext(os.path.basename(f))[0]; TR, mm = tris_of(f, name, p['origin']); uv = np.array(mm['uvs']['UVMap'], float); cf = CHK['files'][name]
            assert len(mm['polygons']) == m['triangles'] == cf['triangles'] and mm['materials'] == [m['materialSlot']] and np.abs(np.array(m['originUeCm']) - p['origin']).max() == 0.0, name
            if m['lod'] == 0: add_samples(G, pid, TR)
            zr[(pid, m['lod'])] = (float(TR[..., 2].min()), float(TR[..., 2].max()))
            lods.append({'lod': m['lod'], 'fbx': rel(f), 'sha256': SUMS[pkg][m['fbx']], 'model': name, 'triangles': m['triangles'], 'materialSlots': mm['materials'], 'uvLayers': list(mm['uvs']), 'lclRotation': [float(x) for x in mm['lcl'].get('Lcl Rotation', [0, 0, 0])],
                         'lclSameAsSourceBatchModel': cf.get('lclSameAsBatch'), 'outsideOwnBoxCm': cf.get('outsideOwnBoxCm'), 'worldZCm': [round(zr[(pid, m['lod'])][0], 4), round(zr[(pid, m['lod'])][1], 4)],
                         'uv0': {'uMin': round(float(uv[:, 0].min()), 5), 'uMax': round(float(uv[:, 0].max()), 5), 'vMin': round(float(uv[:, 1].min()), 5), 'vMax': round(float(uv[:, 1].max()), 5)}})
        role = bymap[pid][0]['role']; l0 = lods[0]['model']
        rows.append({'id': pid, 'sourceId': p['sourceId'], 'name': p['name'], 'sourcePath': p['sourcePath'], 'role': role,
                     'source': {'fbx': rel(os.path.join(SD, 'FBX', p['fbx'])), 'model': pid, 'triangles': p['triangles'], 'slots': p['slots'], 'shadow': p['shadow'], 'originUeCm': p['origin'], 'boundsMinUeCm': p['boundsMin'], 'boundsMaxUeCm': p['boundsMax'],
                                'parent': r['parent'], 'sourceTransformRowMajorSourceMetres': r['sourceTransform'], 'manifestEntrySameAsMain601Contract': all(p[k] == r[k] for k in p)},
                     'current': {'actorTag': pid, 'nativeAsset': r['nativeAsset'], 'nativeFile': rel(nat), 'nativeFileSha256': natsha, 'nativeFileTime': mt(nat), 'sameAsOriginalContractNative': natsha == r['nativeSha256'], 'sameAsMain601ContractCurrent': natsha == r['currentNativeSHA256'],
                                 'referencedByCurrentMap': inmap(pid), 'parent': r['currentParent'], 'runtimeBinding': {k: RB[pid][k] for k in ('node', 'kind', 'mechanism', 'collisionEnabled', 'blocksPawn')}, 'runtimeBindingSameAsContract': all(RB[pid][k] == r['currentRuntime'][k] for k in r['currentRuntime']),
                                 'cabinBindingItem': any(it['id'] == pid for it in CAB['items']), 'runtimeMeshOrMaterialSwapInCode': swapped.get(pid)},
                     'candidate': {'package': PK[pkg]['path'], 'lods': lods,
                                   'contactsLod0FromPackageCheck': [{'with': c.get('with'), 'name': c.get('name'), 'neighbourWasTheNewCandidate': c.get('neighbourIsNew'), 'newMinDistCm': c['new']['minDistCm'], 'originalMinDistCm': c['original']['minDistCm'], 'kind': c['kind']} for c in CHK['contacts'].get(l0, [])],
                                   'lodContactsNotKept': [dict(c, lodModel=k) for k, v in CHK['lodContacts'].items() if k.startswith(l0[:-1]) for c in v if not c.get('kept')]},
                     'binding': {'mesh': 'one private static mesh from the three files above (LOD0 / LOD1 / LOD2), bound on the actor tagged %s in place of %s' % (pid, r['nativeAsset']), 'placement': 'unchanged: world UE cm = file vertex x (100, -100, 100) + originUeCm; same parent %s, same component transform, Lcl Rotation (0, 0, 180) as the source batch model' % r['parent'],
                                 'slot': 'slot 0 = MI_K01_EquipB (private material instance, one-sided opaque; the source slot was %s)' % ', '.join(p['slots']), 'collision': 'none before and after (runtime-bindings: collisionEnabled false, blocksPawn false); the candidate FBX carries no UCX', 'mechanism': 'none: static visual on the root node %s' % RB[pid]['node'], 'shadow': 'as the source part (shadow %s)' % str(p['shadow']).lower()},
                     'rollback': {'mesh': r['nativeAsset'], 'overrideMaterials': 0, 'sourceSlots': p['slots'], 'note': 'the source native file is untouched by a private import, so rollback is the original mesh path with zero override materials'},
                     'status': 'pending engineering'})
    out_groups[G] = {'role': role_, 'goalFromContract': CON[role_]['goal'], 'package': PK[pkg]['path'], 'parents': sorted(set(REF[i]['parent'] for i in CON[role_]['parts'])), 'parts': rows,
                     'triangles': {'candidateByLod': CHK['triangles']['byBatchAndLod'][G], 'sourceTotal': CHK['triangles']['original'][G]}, 'uv0Span': {k: (min if k.endswith('Min') else max)(l['uv0'][k] for r in rows for l in r['candidate']['lods']) for k in ('uMin', 'uMax', 'vMin', 'vMax')},
                     'largestBoxExcursionCm': max(l['outsideOwnBoxCm'] or 0 for r in rows for l in r['candidate']['lods'])}
for g, G in (('staging-p1', 'D1'), ('staging-p2', 'D2')):
    for m in MANI[g]['mapping']:
        if m['lod'] == 0: f = os.path.join(D02, g, *m['fbx'].split('/')); add_samples(G, m['partId'], tris_of(f, os.path.splitext(os.path.basename(f))[0], PARTS[m['partId']]['origin'])[0])
for G in SAMP: SAMP[G]['pts'] = np.vstack(SAMP[G]['pts']); SAMP[G]['part'] = np.array(SAMP[G]['part'])
assert sorted(set(SAMP['D1']['part']) | set(SAMP['D2']['part'])) == DISP

# ---------------------------------------------------------------- AO: what each bake saw against what stands there now
OPT2 = os.path.join(GA, 'ART-OPT-02-model-detail-v1', 'candidate-p1', 'fbx', 'batch_010_part_01838.fbx')
def now_tris(q):
    """geometry standing in the game today"""
    if q in DISP: return NEW0[q], 'installed MAIN600 display candidate LOD0'
    if q == 'part_01838': return tris_of(OPT2, 'part_01838', PARTS[q]['origin'])[0], 'installed ART-OPT-02 strut candidate (MAIN382)'
    return src_tris(q), 'source geometry'
def compare(G, q, TRa, TRb):
    S = SAMP[G]['pts']; da = dist(S, TRa); db = dist(S, TRb); w = (da <= AOCM) | (db <= AOCM)
    if not w.any(): return None
    ch = np.abs(np.minimum(da[w], AOCM) - np.minimum(db[w], AOCM)); parts = sorted(set(SAMP[G]['part'][w].tolist()))
    return {'occluder': q, 'occluderName': PARTS[q]['name'], 'sampledDistanceCm': {'inTheBake': round(float(da.min()), 2), 'compared': round(float(db.min()), 2)}, 'samplesWithin15Cm': {'inTheBake': int((da <= AOCM).sum()), 'compared': int((db <= AOCM).sum()), 'ofSamples': len(S)},
            'distanceChangeCm': {'largest': round(float(ch.max()), 3), 'mean': round(float(ch.mean()), 4), 'samplesChangedMoreThan0.1Cm': int((ch > 0.1).sum())}, 'targetPartsInRange': parts}
def classify(q):
    nat = native(q); row = {'sourceFbx': PARTS[q]['fbx'], 'sourceFbxTime': mt(os.path.join(SD, 'FBX', PARTS[q]['fbx'])), 'nativeFileTime': mt(nat), 'nativeFilesWrittenInThatMinute': minute[mt(nat)], 'referencedByCurrentMap': inmap(q), 'runtimeMeshOrMaterialSwapInCode': swapped.get(q)}
    row['state'] = ('display shell installed at MAIN600 (runtime selector)' if q in DISP else 'replaced in place at MAIN382 (ART-OPT-02 struts)' if q == 'part_01838' else 'NOT in the current map' if not row['referencedByCurrentMap'] else 'swapped in code' if row['runtimeMeshOrMaterialSwapInCode'] else
                    'source geometry, native file of the import day' if row['nativeFileTime'][:10] < BAKEDAY else 'source geometry (native file rewritten %s with %d others: bulk re-save, not a geometry change)' % (row['nativeFileTime'], row['nativeFilesWrittenInThatMinute'] - 1))
    return row
ao = {}
for G, role_, pkg in GROUPS:
    own = CON[role_]['parts']; other = P4 if G == 'P3' else P3; S = SAMP[G]['pts']; occ = []; changed = []; cross = []; far = 0
    for q, p in PARTS.items():
        if q in own or 'boundsMin' not in p or dist_to(own, p['boundsMin'], p['boundsMax']) > AOCM: continue
        if q in other:                                       # the bake held BOTH new groups: compare with the other group left as the source parts
            c = compare(G, q, NEW0[q], src_tris(q))
            if c: cross.append(c)
            continue
        TRn, what = now_tris(q); c = compare(G, q, src_tris(q), TRn)
        if c is None: far += 1; continue
        st = classify(q); row = {'part': q, 'name': p['name'], 'sampledDistanceCm': c['sampledDistanceCm']['inTheBake'], 'samplesWithin15Cm': c['samplesWithin15Cm']['inTheBake'], 'state': st['state'], 'nativeFileTime': st['nativeFileTime']}
        occ.append(row)
        if what != 'source geometry': changed.append(dict(c, nowStanding=what))
        elif not st['state'].startswith('source geometry'): changed.append(dict(c, nowStanding=st['state'], unresolved=True))
    ao[G] = {'occludersWithin15Cm': sorted(occ, key=lambda x: (x['sampledDistanceCm'], x['part'])), 'boxNeighboursFartherThan15Cm': far, 'ofSamples': len(S),
             'changedSinceTheBake': sorted(changed, key=lambda x: -x['distanceChangeCm']['largest']), 'ifTheOtherGroupStaysOriginal': sorted(cross, key=lambda x: -x['distanceChangeCm']['largest'])}
rev = {}
for G in ('D1', 'D2'):                                       # the EquipA bakes of the installed displays saw the SOURCE controls and inserts
    own = sorted(set(SAMP[G]['part'].tolist())); rows = []
    for q in IDS:
        if dist_to(own, *box(q)) > AOCM: continue
        c = compare(G, q, src_tris(q), NEW0[q])
        if c: rows.append(dict(c, group='P3' if q in P3 else 'P4'))
    rev[G] = sorted(rows, key=lambda x: -x['distanceChangeCm']['largest'])
unresolved = [dict(x, group=G) for G in ao for x in ao[G]['changedSinceTheBake'] if x.get('unresolved')]
def worst(rows): return max([x['distanceChangeCm']['largest'] for x in rows] or [0.0])

# ---------------------------------------------------------------- special items: throttle bars, boot skirt, rings, carried parts, signs
tb = CHK['throttleBars']; barrows = []
for i, b in enumerate(BARS):
    o = tb['original']['bars'][i]; assert o['bar'] == b
    barrows.append({'bar': b, 'name': PARTS[b]['name'], 'sourcePath': PARTS[b]['sourcePath'], 'slots': PARTS[b]['slots'], 'original': {k: o[k] for k in ('signedGapCm', 'seatedOnHeadTopMm2', 'overhangMm2', 'barBottomAreaMm2')},
                    'candidate': {l: {k: c['bars'][i][k] for k in ('signedGapCm', 'seatedOnHeadTopMm2', 'headTopNormal')} for l, c in tb['candidate'].items()},
                    'today': {'nativeFileSha256': sha(native(b)), 'nativeFileTime': mt(native(b)), 'referencedByCurrentMap': inmap(b), 'runtimeMeshOrMaterialSwapInCode': swapped.get(b), 'runtimeBinding': {k: RB[b][k] for k in ('node', 'kind', 'mechanism', 'collisionEnabled')}}})
throttle = {'head': 'part_00142', 'supportPlaneZCm': {'addendumRestoreTopPlane': ADD['throttleSupport']['restoreTopPlaneZCm'], 'originalHeadTop': tb['original']['headTopZCm'], 'candidateHeadTopByLod': {l: c['headTopZCm'] for l, c in tb['candidate'].items()}, 'candidateFbxMaxZByLod': {'LOD%d' % l: round(zr[('part_00142', l)][1], 8) for l in range(3)}},
            'bars': barrows, 'inheritedCoplanarContact': {k.split('~')[1]: {'totalAreaMm2': v['totalAreaMm2'], 'originalPairTotalAreaMm2': v['originalPairTotalAreaMm2'], 'addedMm2': v['addedMm2']} for k, v in CHK['coplanar'].items() if 'HandleHead' in k},
            'material': {'original': ADD['throttleSupport']['baselineMaterial'], 'candidate': MANI['staging-p3']['material']},
            'failRuleOfThePackageCheck': '|gap| > 1e-4 cm or a seated area differing from the original by more than 0.01 mm2',
            'result': 'support unchanged on LOD0 / 1 / 2: same plane, same signed gap, same seated area per bar; the five bars are the source parts today' if all(r['today']['referencedByCurrentMap'] and not r['today']['runtimeMeshOrMaterialSwapInCode'] and r['today']['nativeFileTime'][:10] < BAKEDAY for r in barrows) else 'CHECK: a bar is not the source part today'}
sk = ADD['bootSkirt']; boot = sk['part']; plate = 'part_00133'; bootc = [c for c in CHK['contacts']['SM_K01_CockpitMesh_0152_Boot_LOD0']]
skirt = {'part': boot, 'authorisedBy': {'file': rel(ADP), 'sha256': sha(ADP), 'sameAsMain601Contract': sha(ADP) == CON['addendum']['sha256']}, 'originalLowerPlaneZCm': sk['originalLowerPlaneZCm'], 'authorisedMinimumZCm': sk['candidateMinimumZCm'], 'plateTopZCm': sk['baseTopZCm'], 'permittedEmbeddingCm': sk['permittedEmbeddingCm'],
         'candidateMinZByLod': {'LOD%d' % l: round(zr[(boot, l)][0], 6) for l in range(3)}, 'embeddingIntoThePlateTopByLodCm': {'LOD%d' % l: round(sk['baseTopZCm'] - zr[(boot, l)][0], 6) for l in range(3)},
         'plateTopToday': {'sourcePlateMaxZCm': round(float(src_tris(plate)[..., 2].max()), 6), 'candidatePlateMaxZByLod': {'LOD%d' % l: round(zr[(plate, l)][1], 6) for l in range(3)}},
         'xyAndUpperBoxUnchanged': 'own source box in x, y and upward on all three files (package check: excursion 0.0 cm with the one z exception)',
         'contactsLod0FromPackageCheck': [{'with': c['with'], 'name': c['name'], 'newMinDistCm': c['new']['minDistCm'], 'originalMinDistCm': c['original']['minDistCm'], 'neighbourInsidePartShare': {'new': c['new'].get('neighbourInsidePartShare'), 'original': c['original'].get('neighbourInsidePartShare')}, 'kind': c['kind']} for c in bootc],
         'dependsOn': 'the plate top at z %.2f under the skirt: the source plate and the candidate plate have the same top height, so the skirt seats the same way whether or not the plate is replaced; the package measured it on the candidate plate' % sk['baseTopZCm']}
skirt['withinTheException'] = all(v >= sk['candidateMinimumZCm'] - 1e-6 for v in skirt['candidateMinZByLod'].values()) and all(v <= sk['permittedEmbeddingCm'] + 1e-6 for v in skirt['embeddingIntoThePlateTopByLodCm'].values())
rings = [{'part': q, 'name': PARTS[q]['name'], 'slots': PARTS[q]['slots'], 'triangles': PARTS[q]['triangles'], 'nativeFileSha256': sha(native(q)), 'nativeFileTime': mt(native(q)), 'referencedByCurrentMap': inmap(q), 'runtimeMeshOrMaterialSwapInCode': swapped.get(q), 'inEitherPackage': q in [m['partId'] for g in ('staging-p3', 'staging-p4') for m in MANI[g]['mapping']],
          'insideTheNewBootShare': next((c['new'].get('neighbourInsidePartShare') for c in bootc if c['with'] == q), None), 'insideTheSourceBootShare': next((c['original'].get('neighbourInsidePartShare') for c in bootc if c['with'] == q), None)} for q in RINGS]
carried = {}
for G in out_groups:
    for r in out_groups[G]['parts']:
        for c in r['candidate']['contactsLod0FromPackageCheck']:
            q = c['with']
            if q in IDS or q in RINGS or q in DISP: continue
            carried.setdefault(q, {'part': q, 'name': PARTS[q]['name'], 'touches': [], **classify(q)}); carried[q]['touches'].append('%s (%s)' % (r['id'], c['kind']))
signs = []
for s in SIGNS:
    d = dist_to(IDS, s['lo'], s['hi'])
    if d > 8: continue
    q = min(IDS, key=lambda i: boxdist(*box(i), s['lo'], s['hi'])); gx, gy = np.meshgrid(np.linspace(s['lo'][0], s['hi'][0], 9), np.linspace(s['lo'][1], s['hi'][1], 21)); pts = np.stack([gx.ravel(), gy.ravel(), np.full(gx.size, s['lo'][2])], 1)
    ds = closest_on_tris(pts, src_tris(q)); dn = {}
    for G, role_, pkg in GROUPS:
        for m in MANI[pkg]['mapping']:
            if m['partId'] == q: f = os.path.join(D02, pkg, *m['fbx'].split('/')); dn['LOD%d' % m['lod']] = closest_on_tris(pts, tris_of(f, os.path.splitext(os.path.basename(f))[0], PARTS[q]['origin'])[0])
    signs.append({'sign': s['name'], 'hidesSourceLabel': s['hiddenLabel'], 'boxUeCm': [r3(s['lo']), r3(s['hi'])], 'nearestPart': q, 'group': 'P3' if q in P3 else 'P4', 'boxDistanceCm': round(d, 2), 'signPlaneAboveSurfaceCm': {'source': [round(float(ds.min()), 4), round(float(ds.max()), 4)], **{k: [round(float(v.min()), 4), round(float(v.max()), 4)] for k, v in sorted(dn.items())}},
                  'largestChangeUnderTheSignCm': {k: round(float(np.abs(v - ds).max()), 4) for k, v in sorted(dn.items())}})
labels_near = [{'label': L['id'], 'sourceText': L['text'], 'boxDistanceCm': round(dist_to(IDS, L['boundsMin'], L['boundsMax']), 2), 'nearestPart': min(IDS, key=lambda i: boxdist(*box(i), L['boundsMin'], L['boundsMax'])), 'shownBy': next((s['name'] for s in SIGNS if s['hiddenLabel'] == L['id']), 'source label or text widget')} for L in LABELS if dist_to(IDS, L['boundsMin'], L['boundsMax']) <= 3]
texts = [{'key': t['key'], 'positionUeCm': r3(t['position']), 'boxDistanceToThe19Cm': round(dist_to(IDS, t['position'], t['position']), 2), 'hide': t['hide'], 'sameAsOriginalContractPlane': all(t[k] == o[k] for k in ('position', 'normal', 'up', 'width', 'height', 'hide'))} for t in CAB['texts'] for o in OC['displayTextPlanes'] if o['key'] == t['key']]
motion = {'runtimeBindingsMotionNamesThem': sorted(i for s, i in SIDS.items() if s in motion_txt), 'movingNodesAmongThem': [n['id'] for n in RBJ['nodes'] if n['id'] in WATCH or n.get('source') in SIDS], 'actorNodes': sorted(set(RB[i]['node'] for i in WATCH)), 'mechanismOrCollisionAmongThem': [i for i in WATCH if RB[i]['mechanism'] or RB[i]['collisionEnabled'] or RB[i]['blocksPawn']],
          'cabinBindingItemsOrPivots': [it['id'] for it in CAB['items'] if it['id'] in WATCH], 'hiddenByRuntimeTextOrHideAlways': [i for i in WATCH if any(PARTS[i]['sourcePath'] in t['hide'] for t in CAB['texts']) or PARTS[i]['sourcePath'] in CAB['hideAlways']],
          'pluginSourceFilesNamingThem': naming, 'engineeringSelectorOfThisRound': selector602, 'unityOracleFilesNamingThem': {k: v for k, v in oracle.items() if v}, 'checked': 'the 16 + 3 parts, the three kept rings and the five throttle bars, by part id, source id and source name',
          'result': ('no movement and no extra component binding: all 27 are static visuals on the root node, no mechanism, no collision, no pivot, not hidden by any runtime text; %s' % NAMING_TXT) if not naming_other and not eng_moves else 'CHECK: see pluginSourceFilesNamingThem',
          'liveComponentState': 'pending engineering: components attached at runtime can only be read in the running map',
          'ifMotionIsAddedLater': 'every candidate keeps the pivot of its source part (stick: plate, boot, grip and thumb cap are four parts with four origins; throttle: base plate, panel, head and the five bars), so a moving stick or throttle would need a common pivot from engineering; nothing in either package assumes one'}
prot = [{'part': p['id'], 'name': p['name'], 'nativeFileSha256': sha(native(p['id'])), 'nativeFileTime': mt(native(p['id'])), 'referencedByCurrentMap': inmap(p['id']), 'runtimeMeshOrMaterialSwapInCode': swapped.get(p['id']), 'manifestEntrySameAsContract': all(PARTS[p['id']][k] == p[k] for k in PARTS[p['id']]),
         'boxDistanceToP3Cm': round(dist_to(P3, p['boundsMin'], p['boundsMax']), 2), 'boxDistanceToP4Cm': round(dist_to(P4, p['boundsMin'], p['boundsMax']), 2)} for p in CON['protected']['original']]
prior = [{'file': rel(e['path']), 'sha256': sha(e['path']), 'sameAsContract': sha(e['path']) == e['sha256']} for e in CON['priorEvidence']]; r206 = J(CON['priorEvidence'][2]['path'])
prior[2]['quoted'] = {k: r206.get(k) for k in ('task', 'state', 'cpuPassed', 'nativeImportReopenPassed', 'automaticLODIntendedDistancePassed', 'automaticLODNote', 'installed')}
ordinary = {'file': rel(CON['ordinaryViews']['path']), 'sha256': sha(CON['ordinaryViews']['path']), 'sameAsContract': sha(CON['ordinaryViews']['path']) == CON['ordinaryViews']['sha256'], 'use': 'cited by path and hash only; the images are engineering originals of the MAIN600 client and are not copied'}

p4dep = {'p3WithoutP4': {'what': 'the P3 AO was baked with the three new insert pads under the controls; left as source pads, the largest sampled distance change on the P3 parts is %.3f cm' % worst(ao['P3']['ifTheOtherGroupStaysOriginal']), 'rows': ao['P3']['ifTheOtherGroupStaysOriginal']},
         'p4WithoutP3': {'what': 'the P4 AO was baked with the 16 new control parts standing on the pads; left as source controls, the largest sampled distance change on the pads is %.3f cm' % worst(ao['P4']['ifTheOtherGroupStaysOriginal']), 'rowsWorstFirst': ao['P4']['ifTheOtherGroupStaysOriginal']},
         'p4AndTheInstalledDisplays': {'what': 'pads under the MAIN600 display shells: largest sampled distance change %.3f cm (what the P4 bake saw: the source shells; now: the installed shells)' % worst([x for x in ao['P4']['changedSinceTheBake'] if x['occluder'] in DISP]), 'rows': [x for x in ao['P4']['changedSinceTheBake'] if x['occluder'] in DISP]},
         'p4AndTheSigns': [s for s in signs if s['group'] == 'P4'],
         'benefitFromPackageFacts': {'geometry': 'same top face and chamfer as the source pads plus a 0.3 cm embedding seam round the visible side', 'material': 'coat_mid zone of the shared atlas (colour of the source mat_0007), baked contact shading of the controls and shells standing on the pads',
                                     'texelDensityPxPerCm': {'P3': CHK['uvAtlasB']['seenDensityMedianPxPerCm_P3'], 'P4': CHK['uvAtlasB']['seenDensityMedianPxPerCm_P4']}, 'triangles': out_groups['P4']['triangles'],
                                     'reading': 'the pads are quiet coated plates; what they add at seat distance is the seam line and the baked contact shading, so their gain is the smaller of the two groups and is for the ordinary capture to judge'},
         'notAPrerequisite': 'P3 seats on the source pads exactly as on the new ones in contact class (package contacts: as before) and the top faces are the same planes; P4 is optional'}

p4disp = [x for x in ao['P4']['changedSinceTheBake'] if x['occluder'] in DISP]; p3disp = [x for x in ao['P3']['changedSinceTheBake'] if x['occluder'] in DISP]; wl = next(x for x in p4disp if x['occluder'] == 'part_00112'); wc = next(x for x in p4disp if x['occluder'] == 'part_00079')
OPEN = [{'id': 'D601-01', 'group': 'P4 only (backup)', 'file': PK['staging-p3']['path'] + '/textures/T_K01_EquipB_ORM.png (red channel = AO; islands of part_00077 and part_00089; same bytes in staging-p4)',
         'difference': 'the pad AO was baked under the SOURCE display housings. Against the installed MAIN600 shells the sampled distance changes by up to %.3f cm on the left pad (under part_00112, %d of %d samples in range change more than 0.1 cm, mean %.3f cm) and up to %.3f cm on the centre pad (under part_00079, %d of %d, mean %.3f cm); the other shell parts in range (clips, handles, bezels) change by at most %.3f cm'
                       % (wl['distanceChangeCm']['largest'], wl['distanceChangeCm']['samplesChangedMoreThan0.1Cm'], wl['samplesWithin15Cm']['inTheBake'], wl['distanceChangeCm']['mean'], wc['distanceChangeCm']['largest'], wc['distanceChangeCm']['samplesChangedMoreThan0.1Cm'], wc['samplesWithin15Cm']['inTheBake'], wc['distanceChangeCm']['mean'],
                          worst([x for x in p4disp if x['occluder'] not in ('part_00112', 'part_00079')])),
         'meaning': 'the baked contact band on the pads follows the foot of the old housings; the new housings stand in the same boxes with chamfered feet, so the band can sit up to that far outside the new foot. Nothing the bake shadowed has gone',
         'engineeringDecision': 'none needed for P3. For P4: look at the foot of the centre and left display on the pads in the ordinary capture; if the band reads wrong, either leave P4 uninstalled or authorise a P4-only AO re-bake as a new package. No re-bake is asked or done here'}]
CHECKS = [
 {'id': 'E601-01', 'topic': 'throttle crossbar support', 'look': 'the five bars on the throttle head: seated, no gap and no flicker where the bar bottoms lie on the head top, at near and far distance',
  'fact': 'head top plane z %.8f on LOD0 / 1 / 2 = the source plane; signed gap %.2e cm and seated area %s mm2 per bar, identical to the source head; the contact is the inherited face-on-face one (added 0.0 mm2); the bars are the source parts today' % (tb['original']['headTopZCm'], tb['original']['bars'][0]['signedGapCm'], ' / '.join('%.1f' % b['seatedOnHeadTopMm2'] for b in tb['original']['bars']))},
 {'id': 'E601-02', 'topic': 'boot skirt (the one authorised box exception)', 'look': 'the foot of the stick boot on its plate: closed all round, no gap and no flicker; the three kept rings must not show through the folds from the seat or standing',
  'fact': 'skirt bottom z %.6f on all three LODs, %.2f cm into the plate top (z %.2f; permitted %.2f); x, y and the upper box unchanged; source plate and candidate plate have the same top height; rings part_00135 / 136 / 137 are the source parts and lie wholly inside the new boot (inside share 1.0, as inside the source boot)' % (zr[(boot, 0)][0], sk['baseTopZCm'] - zr[(boot, 0)][0], sk['baseTopZCm'], sk['permittedEmbeddingCm'])},
 {'id': 'E601-03', 'topic': 'movement and extra bindings', 'look': 'nothing to keep in step: stick, throttle, strip and keys do not move in the current game',
  'fact': 'runtime-bindings: all 27 checked actors are static visuals on the root node, no mechanism, no collision; no motion entry, no cabin pivot and no Unity oracle file names them; %s; components attached at runtime are for engineering to read in the running map' % NAMING_TXT},
 {'id': 'E601-04', 'topic': 'P3 and the old AO', 'look': 'nothing expected: contact shading under plates, keys and the strip should look seated on the pads',
  'fact': 'all %d occluders inside the 15 cm bake range of the P3 parts are the source geometry of the bake day; no installed display shell is inside that range; with the pads left original no sampled distance changes (%.3f cm)' % (len(ao['P3']['occludersWithin15Cm']), worst(ao['P3']['ifTheOtherGroupStaysOriginal']))},
 {'id': 'E601-05', 'topic': 'P4 pads under the installed displays', 'look': 'only if P4 is tried: the dark band on the centre and left pad along the foot of the display housings (see D601-01)', 'fact': OPEN[0]['difference']},
 {'id': 'E601-06', 'topic': 'console signs on the pads (P4)', 'look': 'only if P4 is tried: SIGN_ConsoleComms on the left pad and SIGN_ConsoleManeuver on the right pad stay flat on the surface, no flicker',
  'fact': 'both sign planes lie %.2f cm above the pad top on the source pad and on all three candidate LODs (change 0.0000 cm)' % signs[0]['signPlaneAboveSurfaceCm']['source'][0] if signs else 'no sign within 8 cm'},
 {'id': 'E601-07', 'topic': 'atlas and material', 'look': 'import the three EquipB files once from staging-p3/textures: BaseColor sRGB, Normal linear tangent-space DirectX (green down), ORM linear; a separate private MI_K01_EquipB, one-sided opaque; the installed EquipA set of the displays is not touched',
  'fact': 'the three files are byte-identical in staging-p3 and staging-p4; the throttle head source material mat_0017 is two-sided, the candidate is a closed one-sided solid: look once from below the head for a missing face'},
 {'id': 'E601-08', 'topic': 'LOD', 'look': 'LOD2 drops steps, seams, folds and rings by design but keeps every top and bottom height; judge it only where LOD2 is really selected',
  'fact': 'triangles P3 %s (source %d), P4 %s (source %d); every LOD0 contact is kept at LOD1 and LOD2 (package lodContacts: 0 not kept); the MAIN206 4 m / 8 m switching test did not pass, dynamic LOD is not claimed' % (json.dumps(out_groups['P3']['triangles']['candidateByLod']), out_groups['P3']['triangles']['sourceTotal'], json.dumps(out_groups['P4']['triangles']['candidateByLod']), out_groups['P4']['triangles']['sourceTotal'])},
 {'id': 'E601-09', 'topic': 'small source parts standing on the controls', 'look': 'switch guards and toggles on the strip, the button on the thumb cap, the stick shaft, the throttle stem and the key legends keep their seats and gaps',
  'fact': '%d source neighbours touch or stand on the 19 parts; all are the source parts today and every contact class is as before (package contacts)' % len(carried)}]

MAP = {
 'schema': 'main601-replacement-map/1', 'task': 'MAIN601', 'author': 'Claude', 'generatedAt': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
 'kind': 'read-only reuse delta map of two frozen packages against the current installation; no resource was authored, copied, rebuilt, baked or rendered',
 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'originalContract': {'path': rel(OCP), 'sha256': sha(OCP), 'sameAsMain601Contract': sha(OCP) == CON['originalContract']['sha256']}, 'addendum': {'path': rel(ADP), 'sha256': sha(ADP), 'sameAsMain601Contract': sha(ADP) == CON['addendum']['sha256'], 'sameAsPackageManifest': sha(ADP) == MANI['staging-p3']['addendum']['sha256']},
 'coordinates': 'UE cm, ship origin; candidate and source FBX: world = file vertex x (100, -100, 100) + originUeCm',
 'packages': PK, 'packageCheck': {'file': PK['staging-p3']['path'] + '/data/p34-check.json', 'sha256': SUMS['staging-p3']['data/p34-check.json'], 'sameBytesInBothPackages': chk_same, 'pass': CHK['pass'], 'failures': CHK['failures'], 'uvAtlasB': CHK['uvAtlasB'], 'newNeighboursUsed': CHK['newNeighboursUsed'],
                                   'note': 'one check run covers both groups; it measured the controls against the NEW staging-p1 / p2 display shells where they are neighbours, which is the installation of today'},
 'currentState': {'the19': 'all source imports: native file hashes equal the original-contract values and the play map references the 19 original mesh names; ' + NAMING_TXT,
                  'playMap': {'file': rel(UMP), 'sha256': sha(UMP), 'time': mt(UMP), 'originalMeshNamesPresent': {'the19': sum(inmap(i) for i in IDS), 'rings': sum(inmap(i) for i in RINGS), 'bars': sum(inmap(i) for i in BARS), 'protected': sum(inmap(i) for i in PROT)}, 'absentControl': {'part_00240': inmap('part_00240')}},
                  'sourceHashesOfTheOriginalContract': {k: sha(os.path.join(LAB, *k.split('\\'))) == v for k, v in OC.get('sourceHashes', {}).items()},
                  'runtimeMeshOrMaterialSwapsInCode': {f: {'parts': len(v), 'touchesThe19': sorted(set(v) & set(IDS)), 'touchesRingsOrBars': sorted(set(v) & set(RINGS + BARS)), 'touchesDisplays': len(set(v) & set(DISP))} for f, v in swaps.items()},
                  'installedDisplays': displays, 'liveComponentState': 'pending engineering: the mesh and override materials actually bound on each actor can only be read in the running map'},
 'sharedTexture': {'materialSlot': 'MI_K01_EquipB', 'material': MANI['staging-p3']['material'], 'singleSource': {'directory': PK['staging-p3']['path'] + '/textures', 'files': [{'file': PK['staging-p3']['path'] + '/textures/' + t, 'sha256': SUMS['staging-p3']['textures/' + t]} for t in TEX], 'colourSpaces': MANI['staging-p3']['textures']},
                   'secondCopy': {'directory': PK['staging-p4']['path'] + '/textures', 'relation': 'byte-identical copies of the same three files; reference one directory only'}, 'comparedToday': texrows,
                   'uvSharing': 'P3 and P4 islands are packed together over the whole atlas (no halves): UV0 of the 48 P3 files inside u %.5f .. %.5f, of the 9 P4 files inside u %.5f .. %.5f; package check: 0 overlapping texels, islands more than 8 px apart' % (out_groups['P3']['uv0Span']['uMin'], out_groups['P3']['uv0Span']['uMax'], out_groups['P4']['uv0Span']['uMin'], out_groups['P4']['uv0Span']['uMax']),
                   'compatibility': 'one private material instance with the three files serves either group alone or both; it is a different set from the installed EquipA of the displays and does not touch it'},
 'throttleBarSupport': throttle, 'bootSkirtException': skirt, 'keptOriginalRings': rings, 'motionAndExtraBindings': motion,
 'aoAndNeighbours': {'bake': {'script': PK['staging-p3']['path'] + '/source/p34_bake.py', 'distanceCm': AOCM, 'atlasFileTime': mt(os.path.join(D02, 'staging-p3', 'textures', 'T_K01_EquipB_ORM.png')), 'scene': 'the 19 new LOD0 parts and the three kept rings together, the source cockpit around (manifest parts placed from the batch FBX); the display shells in that scene were the SOURCE shells'},
                     'method': 'manifest parts whose box is within 15 cm of a group part, then sampled distances from the group LOD0 candidates to what the bake saw and to what stands there now; distances are capped at the 15 cm bake range before they are compared',
                     'P3': ao['P3'], 'P4': ao['P4'], 'installedDisplaysAgainstTheNewControls': {'what': 'the EquipA bakes of the installed display shells saw the SOURCE controls and pads; rows compare them with the new parts, worst first', 'centreDisplay': rev['D1'], 'leftDisplay': rev['D2']},
                     'unresolved': unresolved,
                     'result': ('P3 (main): nothing around it changed since the bake and no installed display shell is inside its bake range (%d display rows); the pads left original change nothing (%.3f cm). P4 (backup): baked under the source display housings, largest sampled change against the installed shells %.3f cm (open item D601-01). Installed centre / left display against the new pads %.3f / %.3f cm, against the new controls nothing in range. No vanished occluder, no rebake asked'
                                % (len(p3disp), worst(ao['P3']['ifTheOtherGroupStaysOriginal']), worst(p4disp), worst(rev['D1']), worst(rev['D2']))) if not unresolved else 'see unresolved'},
 'p4BenefitAndDependencies': p4dep,
 'carriedAndSupportingNeighbours': sorted(carried.values(), key=lambda x: x['part']), 'runtimeSignsWithin8Cm': signs, 'sourceLabelsWithin3Cm': labels_near,
 'protections': {'parts': prot, 'displayTextPlanes': texts, 'acceptedDisplayParts': {'count': len(DISP), 'inEitherPackage': sorted(set(DISP) & set(IDS))}, 'untouchedByBothPackages': 'screen faces, text planes, console bridge and returns, the 18 installed display shells, glass, collision, navigation, gameplay'},
 'groups': out_groups,
 'openItems': OPEN, 'engineeringCheckPoints': CHECKS,
 'earlierEngineeringEvidence': prior, 'ordinaryViews': ordinary,
 'pendingEngineering': ['private import and reopen of the 57 FBX and the three EquipB textures', 'mesh, override materials and attached components on the actors in the running map', 'ordinary same-build before / after capture at the normal seat distance', 'dynamic LOD switching (the MAIN206 4 m / 8 m distance test did not pass and is not claimed here)', 'the install decision for each group'],
 'result': 'both groups mapped. P3 (16 parts): no incompatibility found. P4 (3 pads): independent of P3 and optional; one AO dependency on the installed display shells is listed as D601-01 for an engineering decision. All 19 parts stay pending engineering'}
json.dump(MAP, open(OUTP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('written', OUTP, os.path.getsize(OUTP))
S = lambda v, n=1500: json.dumps(v, ensure_ascii=False)[:n]
print('uv', {G: out_groups[G]['uv0Span'] for G in out_groups}, '| box excursion', {G: out_groups[G]['largestBoxExcursionCm'] for G in out_groups}, '| lod contacts not kept', sum(len(r['candidate']['lodContactsNotKept']) for G in out_groups for r in out_groups[G]['parts']))
print('throttle', throttle['supportPlaneZCm'], throttle['result']); print('skirt', S({k: skirt[k] for k in ('candidateMinZByLod', 'embeddingIntoThePlateTopByLodCm', 'plateTopToday', 'withinTheException')})); print('rings', S(rings, 900))
print('motion', S({k: motion[k] for k in list(motion)[:8]}))
for G in ('P3', 'P4'):
    print(G, 'occluders', len(ao[G]['occludersWithin15Cm']), 'far', ao[G]['boxNeighboursFartherThan15Cm'], 'states', sorted(set(x['state'][:60] for x in ao[G]['occludersWithin15Cm'])))
    print('   changed', S([(x['occluder'], x['occluderName'], x['sampledDistanceCm'], x['samplesWithin15Cm'], x['distanceChangeCm'], x['targetPartsInRange'][:6], x['nowStanding'][:30]) for x in ao[G]['changedSinceTheBake']], 2600))
    print('   cross', S([(x['occluder'], x['occluderName'], x['sampledDistanceCm'], x['distanceChangeCm'], len(x['targetPartsInRange'])) for x in ao[G]['ifTheOtherGroupStaysOriginal']], 2600))
for G in rev: print(G, 'reverse', S([(x['occluder'], x['occluderName'], x['group'], x['sampledDistanceCm'], x['samplesWithin15Cm'], x['distanceChangeCm'], x['targetPartsInRange']) for x in rev[G]], 2600))
print('unresolved', unresolved); print('signs', S(signs, 1400)); print('labels', labels_near); print('texts', texts); print('carried', S([(c['part'], c['name'], c['state'][:40], c['touches'][:3]) for c in carried.values()], 2500))
print('result', MAP['aoAndNeighbours']['result']); print('naming', NAMING_TXT, '|', S(selector602, 700)); print('motion result', motion['result'])
for c in CHECKS: print(c['id'], '|', c['fact'][:420])
print('summary', S({'P3parts': [(r['id'], r['role'], r['source']['slots'][0], [l['triangles'] for l in r['candidate']['lods']]) for r in out_groups['P3']['parts']], 'P4parts': [(r['id'], r['role'], r['source']['slots'][0], [l['triangles'] for l in r['candidate']['lods']]) for r in out_groups['P4']['parts']]}, 2500))
print('state', S({'times': sorted(set(r['current']['nativeFileTime'] for G in out_groups for r in out_groups[G]['parts'])), 'same': all(r['current']['sameAsOriginalContractNative'] and r['current']['referencedByCurrentMap'] and r['current']['runtimeBindingSameAsContract'] and r['source']['manifestEntrySameAsMain601Contract'] for G in out_groups for r in out_groups[G]['parts']), 'parents': {G: out_groups[G]['parents'] for G in out_groups}, 'map': MAP['currentState']['playMap'], 'swaps19': {f: v for f, v in MAP['currentState']['runtimeMeshOrMaterialSwapsInCode'].items() if v['touchesThe19'] or v['touchesRingsOrBars']}, 'carried': len(carried), 'carriedStates': sorted(set(c['state'][:50] for c in carried.values())), 'p3occ': len(ao['P3']['occludersWithin15Cm']), 'p4occ': len(ao['P4']['occludersWithin15Cm']), 'atlasTime': MAP['aoAndNeighbours']['bake']['atlasFileTime'], 'prot': [(p['part'], p['nativeFileTime'], p['referencedByCurrentMap'], p['runtimeMeshOrMaterialSwapInCode']) for p in prot]}, 2500))
