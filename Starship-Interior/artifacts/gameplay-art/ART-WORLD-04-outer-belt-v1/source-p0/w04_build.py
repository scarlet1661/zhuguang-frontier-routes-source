# ART-WORLD-04 outer belt P0 (Claude, MAIN425): build step, numpy only. Turns w04_sites.py into piece arrays (npz, for the Blender exporter), assembly.json,
# markers.json, reuse.json and a build log with the self-checks (budgets, slots, keep-clear, coplanar faces, degenerate triangles).
# Usage: python w04_build.py <游戏 root> <work dir>
import sys, os, json, hashlib, time
import numpy as np
G, WORK = sys.argv[1:3]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w04_kit as K, w04_sites as SI, w04_geom as GE, fbx_raw
T0 = time.time(); CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-04-outer-belt-main425.json'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def r1(a): return [round(float(x), 3) for x in np.asarray(a).ravel()]
def r9(a): return [round(float(x), 9) for x in np.asarray(a).ravel()]
CON = json.load(open(gp(CONP), encoding='utf-8')); CS = {s['id']: s for s in CON['sites']}; KC = CON['keepClearCm']
for d in ('npz', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
SH = SI.shared(); PIECES = dict(SH); sites = [f() for f in SI.SITES]
for s in sites:
    for p in s['unique']: assert p.name not in PIECES, p.name; PIECES[p.name] = p
ARR = {}
for name, p in PIECES.items():
    V, F, S = p.arrays(); assert len(F) and np.isfinite(V).all(); ARR[name] = (V, F, S); np.savez(os.path.join(WORK, 'npz', name + '.npz'), V=V, F=F, S=S)
def local_ue(name): V, F, S = ARR[name]; return (V @ K.P.T)[F]                                          # (n, 3, 3) piece-local UE cm
W02A = json.load(open(gp(SI.W02 + '/data/assembly.json'), encoding='utf-8')); W02U = {u['unit']: u for u in W02A['units']}; RT = {}
def reuse_tris(unit, lod):
    if (unit, lod) not in RT:
        L = W02U[unit]['lods'][lod]; path = gp(SI.W02 + '/' + L['fbx']); assert sha(path) == L['fbxSha256']; m = fbx_raw.model_mesh(path, os.path.splitext(os.path.basename(L['fbx']))[0])
        V = np.array(m['vertices'], float); F = np.array(m['polygons'], int); assert F.shape[1] == 3 and len(F) == L['triangles']; RT[(unit, lod)] = (V[:, [1, 0, 2]][F], L, m['materials'])
    return RT[(unit, lod)]
def placed(T, at, M, s=1.0): return np.asarray(at, float) + s * (T @ np.asarray(M, float).T)
BOX = {k: (np.array(v['min'], float), np.array(v['max'], float)) for k, v in KC.items()}
ASM = {'schema': 'w04-p0-assembly/1', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))},
       'frame': 'site-local Unreal centimetres: +X ship forward, +Y right, +Z up; origin = docked ship origin of that site (pad top Z -165, engineering-owned)',
       'fbxConvention': 'raw FBX vertices are native centimetres relative to the piece pivot in the author frame (x right, y forward, z up); UnitScaleFactor 1; node convention of the accepted 006A / 006B / WORLD-02 station pieces (GlobalSettings Coord -X / Front +Y / Up +Z, model Lcl Rotation 0 0 180, absorbed on import, no extra turn). piece-local UE cm = (raw.y, raw.x, raw.z). The reused WORLD-02 units follow the same rule about their own pivot.',
       'placement': 'world (site-local) UE cm = locationUeCm + scale * (xAxisUe * l.x + yAxisUe * l.y + zAxisUe * l.z) for a piece-local UE point l. The axes are the images of the piece-local UE axes; they form a proper rotation. They are not an FRotator: build the transform from the three axes.',
       'collision': 'none authored; the pad, its collision and every walkable surface are engineering-owned (contract floor.collisionOwner)', 'sites': {}}
LOG = {'sites': {}, 'pieces': {}}; MARK = {'schema': 'w04-p0-markers/1', 'frame': ASM['frame'], 'sites': {}}
for name, (V, F, S) in ARR.items():
    T = local_ue(name); a2 = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); LOG['pieces'][name] = {'triangles': int(len(F)), 'slots': PIECES[name].slots, 'ueDegenerateDrops': int(len(GE.ue_drops(T))), 'minAreaCm2': round(float(a2.min() / 2), 3)}
