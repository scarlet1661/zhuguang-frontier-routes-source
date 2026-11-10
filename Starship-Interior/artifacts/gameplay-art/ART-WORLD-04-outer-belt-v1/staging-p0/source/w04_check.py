# ART-WORLD-04 outer belt P0 (Claude, MAIN425): read-only check. numpy only. It does not import the kit, the site data or the build step: it reads the exported
# FBX files raw (fbx_raw), assembly.json, markers.json, reuse.json, the contract and the frozen WORLD-02 files, and re-assembles every site from them.
# Usage: python w04_check.py <游戏 root> <folder with fbx/ and data/> [--no-write]
import sys, os, json, hashlib, time
import numpy as np
G, OUT = sys.argv[1:3]; NOW = '--no-write' in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fbx_raw, w04_geom as GE
T0 = time.time()
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
ASM = jl(os.path.join(OUT, 'data', 'assembly.json')); MARK = jl(os.path.join(OUT, 'data', 'markers.json')); REU = jl(os.path.join(OUT, 'data', 'reuse.json')); CON = jl(gp(ASM['contract']['path'])); CS = {s['id']: s for s in CON['sites']}
CHK = []
def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:330]), flush=True)
chk('contract: the assembly names the MAIN425 contract and its three sites', sha(gp(ASM['contract']['path'])) == ASM['contract']['sha256'] and sorted(ASM['sites']) == sorted(CS), {'contract': ASM['contract']['sha256'][:16], 'sites': sorted(ASM['sites'])})
RAW = {}
def piece(rel, root=OUT, lib=False):
    p = gp(rel) if lib else os.path.join(root, rel.replace('/', os.sep))
    if p not in RAW:
        top = fbx_raw.parse_fbx(p); objs = fbx_raw.find(top, 'Objects')[0][2]; mods = [x for x in fbx_raw.find(objs, 'Model') if x[1][1].split(b'\x00')[0].decode() == os.path.splitext(os.path.basename(p))[0]]; assert len(mods) == 1, p
        conns = [c[1] for c in fbx_raw.find(fbx_raw.find(top, 'Connections')[0][2], 'C')]; kids = {c[1] for c in conns if c[2] == mods[0][1][0]}; geo = [g for g in fbx_raw.find(objs, 'Geometry') if g[1][0] in kids][0]
        vv = fbx_raw.find(geo[2], 'Vertices')[0][1][0]; ii = np.array(fbx_raw.find(geo[2], 'PolygonVertexIndex')[0][1][0]); V = np.array(vv, float).reshape(-1, 3); assert len(ii) % 3 == 0 and (ii.reshape(-1, 3)[:, 2] < 0).all() and (ii.reshape(-1, 3)[:, :2] >= 0).all(), 'not triangles'
        F = ii.reshape(-1, 3).copy(); F[:, 2] = -F[:, 2] - 1; m = {'materials': [x[1][1].split(b'\x00')[0].decode() for x in fbx_raw.find(objs, 'Material') if x[1][0] in kids], 'lcl': fbx_raw.props70(mods[0])}; gs = fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0]); RAW[p] = {'T': V[:, [1, 0, 2]][F], 'mats': m['materials'], 'usf': gs['UnitScaleFactor'][0], 'rot': [round(x, 6) for x in m['lcl'].get('Lcl Rotation', [0, 0, 0])], 'axes': [gs['CoordAxis'][0], gs['CoordAxisSign'][0], gs['FrontAxis'][0], gs['FrontAxisSign'][0], gs['UpAxis'][0], gs['UpAxisSign'][0]]}
    return RAW[p]
