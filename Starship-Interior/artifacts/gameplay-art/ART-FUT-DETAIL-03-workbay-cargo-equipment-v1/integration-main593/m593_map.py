# ART-FUT-DETAIL-03 integration-main593 (Claude, MAIN593): read-only reuse map of the frozen staging-p3 (15 parts) and staging-p4 (24 parts)
# against the CURRENT sources. Nothing is built, baked or rendered; no package, Unreal asset or save is written.
# Reads: the MAIN593 contract, both packages (SHA256SUMS, manifest, build / check reports, FBX), SourceData (import-manifest, runtime-bindings,
# runtime-cabin-bindings, batch FBX, RuntimeCabin FBX), the plugin source named by the contract and every header that swaps a mesh, the
# play map (byte search for mesh names only) and the native .uasset files (hash only).
# New read-only measurements (d03_geom of the frozen package source): candidates against the runtime upgrade hardware of the cabin
# bindings, first hit behind the runtime text planes that the package checks did not cover, distance to the hull shells.
# Usage: python m593_map.py <game root> <out json>
import os, sys, json, re, hashlib, datetime
import numpy as np
sys.dont_write_bytecode = True
GAME, OUTP = sys.argv[1:3]; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); D03REL = 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1'; D03 = os.path.join(GA, D03REL)
sys.path.insert(0, os.path.join(D03, 'staging-p3', 'source'))
from fbx_raw import model_mesh
from d03_geom import relation, cls, closest_on_tris, near
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def J(p): return json.load(open(p, encoding='utf-8'))
def rel(p): return os.path.relpath(p, GAME).replace('\\', '/')
SD = os.path.join(LAB, 'SourceData'); SRC = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FUT-DETAIL-03-reuse-main593.json'); CON = J(CONP); D03CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FUT-DETAIL-03-workbay-cargo-equipment.json'); D03CON = J(D03CONP)
MAN = J(os.path.join(SD, 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; LABELS = {p['id']: p for p in MAN['labels']}; RB = {a['actor']: a for a in J(os.path.join(SD, 'runtime-bindings.json'))['actors']}
CAB = J(os.path.join(SD, 'runtime-cabin-bindings.json')); REF = {p['id']: p for p in D03CON['referenceParts']}
def boxdist(a0, a1, b0, b1): return float(np.linalg.norm(np.maximum(0, np.maximum(np.array(a0) - np.array(b1), np.array(b0) - np.array(a1)))))
def mesh(path, name, origin): m = model_mesh(path, name); return np.array(m['vertices'], float) * [100, -100, 100] + origin, np.array(m['polygons'], int)
OUT = {'schema': 'main593-replacement-map/1', 'task': 'MAIN593 reuse boundary of DETAIL-03 P3 (main) and P4 (backup)', 'author': 'Claude', 'generatedAt': datetime.datetime.now().isoformat(timespec='seconds'),
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
       'status': 'mapping only. No model, texture, package, Unreal asset or save was changed and nothing was rendered. Whether a part is installed is the engineering decision after native import and an ordinary same-build capture.',
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'detail03Contract': {'path': rel(D03CONP), 'sha256': sha(D03CONP)}}
OUT['sources'] = {k: {'sha256': sha(os.path.join(LAB, *k.split('/'))), 'matchesContract': sha(os.path.join(LAB, *k.split('/'))) == v} for k, v in CON['sourceHashes'].items()}
for k, v in OUT['sources'].items():                           # a source that moved on after the contract is recorded, not refused: the map describes the files as they are now
    if not v['matchesContract']: v['contractSha256'] = CON['sourceHashes'][k]; v['fileTime'] = datetime.datetime.fromtimestamp(os.stat(os.path.join(LAB, *k.split('/'))).st_mtime).isoformat(timespec='seconds')
# ---------------------------------------------------------------- packages
PK = {'main': 'staging-p3', 'backup': 'staging-p4'}; SUMS = {}; OUT['packages'] = {}
for g, d in PK.items():
    P = os.path.join(D03, d); s = os.path.join(P, 'SHA256SUMS.txt'); lines = dict((f, h) for h, f in (l.rstrip('\n').split('  ', 1) for l in open(s, encoding='utf-8')))
    bad = [f for f, h in lines.items() if sha(os.path.join(P, *f.split('/'))) != h]; assert sha(s) == CON[g]['sha256sums'] and not bad, (g, bad)
    m = J(os.path.join(P, 'manifest.json')); b = J(os.path.join(P, 'data', 'build-report.json')); c = J(os.path.join(P, 'data', 'd03-check.json')); assert len(b['parts']) == CON[g]['parts'] and c['pass'] and not c['failures']
    SUMS[g] = lines; OUT['packages'][g] = {'path': rel(P), 'sha256sums': sha(s), 'filesVerifiedAgainstSums': len(lines), 'parts': len(b['parts']), 'triangles': {'original': sum(PARTS[i]['triangles'] for i in b['parts']), 'lods': [b['totals']['LOD%d' % l] for l in range(3)]},
                           'authorFlags': {k: m[k] for k in ('installed', 'unrealVerified', 'gpuVerified')}, 'detail03ContractShaRecorded': m['contract']['sha256'], 'detail03ContractUnchangedSince': m['contract']['sha256'] == OUT['detail03Contract']['sha256'],
                           'existingCheck': {'file': rel(os.path.join(P, 'data', 'd03-check.json')), 'pass': c['pass'], 'pivotControl': m['checks']['pivotControl'], 'outsideOwnBoxCmMax': m['checks']['outsideOwnBoxCmMax'], 'contactPairsLOD0': sum(len(v) for v in c['contacts'].values()),
                                             'contactPairsNotAsOriginal': sum(1 for v in c['contacts'].values() for r in v if 'as before' not in r['kind'])},
                           'existingPreviews': {'boards': rel(os.path.join(P, 'previews', 'boards')), 'renders': len(os.listdir(os.path.join(P, 'previews', 'renders'))), 'note': 'Blender CPU pictures of 2026-10-28 with the ORIGINAL neighbours of that day; reused as they are, not re-rendered'}}
tex = {}
for n in ('T_D03_WorkbayB_BaseColor.png', 'T_D03_WorkbayB_Normal.png', 'T_D03_WorkbayB_ORM.png'):
    a, b_ = sha(os.path.join(D03, 'staging-p3', 'textures', n)), sha(os.path.join(D03, 'staging-p4', 'textures', n)); assert a == b_ == SUMS['main']['textures/' + n] == SUMS['backup']['textures/' + n]
    tex[n] = a
m3 = J(os.path.join(D03, 'staging-p3', 'manifest.json')); m4 = J(os.path.join(D03, 'staging-p4', 'manifest.json'))
OUT['sharedTextures'] = {'rule': 'one WorkbayB set for both groups: import once from staging-p3/textures; the three files in staging-p4/textures are byte-identical',
                         'files': [{'name': n, 'sha256': h, 'referenceOnce': D03REL + '/staging-p3/textures/' + n, 'identicalCopy': D03REL + '/staging-p4/textures/' + n, 'settings': m3['textures']['textures/' + n]} for n, h in tex.items()],
                         'resolution': 2048, 'uvRegion': {'main': m3['atlas']['uvRegion'], 'backup': m4['atlas']['uvRegion']}, 'composeProof': D03REL + '/staging-p3/data/atlas-proof.json'}
OUT['material'] = {'slot': 'MI_D03_WorkbayB', 'slotsPerPart': 1, 'twoSided': False, 'blendMode': 'opaque', 'privateInstanceToCreate': 'one instance for WorkbayB (BaseColor sRGB, Normal DirectX, ORM linear); the installed MI_D03_WorkbayA / MI_D03_WorkbayA_P2 belong to P1 / P2 and their textures are not reused',
                   'ambientOcclusion': 'ORM red is a baked AO of each group in place (not mirrored, not shared with another location): see ao'}
# ---------------------------------------------------------------- current runtime
UMP = os.path.join(LAB, 'Content', 'Wayfarer', 'Maps', 'WayfarerPlay.umap'); um = open(UMP, 'rb').read()
def inmap(name): return name.encode('ascii') in um
swaps = {}
for f in sorted(os.listdir(SRC)):
    if not f.endswith(('.h', '.inl', '.cpp')): continue
    t = open(os.path.join(SRC, f), encoding='utf-8', errors='replace').read()
    if 'SetStaticMesh' in t or 'SetMaterial(' in t or 'CreateAndSetMaterialInstanceDynamic' in t:
        ids = sorted(set(re.findall(r'TEXT\("(part_\d{5})"\)', t)))
        if ids: swaps[f] = ids
G = {g: list(J(os.path.join(D03, d, 'data', 'build-report.json'))['parts']) for g, d in PK.items()}; IDS = G['main'] + G['backup']
srcfiles = {f: open(os.path.join(SRC, f), encoding='utf-8', errors='replace').read() for f in os.listdir(SRC) if f.endswith(('.h', '.inl', '.cpp'))}
named = sorted(f for f, t in srcfiles.items() if any(i in t for i in IDS) or any(PARTS[i]['name'] in t for i in IDS))
FA = srcfiles['WayfarerFreightArt.h']; SIGNS = [{'name': a, 'hiddenLabel': b, 'position': [float(x) for x in c.split(',')], 'min': [float(x) for x in d.split(',')], 'max': [float(x) for x in e.split(',')]}
                                                for a, b, c, d, e in re.findall(r'\{TEXT\("(SIGN_\w+)"\),TEXT\("(text_part_\d+)"\),FVector\(([^)]*)\),FVector\(([^)]*)\),FVector\(([^)]*)\)\}', FA)]
RETIRED = re.findall(r'text_part_\d+', FA[FA.index('Retired()'):]); S226 = [{'label': a, 'text': b, 'position': [float(x) for x in c.split(',')], 'normal': [round(float(x), 3) for x in d.split(',')], 'width': float(w), 'height': float(h)}
                                                                         for a, b, c, d, w, h in re.findall(r'\{TEXT\("(text_part_\d+)"\),TEXT\("([^"]*)"\),\{([^}]*)\},\{([^}]*)\},\{[^}]*\},([\d.]+)f,([\d.]+)f\}', srcfiles['WayfarerSigns226.inl'])]
OUT['currentRuntime'] = {'map': {'path': rel(UMP), 'sha256': sha(UMP), 'method': 'byte search of the map for each original mesh name (batch_NNN_part_NNNNN). Control: part_00240 (replaced by /Game/Inset333 at MAIN333) is absent, part_00242 is present',
                                 'control': {'batch_001_part_00240': inmap('batch_001_part_00240'), 'batch_001_part_00242': inmap('batch_001_part_00242'), 'SM_ServiceRackPocket': inmap('SM_ServiceRackPocket')},
                                 'originalMeshNamesPresent': sum(inmap('%s_%s' % (PARTS[i]['fbx'][:-4], i)) for i in IDS), 'of': len(IDS)},
                         'runtimeMeshOrMaterialSwapsInCode': {f: {'parts': len(v), 'touchesTheseGroups': sorted(set(v) & set(IDS))} for f, v in swaps.items()},
                         'sourceFilesNamingAny39Parts': named,
                         'note': ('installed swaps cover other parts (WayfarerWorkbay589.h: P1, WayfarerWorkbay591.h: P2, WayfarerPump592.h: pump). ' +
                                  ('Files naming the 39 parts: %s. WayfarerWorkbay594.h is the engineering isolated swap of the 15 P3 parts prepared under MAIN594 (private path /Game/Wayfarer/Inspection594/Workbay); it replaces the mesh only when its guard passes '
                                   '(one actor per tag, NoCollision, original mesh path, zero override materials, one slot bound to MI_D03_WorkbayB) and is called from WayfarerCabinPresentation.cpp, which therefore differs from the contract hash.' % ', '.join(named)
                                   if named else 'No plugin source file names one of the 39 parts or their source names.')),
                         'liveComponentState': 'pending engineering: override materials and the mesh actually bound on each of the 39 actors can only be read in the running map (the WFWorkbay591 guard checks count, NoCollision, original mesh path and zero override materials before it swaps)'}
# ---------------------------------------------------------------- per part
TXT = {t['key']: t for t in CAB['texts']}; UPG = [it for it in CAB['items'] if not it['existing']]; KMESH = {}
def kmesh(it):
    if it['id'] not in KMESH: KMESH[it['id']] = mesh(os.path.join(SD, 'RuntimeCabin', 'FBX', it['fbx']), it['id'], it['origin'])
    return KMESH[it['id']]
OUT['groups'] = {}; NEW = {}; ORI = {}
for g, d in PK.items():
    P = os.path.join(D03, d); b = J(os.path.join(P, 'data', 'build-report.json')); c = J(os.path.join(P, 'data', 'd03-check.json')); rows = []
    for pid, v in b['parts'].items():
        p = PARTS[pid]; r = REF[pid]; nat = os.path.join(LAB, 'Content', 'Wayfarer', 'Meshes', r['nativeAsset'].rsplit('/', 1)[1] + '.uasset'); natsha = sha(nat) if os.path.exists(nat) else None
        assert r['nativeAsset'].rsplit('/', 1)[1] == '%s_%s' % (p['fbx'][:-4], pid) and p['slots'] == r['slots'] and np.allclose(p['boundsMin'], r['boundsMin'], atol=1e-6)
        lods = []
        for l in range(3):
            n = v['lods']['LOD%d' % l]['name']; k = 'fbx/%s.fbx' % n; lods.append({'lod': l, 'fbx': '%s/%s/%s' % (D03REL, d, k), 'sha256': SUMS[g][k], 'triangles': v['lods']['LOD%d' % l]['triangles']})
        ORI[pid] = mesh(os.path.join(SD, 'FBX', p['fbx']), pid, p['origin']); NEW[pid] = [mesh(os.path.join(P, 'fbx', v['lods']['LOD%d' % l]['name'] + '.fbx'), v['lods']['LOD%d' % l]['name'], p['origin']) for l in range(3)]
        cont = c['contacts'][v['lods']['LOD0']['name']]; labs = {k.split(' ~ ')[1]: rr for k, rr in c['labels'].items() if k.startswith(pid)}
        overlays = []
        for s in SIGNS:
            lo = np.array(s['position']) + s['min']; hi = np.array(s['position']) + s['max']
            if boxdist(p['boundsMin'], p['boundsMax'], lo, hi) <= 1.0:
                overlays.append({'kind': 'runtime sign mesh', 'name': s['name'], 'asset': '/Game/Wayfarer/Runtime/FreightArt132/Signs/' + s['name'], 'replacesHiddenSourceLabel': s['hiddenLabel'], 'sourceText': LABELS[s['hiddenLabel']]['text'], 'boxUeCm': [np.round(lo, 2).tolist(), np.round(hi, 2).tolist()],
                                 'candidateFaceUnderIt': 'unchanged: package label rays %s cm (LOD0 / 1 / 2)' % ' / '.join('%.6f' % x['maxDistanceChangeCm'] for x in labs[s['hiddenLabel']]) if s['hiddenLabel'] in labs else 'NOT covered by the package check', 'code': 'WayfarerFreightArt.h'})
        for lid, L in LABELS.items():
            if boxdist(p['boundsMin'], p['boundsMax'], L['boundsMin'], L['boundsMax']) <= 3.0 and not any(o.get('replacesHiddenSourceLabel') == lid for o in overlays):
                s2 = next((x for x in S226 if x['label'] == lid), None)
                overlays.append({'kind': 'runtime text widget (Signs226)' if s2 else ('retired source label' if lid in RETIRED else 'source label'), 'label': lid, 'sourceText': L['text'], 'shownText': s2['text'] if s2 else None, 'boxUeCm': [np.round(L['boundsMin'], 2).tolist(), np.round(L['boundsMax'], 2).tolist()],
                                 'distanceToPartBoxCm': round(boxdist(p['boundsMin'], p['boundsMax'], L['boundsMin'], L['boundsMax']), 2), 'coveredByPackageLabelRays': lid in labs})
        upg = []
        for it in UPG:
            dd = boxdist(p['boundsMin'], p['boundsMax'], it['boundsMin'], it['boundsMax'])
            if dd > 15: continue
            e = {'item': it['id'], 'name': it['name'], 'group': it['group'].split('/')[-1], 'kind': it['kind'], 'boxDistanceCm': round(dd, 2)}
            if dd <= 2.0:
                Vq, Tq = kmesh(it); ro = relation(*ORI[pid], Vq, Tq); rn = [relation(V, T, Vq, Tq) for V, T in NEW[pid]]; kk = lambda x: (x or {'kind': 'apart'})['kind']
                e.update({'originalPart': kk(ro), 'candidateLods': [kk(x) for x in rn], 'sameClassAsOriginal': all(cls(x) == cls(ro) for x in rn)})
            upg.append(e)
        rows.append({'id': pid, 'sourceId': r['sourceId'], 'name': p['name'], 'role': v['role'],
                     'current': {'actorTag': pid, 'nativeAsset': r['nativeAsset'], 'nativeFileSha256': natsha, 'nativeSha256InDetail03Contract': r.get('nativeSha256'), 'nativeFileShaSameAsContract': natsha == r.get('nativeSha256'),
                                 'referencedByCurrentMap': inmap('%s_%s' % (p['fbx'][:-4], pid)), 'runtimeBinding': {k: RB[pid][k] for k in ('node', 'kind', 'mechanism', 'collisionEnabled', 'blocksPawn')}, 'cabinBindingItem': any(it['id'] == pid for it in CAB['items']),
                                 'hiddenByRuntimeText': [t['key'] for t in CAB['texts'] if pid in t['hide']], 'slots': p['slots'], 'sourceFbx': p['fbx'], 'triangles': p['triangles'], 'originUeCm': p['origin'], 'boundsUeCm': [np.round(p['boundsMin'], 2).tolist(), np.round(p['boundsMax'], 2).tolist()],
                                 'runtimeSwapInCode': next((f for f, ids_ in swaps.items() if pid in ids_), None)},
                     'candidate': {'lods': lods, 'materialSlot': 'MI_D03_WorkbayB', 'sameModelTransformAsBatch': True},
                     'reuse': {'geometryCheck': 'package d03-check.json: pass', 'contactsLOD0': len(cont), 'contactsNotAsOriginal': [x['name'] for x in cont if 'as before' not in x['kind']], 'pivotControl': 'package pivot-control.json: pass'},
                     'currentOverlays': overlays,
                     'protect': {'neighboursFromPackageCheck': [{'part': x['with'], 'name': x['name'], 'relation': x['kind'].split(' (')[0], 'neighbourIsCandidateOfSameGroup': x['neighbourIsNew']} for x in cont], 'upgradeHardwareWithin15cm': upg,
                                 'collision': 'none on this part (runtime-bindings: collisionEnabled false, blocksPawn false); keep NoCollision', 'mechanism': 'none (runtime-bindings: mechanism false; not a cabin-binding item, not attached to a pivot)'},
                     'pendingEngineering': ['isolated native import / reopen of the three LODs', 'live component state (bound mesh, override materials)', 'ordinary same-build capture before any install decision'],
                     'rollback': 'point the component back to %s with slot %s; delete the private mesh' % (r['nativeAsset'], ', '.join(p['slots']))})
    OUT['groups'][g] = {'package': d, 'parts': rows}
# ---------------------------------------------------------------- runtime text planes the package checks did not cover: what lies behind them, before / after
def ray_first(o, dvec, meshes):
    best = (None, None)
    for name, (V, T) in meshes.items():
        TR = V[T]; e1, e2 = TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(dvec, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - TR[:, 0]
        u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * dvec[None]).sum(1) * inv; t = (e2 * qv).sum(1) * inv; hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
        if hit.any() and (best[0] is None or t[hit].min() < best[0]): best = (float(t[hit].min()), name)
    return best
planes = []
for s in S226:
    L = LABELS[s['label']]; lo, hi = np.array(L['boundsMin']), np.array(L['boundsMax'])
    if min(boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], lo, hi) for i in IDS) > 15: continue
    n = np.array(s['normal']); ax = int(np.argmax(np.abs(n))); dvec = np.zeros(3); dvec[ax] = -np.sign(n[ax]); a, b_ = [i for i in range(3) if i != ax]
    vol_lo = lo.copy(); vol_hi = hi.copy(); (vol_lo if dvec[ax] < 0 else vol_hi)[ax] += dvec[ax] * 30
    ctx = {q: mesh(os.path.join(SD, 'FBX', p['fbx']), q, p['origin']) for q, p in PARTS.items() if 'boundsMin' in p and (np.array(p['boundsMax']) - np.array(p['boundsMin'])).max() < 400 and boxdist(vol_lo, vol_hi, p['boundsMin'], p['boundsMax']) == 0}
    res = {'label': s['label'], 'shownText': s['text'], 'planeUeCm': '%s = %.2f' % ('xyz'[ax], lo[ax]), 'rays': 49, 'partsBehind': sorted(ctx), 'lods': []}
    for l in range(3):
        after = {q: (NEW[q][l] if q in NEW else m_) for q, m_ in ctx.items()}; worst = 0.0; changed = 0; firsts = {}
        for sx in np.linspace(0.02, 0.98, 7):
            for sy in np.linspace(0.02, 0.98, 7):
                o = np.zeros(3); o[ax] = lo[ax]; o[a] = lo[a] + sx * (hi[a] - lo[a]); o[b_] = lo[b_] + sy * (hi[b_] - lo[b_]); t0, n0 = ray_first(o, dvec, ctx); t1, n1 = ray_first(o, dvec, after)
                firsts[n0] = firsts.get(n0, 0) + 1
                if t0 is not None and t1 is not None: dch = abs(t1 - t0); worst = max(worst, dch); changed += dch > 1e-3
                elif (t0 is None) != (t1 is None): changed += 1
        res['lods'].append({'lod': l, 'maxDistanceChangeCm': round(worst, 4), 'raysChangedOver0.001cm': int(changed)})
        if l == 0: res['firstHitOriginal'] = {str(k): v for k, v in firsts.items()}
    planes.append(res)