allok = True
for s in sites:
    sid = s['id']; rows = []; owner = []; tri = []; nnew = 0; nre = 0; sl = set(); AI = []; AR_ = []; APc = []
    for p in s['unique']: s['instances'].insert(0, SI.inst(p.name, p.pivot, what=p.what))
    used = []
    for k, it in enumerate(s['instances']):
        T = placed(local_ue(it['piece']), it['locationUeCm'], it['M'], it['scale']); tri.append(T); owner += ['%s#%d' % (it['piece'], k)] * len(T); nnew += len(T); sl |= set(PIECES[it['piece']].slots)
        assert abs(np.linalg.det(it['M']) - 1) < 1e-9
        AI.append({'id': '%s/%03d' % (sid, k), 'piece': it['piece'], 'fbx': 'fbx/%s.fbx' % it['piece'], 'locationUeCm': r9(it['locationUeCm']), 'xAxisUe': r9(it['M'][:, 0]), 'yAxisUe': r9(it['M'][:, 1]), 'zAxisUe': r9(it['M'][:, 2]), 'scale': it['scale'],
                   'boundsUeCm': [r1(T.reshape(-1, 3).min(0)), r1(T.reshape(-1, 3).max(0))], 'what': it['what']})
        if it['piece'] not in used: used.append(it['piece'])
    for k, it in enumerate(s['reuse']):
        T0_, L, mats = reuse_tris(it['unit'], it['lod']); T = placed(T0_, it['locationUeCm'], it['M']); tri.append(T); owner += ['reuse:%s#%d' % (it['unit'], k)] * len(T); nre += len(T)
        AR_.append({'id': '%s/reuse%02d' % (sid, k), 'unit': it['unit'], 'lod': it['lod'], 'fbx': SI.W02 + '/' + L['fbx'], 'fbxSha256': L['fbxSha256'], 'triangles': L['triangles'], 'slotsOfTheUnit': mats, 'locationUeCm': r9(it['locationUeCm']),
                    'xAxisUe': r9(it['M'][:, 0]), 'yAxisUe': r9(it['M'][:, 1]), 'zAxisUe': r9(it['M'][:, 2]), 'scale': 1.0, 'boundsUeCm': [r1(T.reshape(-1, 3).min(0)), r1(T.reshape(-1, 3).max(0))], 'what': it['what']})
    T = np.concatenate(tri); own = np.array(owner, object); hits = {k: GE.tri_box_hits(T, lo, hi, eps=-0.1) for k, (lo, hi) in BOX.items()}
    isnew = np.array([not o.startswith('reuse:') for o in owner]); cop = [h for h in GE.coplanar_pairs(T / 100.0, owner=owner) if not (h[0].startswith('reuse:') and h[0] == h[1])]
    for pn in used:
        V, F, S = ARR[pn]; L = (V @ K.P.T); first = next(i for i in s['instances'] if i['piece'] == pn); wit = []
        for ax, nm in ((0, '+x'), (1, '+y'), (2, '+z')):
            j = int(np.argmax(L[:, ax])); wit.append({'extremeOfPieceLocalUe': nm, 'rawFbxCm': r1(V[j]), 'pieceLocalUeCm': r1(L[j]), 'siteUeCmOfFirstInstance': r1(placed(L[j][None], first['locationUeCm'], first['M'], first['scale'])[0])})
        APc.append({'piece': pn, 'fbx': 'fbx/%s.fbx' % pn, 'shared': pn in SH, 'instances': sum(1 for i in s['instances'] if i['piece'] == pn), 'triangles': int(len(F)), 'slots': PIECES[pn].slots,
                    'boundsPieceLocalUeCm': [r1(L.min(0)), r1(L.max(0))], 'what': PIECES[pn].what, 'axisWitnesses': wit})
    ok = nnew + nre <= s['budget'] and len(sl) <= CON['limits']['materialSlots'] and not any(h.any() for h in hits.values()) and not cop
    allok &= ok
    LOG['sites'][sid] = {'triangles': {'newGreybox': nnew, 'reusedLod2': nre, 'total': nnew + nre, 'budget': s['budget']}, 'greySlots': sorted(sl), 'pieces': len(used), 'instances': len(s['instances']), 'reusedUnits': len(s['reuse']),
                         'keepClearHits': {k: {'triangles': int(h.sum()), 'owners': sorted(set(own[h].tolist()))[:8]} for k, h in hits.items()}, 'coplanarOverlaps': {'pairs': len(cop), 'first': [list(map(str, h)) for h in cop[:8]]},
                         'boundsUeCm': [r1(T.reshape(-1, 3).min(0)), r1(T.reshape(-1, 3).max(0))], 'passed': bool(ok)}
    ASM['sites'][sid] = {'name': s['name'], 'stellarMetres': CS[sid]['stellarMetres'], 'up': CS[sid]['up'], 'role': CS[sid]['role'], 'read': s['read'], 'greySlots': s['slots'], 'greyPreviewColours': {k: SI.GREY[k] for k in s['slots']},
                         'triangles': LOG['sites'][sid]['triangles'], 'pieces': APc, 'instances': AI, 'reuse': AR_}
    gates = []
    for g, x in enumerate(SI.GATES):
        gates.append({'gate': g + 1, 'centreUeCm': [x, 0, SI.BEACON_Z], 'left': {'positionUeCm': [x, -SI.BEACON_Y, SI.BEACON_Z], 'colour': 'amber', 'buoyInstance': next(a['id'] for a in AI if a['what'] == 'gate %d left beacon' % (g + 1))},
                      'right': {'positionUeCm': [x, SI.BEACON_Y, SI.BEACON_Z], 'colour': 'teal', 'buoyInstance': next(a['id'] for a in AI if a['what'] == 'gate %d right beacon' % (g + 1))}})
    MARK['sites'][sid] = {'approachGates': gates}
    print('%-13s new %5d + reused %5d = %5d / %5d | slots %d | keep-clear hits %s | coplanar %d | %s' % (sid, nnew, nre, nnew + nre, s['budget'], len(sl), {k: int(h.sum()) for k, h in hits.items()}, len(cop), 'ok' if ok else 'FAIL'), flush=True)
    for h in cop[:6]: print('    coplanar', h)
    for k, h in hits.items():
        if h.any(): print('    keep-clear', k, sorted(set(own[h].tolist()))[:6])