def place(T, e): M = np.array([e['xAxisUe'], e['yAxisUe'], e['zAxisUe']], float).T; return np.array(e['locationUeCm'], float) + e['scale'] * (T @ M.T), M
BOX = {k: (np.array(v['min'], float), np.array(v['max'], float)) for k, v in CON['keepClearCm'].items()}; files = sorted(os.listdir(os.path.join(OUT, 'fbx'))); usedf = set(); conv = set(); bad_rot = []; wit_err = 0.0
for sid, s in ASM['sites'].items():
    tri = []; owner = []; nnew = nre = 0; slots = set(); dets = []
    for pc in s['pieces']:
        r = piece(pc['fbx']); usedf.add(os.path.basename(pc['fbx'])); conv.add((r['usf'], tuple(r['rot']), tuple(r['axes'])))
        ok = len(r['T']) == pc['triangles'] and r['mats'] == pc['slots']
        if not ok: bad_rot.append(pc['piece'])
        first = next(e for e in s['instances'] if e['piece'] == pc['piece'])
        for w in pc['axisWitnesses']:
            raw = np.array(w['rawFbxCm']); loc = raw[[1, 0, 2]]; wit_err = max(wit_err, float(np.abs(loc - np.array(w['pieceLocalUeCm'])).max()), float(np.abs(place(loc[None, None], first)[0][0, 0] - np.array(w['siteUeCmOfFirstInstance'])).max()))
    for e in s['instances']:
        T, M = place(piece(e['fbx'])['T'], e); dets.append(float(np.linalg.det(M))); tri.append(T); owner += [e['id']] * len(T); nnew += len(T); slots |= set(piece(e['fbx'])['mats'])
    for e in s['reuse']:
        assert sha(gp(e['fbx'])) == e['fbxSha256']; T, M = place(piece(e['fbx'], lib=True)['T'], e); dets.append(float(np.linalg.det(M))); tri.append(T); owner += [e['id']] * len(T); nre += len(T)
    T = np.concatenate(tri); own = np.array(owner, object); b = CS[sid]['triangles']; isre = np.array(['/reuse' in o for o in owner])
    chk(sid + ' budget: every triangle of the site, new pieces and reused LOD2 units, is within the contract number', nnew + nre <= b and s['triangles']['total'] == nnew + nre, {'newGreybox': nnew, 'reusedLod2': nre, 'total': nnew + nre, 'budget': b, 'pieces': len(s['pieces']), 'instances': len(s['instances']), 'reusedUnits': len(s['reuse'])})
    chk(sid + ' materials: the new pieces use at most %d shared grey slots, no texture' % CON['limits']['materialSlots'], len(slots) <= CON['limits']['materialSlots'] and slots <= set(s['greySlots']), {'slots': sorted(slots)})
    hit = {k: GE.tri_box_hits(T, lo, hi, eps=-0.1) for k, (lo, hi) in BOX.items()}
    chk(sid + ' keep-clear: no triangle enters the approach box or the pad box (deeper than 1 mm)', not any(h.any() for h in hit.values()), {k: {'trianglesInside': int(h.sum()), 'owners': sorted(set(own[h].tolist()))[:5]} for k, h in hit.items()} | {'trianglesTested': int(len(T))})
    P_ = T.reshape(-1, 3); dy = np.abs(P_[:, 1]); foot = np.abs(P_[:, 0]) <= 7000; nearpad = foot & (P_[:, 2] > -185) & (P_[:, 2] <= 3500); over = foot & (dy < 6000) & (P_[:, 2] > 3500); ov = sorted(set(np.repeat(own, 3)[over].tolist()))
    chk(sid + ' pad edge: between the pad floor and the keep-clear top nothing comes nearer to the axis than the pad edge', float(dy[nearpad].min()) >= 6000 - 0.1, {'nearestYCm': round(float(dy[nearpad].min()), 1), 'padEdge': 6000,
        'information_overhangAboveTheKeepClearTop': {'what': 'vertices over the pad footprint above Z 3500 (allowed by the contract boxes; listed so that engineering can judge departures)', 'vertices': int(over.sum()), 'lowestZCm': round(float(P_[over][:, 2].min()), 1) if over.any() else None, 'owners': ov[:6]}})
    cop = [h for h in GE.coplanar_pairs(T / 100.0, owner=owner) if not ('/reuse' in h[0] and h[0] == h[1])]
    chk(sid + ' faces: no two faces share a plane with more than 1 mm2 of overlap; no triangle Unreal would drop', not cop and len(GE.ue_drops(T[~isre])) == 0, {'coplanarPairs': len(cop), 'first': [list(map(str, h)) for h in cop[:3]], 'degenerateNewTriangles': int(len(GE.ue_drops(T[~isre])))})
    chk(sid + ' placement: every instance is a proper rotation with a uniform scale', all(abs(d - 1) < 1e-4 for d in dets), {'instances': len(dets), 'maxDeterminantError': round(max(abs(d - 1) for d in dets), 7)})
    g = MARK['sites'][sid]['approachGates']; pts = np.array([q['positionUeCm'] for x in g for q in (x['left'], x['right'])], float); ins = [bool(np.all(p > lo) and np.all(p < hi)) for p in pts for lo, hi in BOX.values()]; ids = {e['id']: e for e in s['instances']}
    okb = all(np.allclose(ids[q['buoyInstance']]['locationUeCm'], q['positionUeCm']) for x in g for q in (x['left'], x['right']))
    chk(sid + ' beacons: three gates, a left and a right beacon each, outside the keep-clear boxes, one buoy instance on each', len(g) == 3 and not any(ins) and okb, {'gatesAtXCm': [x['centreUeCm'][0] for x in g], 'beaconYCm': sorted(set(abs(p[1]) for p in pts.tolist())), 'insideKeepClear': int(sum(ins))})
    if sid == 'outer_hub':
        I5 = jl(gp('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-station-interior-main426.json'))['candidateBoundsCm']; res = {}
        for k, v in I5.items(): h = GE.tri_box_hits(T, np.array(v['min'], float), np.array(v['max'], float), eps=-1.0); res[k] = {'trianglesInside': int(h.sum()), 'owners': sorted(set(own[h].tolist()))[:4]}
        chk(sid + ' interface: the MAIN426 interior and connector candidate volumes are left empty by the exterior greybox', all(v['trianglesInside'] == 0 for v in res.values()), res)