OUT['runtimeTextPlanesNotInPackageChecks'] = planes
for g in PK:                                                # the runtime signs are wider than the source labels the packages measured: rays over the whole sign footprint
    for r_ in OUT['groups'][g]['parts']:
        for o in r_['currentOverlays']:
            if o['kind'] != 'runtime sign mesh': continue
            lo, hi = np.array(o['boxUeCm'][0]), np.array(o['boxUeCm'][1]); ax = int(np.argmin(hi - lo)); a, b_ = [i for i in range(3) if i != ax]; pid = r_['id']; pc = (np.array(PARTS[pid]['boundsMin']) + PARTS[pid]['boundsMax']) / 2
            dvec = np.zeros(3); dvec[ax] = np.sign(pc[ax] - hi[ax]) or -1.0; start = hi[ax] - dvec[ax] * 2.0; res = []
            for l in range(3):
                worst = 0.0; miss = 0
                for sx in np.linspace(0.02, 0.98, 7):
                    for sy in np.linspace(0.02, 0.98, 7):
                        o_ = np.zeros(3); o_[ax] = start; o_[a] = lo[a] + sx * (hi[a] - lo[a]); o_[b_] = lo[b_] + sy * (hi[b_] - lo[b_]); t0, _ = ray_first(o_, dvec, {pid: ORI[pid]}); t1, _ = ray_first(o_, dvec, {pid: NEW[pid][l]})
                        if t0 is None or t1 is None: miss += 1
                        else: worst = max(worst, abs(t1 - t0))
                res.append({'lod': l, 'maxDistanceChangeCm': round(worst, 6), 'raysWithoutHit': miss})
            o['signFootprintRays'] = {'rays': 49, 'lods': res, 'note': 'MAIN593 measurement over the whole sign box (the package rays cover the narrower source label)'}
            assert all(x['maxDistanceChangeCm'] <= 1e-3 and not x['raysWithoutHit'] for x in res), (pid, o['name'], res)