MARK['assumptions'] = ['The gates sit on the -X side: the ship is taken to arrive along +X and dock nose +X. If engineering arrives from +X, mirror X; the keep-clear box is symmetric.',
                       'left = -Y (port side of an arriving ship) amber, right = +Y teal, as the MAIN262 station mounts. Beacon colour and emission are engineering-owned; the buoy mesh carries grey slots only.',
                       'Beacons stand %d cm from the axis: %d cm outside the approach keep-clear (Y +-%d), at Z %d.' % (SI.BEACON_Y, SI.BEACON_Y - KC['approach']['max'][1], KC['approach']['max'][1], SI.BEACON_Z)]
MARK['sites']['outer_hub']['proposals'] = [{'id': 'outer_hub/connector/padMouth', 'positionUeCm': [0, 6000, -165], 'forward': [0, 1, 0], 'status': 'author proposal: where the connector meets the pad edge'},
                                           {'id': 'outer_hub/terminal/door', 'positionUeCm': [0, 8300, -165], 'forward': [0, 1, 0], 'status': 'author proposal: terminal door; MAIN426 lists the interior entry at Y 8500'}]
MARK['sites']['belt_mine']['proposals'] = [{'id': 'belt_mine/loader/chuteEnd', 'positionUeCm': [0, 6260, 1500], 'status': 'author proposal: end of the loading chute, outside the pad keep-clear'}]
MARK['sites']['silent_relay']['proposals'] = [{'id': 'silent_relay/recovery/cradle', 'positionUeCm': [-2500, 7200, -165], 'status': 'author proposal: the cradle with the relay core'}]
MARK['unknown'] = {'arrivalDirection': None, 'gateSpacingUsedByNavigation': None, 'beaconEmissiveParameters': None, 'serviceOrCargoAnchors': None, 'note': 'engineering fields the author does not know; left empty on purpose'}
RU = {}
for s in sites:
    for it in s['reuse']:
        T0_, L, mats = reuse_tris(it['unit'], it['lod']); e = RU.setdefault(it['unit'], {'unit': it['unit'], 'lod': it['lod'], 'path': SI.W02 + '/' + L['fbx'], 'sha256': L['fbxSha256'], 'triangles': L['triangles'], 'slots': mats,
                                                                                         'assemblyPivot': 'the unit pivot = FBX origin; unit-local UE cm = (raw.y, raw.x, raw.z)', 'boundsUnitLocalUeCm': [r1(T0_.reshape(-1, 3).min(0)), r1(T0_.reshape(-1, 3).max(0))], 'uses': []})
        e['uses'].append({'site': s['id'], 'what': it['what']})
jd({'schema': 'w04-p0-reuse/1', 'note': 'frozen inputs, referenced by path (from the 游戏 root) and SHA256; none is copied, modified or re-exported. LOD2 is used because the greybox budgets count every triangle.',
    'package': {'path': SI.W02 + '/SHA256SUMS.txt', 'sha256': sha(gp(SI.W02 + '/SHA256SUMS.txt')), 'what': 'ART-WORLD-02 near stations P1 (accepted MAIN269)'},
    'greySlotMap': {'rule': 'for the greybox stage engineering may bind the slots of a reused unit to the three grey instances of the site', 'MI_AGP006_HullPanel': 'MI_W04_GreyStructure', 'MI_AGP006_StructureDark': 'MI_W04_GreyDark', 'any other slot of the unit': 'the third grey slot of the site'},
    'units': sorted(RU.values(), key=lambda e: e['unit']), 'higherLods': 'LOD0 / LOD1 of every unit are in the same package folder; switch distances are engineering-owned'}, os.path.join(WORK, 'data', 'reuse.json'))
jd(ASM, os.path.join(WORK, 'data', 'assembly.json')); jd(MARK, os.path.join(WORK, 'data', 'markers.json')); LOG['passed'] = bool(allok); LOG['seconds'] = round(time.time() - T0, 1); jd(LOG, os.path.join(WORK, 'data', 'build-log.json'))
print('W04_BUILD', 'OK' if allok else 'FAILED', 'pieces', len(PIECES), 'degenerate', sum(v['ueDegenerateDrops'] for v in LOG['pieces'].values()), round(time.time() - T0, 1)); sys.exit(0 if allok else 1)