chk('files: every piece FBX is used and every used FBX exists', sorted(usedf) == files, {'fbx': len(files), 'unused': sorted(set(files) - usedf), 'missing': sorted(usedf - set(files))})
chk('FBX: triangles and slot lists equal the assembly; centimetres; the accepted station node convention', not bad_rot and len(conv) == 1 and abs(list(conv)[0][0] - 1.0) < 1e-9, {'mismatched': bad_rot, 'unitScaleFactor': list(conv)[0][0], 'lclRotation': list(list(conv)[0][1]), 'coordFrontUp': list(list(conv)[0][2])})
chk('axis witnesses: raw FBX point -> piece-local UE -> site UE reproduces the stated numbers', wit_err < 0.01, {'maxErrorCm': round(wit_err, 5)})
ru = {u['unit']: u for u in REU['units']}; okr = sha(gp(REU['package']['path'])) == REU['package']['sha256'] and all(sha(gp(u['path'])) == u['sha256'] for u in REU['units']) and all(e['unit'] in ru and ru[e['unit']]['sha256'] == e['fbxSha256'] for s in ASM['sites'].values() for e in s['reuse'])
chk('reuse: every reused unit is a frozen WORLD-02 P1 file with the stated SHA; the package SHA list is unchanged', okr, {'units': len(ru), 'uses': sum(len(s['reuse']) for s in ASM['sites'].values()), 'package': REU['package']['sha256'][:16]})
REP = {'task': 'ART-WORLD-04 outer belt P0 (MAIN425)', 'passed': sum(c['passed'] for c in CHK), 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy; raw FBX read; the kit, the site data and the build step are not imported', 'notChecked': ['collision (engineering-owned)', 'walkable surfaces', 'engine import', 'look in the game'], 'seconds': round(time.time() - T0, 1)}
if not NOW: json.dump(REP, open(os.path.join(OUT, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W04_CHECK', '%d/%d' % (REP['passed'], REP['total']), 'written' if not NOW else 'not written', round(time.time() - T0, 1)); sys.exit(0 if REP['passed'] == REP['total'] else 1)