# ---------------------------------------------------------------- AO: what stood within the bake distance then and now
OUT['ao'] = {'bake': 'Cycles AO of each group in place, 15 cm distance, occluders = the manifest parts of 2026-10-28 around the group (labels, ExteriorP2 / HullArmor / Canopy parts and runtime cabin items were not in the bake scene), replaced originals hidden; d03_bake.py of the packages', 'groups': {}}
swapped = {i: f for f, v in swaps.items() for i in v}
for g in PK:
    ids = G[g]; occ = [q for q, p in PARTS.items() if q not in ids and 'boundsMin' in p and min(boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], p['boundsMin'], p['boundsMax']) for i in ids) <= 15]
    chg = []
    for q in occ:
        if inmap('%s_%s' % (PARTS[q]['fbx'][:-4], q)) and q not in swapped: continue
        Vh, Th = mesh(os.path.join(SD, 'FBX', PARTS[q]['fbx']), q, PARTS[q]['origin']); allv = np.concatenate([NEW[i][0][0] for i in ids]); TR = near(Vh[Th], allv, 16.0); dmin = float(closest_on_tris(allv, TR).min()) if len(TR) else None
        chg.append({'part': q, 'name': PARTS[q]['name'], 'sourcePath': PARTS[q]['sourcePath'], 'change': swapped.get(q, 'not in the current map'), 'inBakeScene': not PARTS[q]['sourcePath'].startswith(('Kestrel/ExteriorP2', 'Kestrel/HullArmor', 'Kestrel/Canopy')),
                    'nearestCandidateVertexCm': None if dmin is None else round(dmin, 2), 'withinBakeDistance': dmin is not None and dmin <= 15})
    add = []
    for it in UPG:
        dd = min(boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], it['boundsMin'], it['boundsMax']) for i in ids)
        if dd <= 15: add.append({'item': it['id'], 'group': it['group'].split('/')[-1], 'kind': it['kind'], 'boxDistanceCm': round(dd, 2), 'nearestPart': min(ids, key=lambda i: boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], it['boundsMin'], it['boundsMax']))})
    OUT['ao']['groups'][g] = {'manifestPartsWithBoxWithin15cm': len(occ), 'occludersChangedSinceTheBake': chg, 'occludersChangedWithinBakeDistance': [x['part'] for x in chg if x['withinBakeDistance'] and x['inBakeScene']],
                              'currentGeometryNotInTheBake': add, 'runtimeSignsOnParts': sorted({o['name'] for r_ in OUT['groups'][g]['parts'] for o in r_['currentOverlays'] if o['kind'] == 'runtime sign mesh'})}
# ---------------------------------------------------------------- native files: a changed file hash is a serialization fact, not a shape fact
import time
OUT['nativeAssets'] = {}
for g in PK:
    R_ = OUT['groups'][g]['parts']; ch = [r_ for r_ in R_ if not r_['current']['nativeFileShaSameAsContract']]; times = set()
    for r_ in R_:
        f = os.path.join(LAB, 'Content', 'Wayfarer', 'Meshes', r_['current']['nativeAsset'].rsplit('/', 1)[1] + '.uasset'); r_['current']['nativeFileTime'] = time.strftime('%Y-%m-%d %H:%M', time.localtime(os.stat(f).st_mtime))
        if r_ in ch: times.add(r_['current']['nativeFileTime'])
    OUT['nativeAssets'][g] = {'fileShaSameAsDetail03Contract': len(R_) - len(ch), 'fileShaChanged': len(ch), 'changedFileTimes': sorted(times),
                              'sourceUnchanged': {k: sha(os.path.join(LAB, *k.split('/'))) == v for k, v in D03CON['sourceHashes'].items() if k.endswith('.fbx') or k.endswith('import-manifest.json')},
                              'reading': ('none changed' if not ch else 'the native files were re-saved (same minute as the P1 / P2 originals, which the MAIN589 / MAIN591 native verification read back as "originalGeometryMatchesSource" with a '
                                          '"nativeSerializationChange"). The batch FBX and the import manifest are byte-identical to the DETAIL-03 contract record, so no shape change is established; the native read-back of these files is pending engineering')}
# ---------------------------------------------------------------- what the brief excludes: where it is, how far from the 39 parts
PIV = {p_['path']: p_ for p_ in CAB['pivots']}
def nearest(lo, hi):
    best = min(IDS, key=lambda i: boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], lo, hi)); return best, round(boxdist(PARTS[best]['boundsMin'], PARTS[best]['boundsMax'], lo, hi), 1)
movers = []
for it in CAB['items']:
    if not it['existing'] or it.get('pivot') not in PIV: continue
    q, dd = nearest(it['boundsMin'], it['boundsMax'])
    if dd <= 15: movers.append({'part': it['id'], 'name': it['name'], 'pivot': it['pivot'].split('/')[-1], 'role': PIV[it['pivot']]['role'], 'nearestOfThe39': q, 'boxDistanceCm': dd})
POINTS = [('power interaction aim point', 'WayfarerInteraction.cpp', (-942, 0, 160)), ('repair panel point', 'WayfarerRepair232.inl', (-835, -108, 187)), ('repair panel point', 'WayfarerRepair232.inl', (-835, 108, 187)),
          ('repair screen point', 'WayfarerRepair232.inl', (-835, -177.645, 186.87)), ('repair screen point', 'WayfarerRepair232.inl', (-835, 177.645, 186.87)), ('engineer robot work point', 'WayfarerEngineerPawn.cpp', (-813.482, 141.669, 1.730)),
          ('engineer robot work point', 'WayfarerEngineerPawn.cpp', (-839.500, 189.549, 125.730)), ('robot duty point', 'WayfarerRobotDutyAudit.cpp', (-500, 150, 92)), ('service tool kit', 'WayfarerServiceToolsPresentation402.inl', (-885, 177, 1.67))]
pts = []
for nm, f, p_ in POINTS:
    assert re.search(r'FVector\(\s*%s\s*,' % re.escape(('%g' % p_[0]) if float(p_[0]).is_integer() else ('%.3f' % p_[0])), srcfiles[f]), (nm, f)
    q, dd = nearest(p_, p_); pts.append({'what': nm, 'code': f, 'pointUeCm': list(p_), 'nearestOfThe39': q, 'boxDistanceCm': dd})
txts = []
for t in CAB['texts']:
    q, dd = nearest(t['position'], t['position'])
    if dd <= 45: txts.append({'key': t['key'], 'positionUeCm': [round(x, 1) for x in t['position']], 'hidesLabels': t['hide'], 'nearestOfThe39': q, 'boxDistanceCm': dd,
                              'state': {'cold': 'always hidden: SetText("cold", "", false) in WayfarerCabinPresentation.cpp; the audit requires it hidden', 'controller0': 'shown when the reliability level is above 0', 'controller1': 'shown when the reliability level is above 1'}.get(t['key'], 'runtime text')})
cols = [{'collider': c_['id'], 'name': c_['name'], 'near': [i for i in IDS if boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], c_['boundsMin'], c_['boundsMax']) <= 0.5][:3], 'note': 'ship-sized shell collider; box test only'} for c_ in MAN['colliders']
        if any(boxdist(PARTS[i]['boundsMin'], PARTS[i]['boundsMax'], c_['boundsMin'], c_['boundsMax']) <= 0.5 for i in IDS)]
OUT['excludedByBrief'] = {'movingPartsOnPivotsWithin15cm': movers, 'runtimeTextsWithin45cm': txts, 'codedPoints': pts, 'collidersTouchingBoxes': cols,
                          'coldChainStatusScreen': 'terminal_cargo at (-310, -78, 197): not near any of the 39 parts; the floating "cold" text over the unit is kept hidden by the presentation code',
                          'none of the 39 is': 'a mechanism, a pivot child, a collider owner, a text / screen owner or hidden by a runtime text (runtime-bindings and runtime-cabin-bindings)'}
json.dump(OUT, open(OUTP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('NATIVE', {g: (v['fileShaSameAsDetail03Contract'], v['fileShaChanged'], v['changedFileTimes'], all(v['sourceUnchanged'].values())) for g, v in OUT['nativeAssets'].items()})
print('MOVERS', movers); print('TEXTS', [(t['key'], t['nearestOfThe39'], t['boxDistanceCm']) for t in txts]); print('POINTS', [(p_['what'], p_['nearestOfThe39'], p_['boxDistanceCm']) for p_ in pts]); print('COLLIDERS', [(c_['collider'], c_['name']) for c_ in cols])
# ---------------------------------------------------------------- console summary
for g in PK:
    R = OUT['groups'][g]['parts']; print(g, 'parts', len(R), 'in map', sum(r['current']['referencedByCurrentMap'] for r in R), 'native sha same as D03 contract', sum(r['current']['nativeFileShaSameAsContract'] for r in R), 'overlays', sum(len(r['currentOverlays']) for r in R),
                                         'upgrade rows measured', sum(1 for r in R for u in r['protect']['upgradeHardwareWithin15cm'] if 'sameClassAsOriginal' in u), 'not same', [(r['id'], u['item']) for r in R for u in r['protect']['upgradeHardwareWithin15cm'] if u.get('sameClassAsOriginal') is False])
    print('   ao changed occluders', OUT['ao']['groups'][g]['occludersChangedSinceTheBake'], '| not in bake', len(OUT['ao']['groups'][g]['currentGeometryNotInTheBake']))
for p in planes: print('PLANE', p['label'], p['shownText'], p['planeUeCm'], 'first hit', p['firstHitOriginal'], p['lods'])
print('packages', {g: (v['detail03ContractUnchangedSince'], v['authorFlags']) for g, v in OUT['packages'].items()}); print('size', os.path.getsize(OUTP))
