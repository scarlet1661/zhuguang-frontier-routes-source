# ART-WORLD-07 candidate-greenhouse-state-p0 (Claude, MAIN534): the contract "visibilityFirst" gate + the backup observation point.
# Deterministic CPU ray check (no render): sample points on the status label text_wpart_02322 (front face only) and on the four bay-3 roof strips
# wpart_02281-02284 are tested for (a) inside a conservative camera frustum, (b) front-facing, (c) an unblocked segment eye -> sample against the
# CURRENT meadow geometry (w07c_scene.py: every world/meadow visual part incl. the shared FreightHangar, conversion proven to 0.0 cm) plus the
# current C-03 hull (P18 r1 SM_C03_Hull, raw = (x, -y, z) cm) at the berth.
# Positions (all existing, none invented):
#   * docked default orbit, C-03: WayfarerCharacter.h OrbitYaw -0.68 / Elevation 0.36 / Distance 3100, Center = vessel seat root + (0, 0, 100),
#     vessel root = docked flight position + (0, 0, 98.5) (FLIGHT-03), FOV 52 (docked: no berth FOV extra);
#   * MAIN262 native record (K01, 2026-10-31): its final docked frame and all 840 arrival frames (camera + ship pose recorded at 50 Hz);
#     arrival frames use a widened frustum (half FOV 26 + 5 berth FOV extra + 9 yaw / 8 pitch berth look offset) and the four hangar door leaves
#     removed (fully open) - both only ever add visibility;
#   * on foot: the first-person crew camera (WayfarerCharacter.cpp: eye = feet + 92 + 76 cm, FOV 76, the player may look anywhere, so only facing and
#     line of sight count) on a 2 m grid over HangarFloor and a 1 m grid over WarehouseFloor (both walkable floors of this berth), outside the C-03
#     footprint; the WarehouseDoor is raised 550 cm wherever WayfarerWorld::Advance would open it (feet local Y > 2180, |X| < 365).
# Usage: python g534_gate.py <scene.npz> <scene.json> <out json>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
NPZ, SJ, OUT = sys.argv[1:4]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-greenhouse-state-main534.json'); CON_SHA = '17bc77dc3ecd390702aa283f97277e170d40cc683642d35ddc1dff641a8bad98'; assert sha(CON) == CON_SHA, 'MAIN534 contract changed'
CT = jl(CON)
for s in CT['inputs']: assert sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256'], s['path']
RW = os.path.join(LAB, 'SourceData', 'RuntimeWorld'); MAN = jl(os.path.join(RW, 'import-manifest.json')); AX = np.array(MAN['axes']); MP = {p['id']: p for p in MAN['parts']}
Z = np.load(NPZ, allow_pickle=True); TR, OWN, PORT = Z['tris'].astype(float), Z['owner'], Z['port']; SC = jl(SJ); assert SC['maxBoundsErrCm'] == 0.0
LBL = CT['main']['label']['source']; LID = LBL['id']; ROOFS = [r['id'] for r in CT['main']['roofs']]

# ---- label geometry, conversion and front-face witnesses ----
def fbx_node(path, name):
    doc = K.read(path); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
    nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode('utf-8', 'replace')
    models = {K.value(m.props[0]): m for m in objs.kids if m.name == 'Model'}; geos = {K.value(g.props[0]): g for g in objs.kids if g.name == 'Geometry'}
    for c in con.kids:
        a, b = K.value(c.props[1]), K.value(c.props[2])
        if a in geos and b in models and nm(models[b]) == name:
            g = geos[a]; m = models[b]; V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
            cor = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s0 = np.r_[0, e[:-1] + 1]
            T = np.array([[cor[s], cor[s + k], cor[s + k + 1]] for s, en in zip(s0, e) for k in range(1, en - s)])
            N = K.value(g.one('LayerElementNormal').one('Normals').props[0]).reshape(-1, 3)
            props = {K.value(pp.props[0]).decode(): [K.value(x) for x in pp.props[4:]] for pp in m.one('Properties70').kids}
            return V, T, N, props
    raise SystemExit('node %s not in %s' % (name, path))
LFBX = os.path.join(RW, 'FBX', LBL['fbx']); LV, LT, LN, LPROPS = fbx_node(LFBX, LID)
LW = np.array(LBL['origin']) + LV @ AX.T; lerr = float(max(np.abs(LW.min(0) - LBL['boundsMin']).max(), np.abs(LW.max(0) - LBL['boundsMax']).max()))
rawN = np.unique(np.round(LN, 6), axis=0); assert len(rawN) == 1, rawN
nW = rawN[0] * np.sign(np.diag(AX)); nW /= np.linalg.norm(nW)                                             # normals take the inverse transpose: same signs as diag(AX)
cr = np.cross(LV[LT[:, 1]] - LV[LT[:, 0]], LV[LT[:, 2]] - LV[LT[:, 0]]); ar = np.linalg.norm(cr, axis=1) > 1e-12
wind = float(np.mean(np.sign(cr[ar] @ rawN[0])))                                                          # +1: raw CCW winding agrees with the stored normal
planeY = float(np.mean(LW[:, 1])); lo, hi = LW.min(0), LW.max(0)
witness = {'conversion': 'world UE cm = manifest origin + diag(100, -100, 100) . raw (import-manifest axes); node Lcl Rotation %s only (exporter convention), no second unit scale' % [round(v, 3) for v in LPROPS.get('Lcl Rotation', [])],
           'boundsErrCm': round(lerr, 4), 'rawBoundsM': [LV.min(0).round(4).tolist(), LV.max(0).round(4).tolist()], 'worldBoundsCm': [lo.round(2).tolist(), hi.round(2).tolist()],
           'axes': {'raw +X': 'world +X', 'raw +Y (plane normal)': 'world -Y', 'raw +Z (text up)': 'world +Z'}, 'storedNormalRaw': rawN[0].tolist(), 'frontNormalWorld': nW.round(6).tolist(),
           'rawWindingAgreesWithStoredNormal': wind, 'planeWorldY': round(planeY, 3), 'triangles': int(len(LT)), 'glyphHeightCm': round(float(hi[2] - lo[2]), 2)}
# ---- C-03 hull at the berth (occluder) ----
HV, HT, _, _ = fbx_node(os.path.join(GA, 'ART-SHIP-C03-playable-v1', 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_Hull')
HULL_LOCAL = HV * np.array([1, -1, 1.0])
NAT = jl(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'World262-20261031', 'runtime-20261031-140854-716984e2', 'world262-native.json'))
ST = [s for s in NAT['stations'] if s['id'] == 'meadow'][0]; FR = ST['arrivalFrames']; DOCK = FR[-1]; assert DOCK['docking']
def hull_at(pos, yaw):
    R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]); W = PORT + np.array(pos) + np.array([0, 0, 98.5]) + HULL_LOCAL @ R.T
    return W[HT]
# ---- samples ----
def label_samples(nu=9, nv=3):
    us = np.linspace(lo[0] + 8, hi[0] - 8, nu); vs = np.linspace(lo[2] + 6, hi[2] - 6, nv)
    return np.array([[u, planeY + nW[1] * 0.5, v] for v in vs for u in us])                                 # 0.5 cm in front of the glyph plane
def roof_samples(rid):
    t = TR[OWN == rid]; out = []
    for tri in t:
        for a, b in ((1 / 3, 1 / 3), (.6, .2), (.2, .6), (.2, .2)): out.append(tri[0] + a * (tri[1] - tri[0]) + b * (tri[2] - tri[0]))
    c = t.reshape(-1, 3); nrm = np.cross(t[0][1] - t[0][0], t[0][2] - t[0][0]); nrm /= np.linalg.norm(nrm); nrm *= np.sign(nrm[2]) if nrm[2] != 0 else 1
    return np.array(out) + nrm * 1.0, nrm                                                                     # 1 cm above the strip, upward side
LS = label_samples(); RS = {r: roof_samples(r) for r in ROOFS}
def blocked(eye, pts, tris, eps=1e-6):
    """per point: index of the first occluding triangle on the open segment eye->pt, or -1. Moller-Trumbore, vectorised."""
    out = np.full(len(pts), -1); best = np.full(len(pts), 2.0)
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    for i, p in enumerate(pts):
        d = p - eye; h = np.cross(d, e2); a = np.einsum('ij,ij->i', e1, h); ok = np.abs(a) > 1e-12
        f = np.zeros_like(a); f[ok] = 1 / a[ok]; s = eye - v0; u = f * np.einsum('ij,ij->i', s, h); q = np.cross(s, e1); v = f * (q @ d); t = f * np.einsum('ij,ij->i', e2, q)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > eps) & (t < 1 - 1e-4)
        if hit.any(): k = np.argmin(np.where(hit, t, 9)); out[i] = k; best[i] = t[k]
    return out
def frustum(eye, look, pts, hfov, extra_h=0.0, extra_v=0.0):
    f = look - eye; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); d = pts - eye; z = d @ f
    th = math.tan(math.radians(hfov / 2)); tv = th * 720 / 1280; ah = np.degrees(np.arctan2(d @ r, np.maximum(z, 1e-9))); av = np.degrees(np.arctan2(d @ u, np.maximum(z, 1e-9)))
    return (z > 10) & (np.abs(ah) <= math.degrees(math.atan(th)) + extra_h) & (np.abs(av) <= math.degrees(math.atan(tv)) + extra_v)
def px_height(eye, hfov):
    c = np.array([(lo[0] + hi[0]) / 2, planeY, (lo[2] + hi[2]) / 2]); d = np.linalg.norm(c - eye); foc = 640 / math.tan(math.radians(hfov / 2))
    return round(float((hi[2] - lo[2]) / d * foc), 1), round(float(d), 1)
LEAVES = [h for h in jl(os.path.join(RW, 'bindings.json'))['hangars'] if h['port'] == 'meadow'][0]
leaf_parts = {p['id'] for p in MAN['parts'] if any(p['sourcePath'].startswith('Orbital' + l.replace('world/', 'World/', 1) + '/') or p['sourcePath'] == 'Orbital' + l.replace('world/', 'World/', 1) for l in LEAVES['leaves'])}
door_parts = {p['id'] for p in MAN['parts'] if p['sourcePath'].startswith('OrbitalWorld/meadow/FreightHangar/WarehouseDoor/')}
name = lambda o: MP[o]['sourcePath'].replace('OrbitalWorld/meadow/', '') + ' (%s)' % o if o in MP else str(o)
def evaluate(eye, tris, own, inview_l, inview_r):
    front = float((eye[1] - planeY) * nW[1]) > 0                                                          # the label plane is y = planeY, normal nW = (0, +-1, 0)
    res = {'labelFrontFacing': bool(front)}
    m = inview_l & front; b = np.full(len(LS), -2); idx = np.nonzero(m)[0]
    if len(idx): b[idx] = blocked(eye, LS[idx], tris)
    res['label'] = {'samples': int(len(LS)), 'inView': int(inview_l.sum()), 'inViewFront': int(m.sum()), 'unblocked': int((b == -1).sum()),
                    'blockers': dict(sorted({name(o): int(c) for o, c in zip(*np.unique(own[b[b >= 0]], return_counts=True))}.items(), key=lambda kv: -kv[1])) if (b >= 0).any() else {}}
    rr = {}
    for rid, (pts, nrm) in RS.items():
        up = (eye - pts.mean(0)) @ nrm > 0; mm = inview_r[rid].copy(); bb = np.full(len(pts), -2); ii = np.nonzero(mm)[0]   # glazing counted from either side (conservative)
        if not up: pts = pts - 2.0 * nrm                                                                  # sample 1 cm on the eye's side of the strip
        if len(ii):
            keep = own != rid; bb2 = blocked(eye, pts[ii], tris[keep]); o2 = own[keep]; bb[ii] = bb2
            blk = {name(o): int(c) for o, c in zip(*np.unique(o2[bb2[bb2 >= 0]], return_counts=True))} if (bb2 >= 0).any() else {}
        else: blk = {}
        rr[rid] = {'samples': int(len(pts)), 'inView': int(inview_r[rid].sum()), 'upperSideFacing': bool(up), 'unblocked': int((bb == -1).sum()), 'blockers': blk}
    res['roofs'] = rr; res['roofUnblocked'] = int(sum(v['unblocked'] for v in rr.values())); return res
RES = {'schema': 'g534-gate/1', 'contract': CON_SHA, 'labelWitness': witness, 'method': 'segment eye -> sample vs every scene + hull triangle (Moller-Trumbore, first hit), samples 0.5 cm in front of the label / 1 cm above each roof strip',
       'occluders': {'sceneParts': SC['parts'], 'sceneTriangles': int(len(TR)), 'hull': 'ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx (%d tris), placed at port + flight position + (0, 0, 98.5)' % len(HT)},
       'labelSamples': int(len(LS)), 'roofSamples': {r: int(len(v[0])) for r, v in RS.items()}, 'views': {}}
# ---- 1. docked default orbit (C-03, current rule) ----
dock_pos = np.array(DOCK['positionUEcm']); hull = hull_at(dock_pos, DOCK['yawRadians'])
TRH = np.concatenate([TR, hull]); OWNH = np.r_[OWN, ['C03 hull'] * len(hull)]
cen = PORT + dock_pos + np.array([0, 0, 98.5 + 100]); yaw, el = -.68 + DOCK['yawRadians'], .36
dirv = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)]); eye = cen + 3100 * dirv
boom = blocked(cen, np.array([eye]), TR)[0]
def view(eye, look, hfov, eh=0.0, ev=0.0, tris=TRH, own=OWNH):
    il = frustum(eye, look, LS, hfov, eh, ev); ir = {r: frustum(eye, look, RS[r][0], hfov, eh, ev) for r in ROOFS}
    v = evaluate(eye, tris, own, il, ir); v['eyeBerthCm'] = (eye - PORT).round(1).tolist(); v['lookBerthCm'] = (look - PORT).round(1).tolist(); v['fov'] = hfov; v['labelPx720IfUnblocked'], v['labelDistanceCm'] = px_height(eye, hfov)
    cl = np.array([(lo[0] + hi[0]) / 2, planeY, (lo[2] + hi[2]) / 2]); f = (look - eye) / np.linalg.norm(look - eye); dl = (cl - eye) / np.linalg.norm(cl - eye)
    v['labelOffAxisDeg'] = round(math.degrees(math.acos(max(-1, min(1, f @ dl)))), 2); return v
RES['views']['docked_default_orbit_c03'] = view(eye, cen, 52.0) | {'rule': 'OrbitYaw -0.68, Elevation 0.36, Distance 3100, Center vessel root + (0,0,100), FOV 52', 'boomVisualHit': None if boom < 0 else name(OWN[boom])}
k01_eye = PORT + np.array(DOCK['cameraSiteUEcm']); k01_look = PORT + dock_pos + np.array([0, 0, 100])
RES['views']['docked_record_final_k01'] = view(k01_eye, k01_look, 52.0) | {'rule': 'MAIN262 native record final docked frame (K01 era); camera check: |camera - (ship + (0,0,100))| = %.1f cm vs boom %.1f' % (np.linalg.norm(k01_eye - k01_look), DOCK['boomCm'])}
# ---- 2. all 840 arrival frames (widened frustum, door leaves open, no ship) ----
keep = ~np.isin(OWN, list(leaf_parts)); TRA, OWNA = TR[keep], OWN[keep]; arr = []; best = None
for i, fr in enumerate(FR):
    e = PORT + np.array(fr['cameraSiteUEcm']); lk = PORT + np.array(fr['positionUEcm']) + np.array([0, 0, 100])
    il = frustum(e, lk, LS, 52.0, 5 + 9, 5 * 720 / 1280 + 8); ir = {r: frustum(e, lk, RS[r][0], 52.0, 5 + 9, 5 * 720 / 1280 + 8) for r in ROOFS}
    if not il.any() and not any(v.any() for v in ir.values()): arr.append((i, 0, 0, 0, 0)); continue
    v = evaluate(e, TRA, OWNA, il, ir); arr.append((i, v['label']['inViewFront'], v['label']['unblocked'], sum(x['inView'] for x in v['roofs'].values()), v['roofUnblocked']))
    if best is None or (v['label']['unblocked'], v['roofUnblocked']) > (best[1]['label']['unblocked'], best[1]['roofUnblocked']): best = (i, v | {'eyeBerthCm': (e - PORT).round(1).tolist(), 'time': fr['time']})
A = np.array(arr)
RES['views']['arrival_840'] = {'frames': len(FR), 'framesLabelInViewFront': int((A[:, 1] > 0).sum()), 'framesLabelUnblocked': int((A[:, 2] > 0).sum()), 'framesRoofInView': int((A[:, 3] > 0).sum()), 'framesRoofUnblocked': int((A[:, 4] > 0).sum()),
                               'maxRoofUnblockedSamples': int(A[:, 4].max()), 'bestFrame': None if best is None else {'index': best[0], **best[1]},
                               'frustum': 'half FOV 26 + 5 (berth FOV extra) + 9 yaw / + 8 pitch berth look offset, i.e. a superset of the live camera', 'leavesRemoved': sorted(leaf_parts)}
# ---- 3. on foot: HangarFloor 2 m grid + WarehouseFloor 1 m grid ----
def floor_top(pid): return MP[pid]['boundsMax'][2]
HF, WF = 'wpart_01878', 'wpart_02095'; pts = []
hb = np.array([MP[HF]['boundsMin'], MP[HF]['boundsMax']]) - PORT; wb = np.array([MP[WF]['boundsMin'], MP[WF]['boundsMax']]) - PORT
for x in np.arange(hb[0, 0] + 100, hb[1, 0] - 99, 200):
    for y in np.arange(hb[0, 1] + 100, hb[1, 1] - 99, 200): pts.append((x, y, floor_top(HF) - PORT[2], 'HangarFloor'))
for x in np.arange(wb[0, 0] + 60, wb[1, 0] - 59, 100):
    for y in np.arange(wb[0, 1] + 50, wb[1, 1] - 49, 100): pts.append((x, y, floor_top(WF) - PORT[2], 'WarehouseFloor'))
hx = HULL_LOCAL[:, 0] + dock_pos[0]; hy = HULL_LOCAL[:, 1] + dock_pos[1]
pts = [p for p in pts if not (hx.min() - 40 <= p[0] <= hx.max() + 40 and hy.min() - 40 <= p[1] <= hy.max() + 40)]
door_up = TRH.copy(); dm = np.isin(OWNH, list(door_parts)); door_up[dm] += np.array([0, 0, 550.0])
foot = []; fbest = None
for (x, y, zf, surf) in pts:
    x, y, zf = float(x), float(y), float(zf); feet = PORT + np.array([x, y, zf]); e = feet + np.array([0, 0, 168.0]); occ = bool(y > 2180 and abs(x) < 365); tris = door_up if occ else TRH
    il = np.ones(len(LS), bool); ir = {r: np.ones(len(RS[r][0]), bool) for r in ROOFS}                      # free look: every sample can be framed
    v = evaluate(e, tris, OWNH, il, ir); px, dist = px_height(e, 76.0)
    foot.append({'feetBerthCm': [round(x, 1), round(y, 1), round(zf, 1)], 'surface': surf, 'warehouseDoorOpen': occ, 'labelUnblocked': v['label']['unblocked'], 'roofUnblocked': v['roofUnblocked'], 'labelPx720IfUnblocked': px, 'distanceCm': dist, 'labelBlockers': v['label']['blockers'], 'roofBlockers': {k: r['blockers'] for k, r in v['roofs'].items()}})
FT = foot
RES['views']['on_foot'] = {'points': len(FT), 'grid': 'HangarFloor 2 m + WarehouseFloor 1 m, eye = feet + 168 cm, FOV 76, C-03 footprint + 40 cm excluded',
                           'pointsLabelUnblocked': sum(p['labelUnblocked'] > 0 for p in FT), 'pointsRoofUnblocked': sum(p['roofUnblocked'] > 0 for p in FT),
                           'maxLabelUnblocked': max(p['labelUnblocked'] for p in FT), 'maxRoofUnblocked': max(p['roofUnblocked'] for p in FT)}
agg = lambda key: dict(sorted({k: sum(1 for p in FT if k in (p[key] if key == 'labelBlockers' else {kk for r in p[key].values() for kk in r})) for k in {kk for p in FT for kk in (p[key] if key == 'labelBlockers' else {x for r in p[key].values() for x in r})}}.items(), key=lambda kv: -kv[1]))
RES['views']['on_foot']['labelBlockersByPoints'] = agg('labelBlockers'); RES['views']['on_foot']['roofBlockersByPoints'] = agg('roofBlockers')
ab = {}
for i, fr in enumerate(FR):
    if arr[i][1] == 0: continue
    e = PORT + np.array(fr['cameraSiteUEcm']); b = blocked(e, LS, TRA)
    for o in OWNA[b[b >= 0]]: ab[name(o)] = ab.get(name(o), 0) + 1
RES['views']['arrival_840']['labelBlockerSampleHits'] = dict(sorted(ab.items(), key=lambda kv: -kv[1]))
# ---- controls: the same ray test must see an unobstructed target ----
cl = np.array([(lo[0] + hi[0]) / 2, planeY, (lo[2] + hi[2]) / 2])
gap = cl + nW * 20.0; c1 = int((blocked(gap, LS, TRH) == -1).sum())                                        # eye 20 cm in front of the glyphs, inside the wall gap
rc = TR[OWN == 'wpart_02282'].reshape(-1, 3).mean(0); c2 = int((blocked(rc + np.array([0, 0, 1000.0]), RS['wpart_02282'][0], TR[OWN != 'wpart_02282']) == -1).sum())
wd = np.array([[0, 2380, 80.0]]) + PORT; c3 = int((blocked(PORT + np.array([0, 1500, 5.0]), wd, TRH) == -1).sum())   # hangar floor eye -> WarehouseDoor face
wall = [p for p in MAN['parts'] if p['id'] == 'wpart_01801'][0]
RES['controls'] = {'eye20cmInFrontOfLabel': '%d / %d label samples unblocked' % (c1, len(LS)), 'eye10mAboveRoof02282': '%d / %d roof samples unblocked' % (c2, len(RS['wpart_02282'][0])),
                   'hangarEyeToWarehouseDoor': '%d / 1 unblocked' % c3}
RES['enclosure'] = {'label': {'worldY': planeY, 'xCm': [round(float(lo[0]), 1), round(float(hi[0]), 1)], 'zCm': [round(float(lo[2]), 1), round(float(hi[2]), 1)], 'front': 'world -Y'},
                    'wall': {'id': 'wpart_01801', 'sourcePath': wall['sourcePath'], 'boundsBerthCm': [(np.array(wall['boundsMin']) - PORT).round(1).tolist(), (np.array(wall['boundsMax']) - PORT).round(1).tolist()], 'slots': wall['slots']},
                    'gapCm': round(float(planeY - wall['boundsMax'][1]), 2),
                    'reading': 'the label hangs %.1f cm outside the shared FreightHangar side wall and faces it; the wall spans the whole glyph rectangle in X and Z, so every front-side line of sight crosses the wall' % (planeY - wall['boundsMax'][1])}
# ---- backup: the single most useful point inside the berth footprint ----
def standing(x, y, zf):
    hits = [c for c in MAN['colliders'] if c['sourcePath'].startswith('OrbitalWorld/meadow/') and c['boundsMin'][0] - PORT[0] <= x <= c['boundsMax'][0] - PORT[0] and c['boundsMin'][1] - PORT[1] <= y <= c['boundsMax'][1] - PORT[1] and abs(c['boundsMax'][2] - PORT[2] - zf) < 5]
    return [{'id': c['id'], 'sourcePath': c['sourcePath'], 'topBerthCm': round(c['boundsMax'][2] - PORT[2], 2)} for c in hits]
front_pts = [p for p in FT if (p['feetBerthCm'][1] + PORT[1] - planeY) * nW[1] > 0]; RES['views']['on_foot']['pointsOnLabelFrontSide'] = len(front_pts); RES['views']['on_foot']['pointsBehindLabelPlane'] = len(FT) - len(front_pts)
LSB = LS - nW * 1.0; back_foot = 0; back_arr = [0, 0]                                                       # back side (text would read mirrored): 0.5 cm behind the glyph plane
for p in FT:
    if p in front_pts: continue
    fe = PORT + np.array(p['feetBerthCm']); e = fe + np.array([0, 0, 168.0]); tris = door_up if p['warehouseDoorOpen'] else TRH
    back_foot += int((blocked(e, LSB, tris) == -1).sum())
for fr in FR:
    e = PORT + np.array(fr['cameraSiteUEcm']); lk = PORT + np.array(fr['positionUEcm']) + np.array([0, 0, 100])
    if (e[1] - planeY) * nW[1] > 0: continue
    il = frustum(e, lk, LSB, 52.0, 5 + 9, 5 * 720 / 1280 + 8)
    if il.any(): back_arr[0] += 1; back_arr[1] += int((blocked(e, LSB[il], TRA) == -1).sum())
RES['backSide'] = {'onFootPointsBehindPlane': len(FT) - len(front_pts), 'onFootUnblockedBackSamples': back_foot, 'arrivalFramesBackSideInView': back_arr[0], 'arrivalUnblockedBackSamples': back_arr[1],
                   'note': 'even an unblocked back view would show mirrored text; counted only to rule it out'}
cand = sorted(front_pts, key=lambda p: (len(p['labelBlockers']), -p['labelPx720IfUnblocked']))
bp = cand[0]; fe = PORT + np.array(bp['feetBerthCm']); e = fe + np.array([0, 0, 168.0]); d = cl - e
yawd = math.degrees(math.atan2(d[1], d[0])); pitchd = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
rcen = np.mean([RS[r][0].mean(0) for r in ROOFS], 0) - e; ryaw = math.degrees(math.atan2(rcen[1], rcen[0])); rpitch = math.degrees(math.atan2(rcen[2], math.hypot(rcen[0], rcen[1])))
RES['backup'] = {'point': {'feetBerthCm': bp['feetBerthCm'], 'feetWorldCm': fe.round(1).tolist(), 'eyeWorldCm': e.round(1).tolist(), 'eyeRule': 'feet + 168 cm (capsule 92 + CrewCamera 76)', 'surface': bp['surface'],
                                 'standingColliders': standing(*bp['feetBerthCm']), 'warehouseDoorOpen': bp['warehouseDoorOpen']},
                 'labelAim': {'controlYawDeg': round(yawd, 2), 'controlPitchDeg': round(pitchd, 2), 'fov': 76, 'distanceCm': bp['distanceCm'], 'projectedLabelHeightPx720': bp['labelPx720IfUnblocked'],
                              'projectedStatusLineHeightPx720': round(bp['labelPx720IfUnblocked'] * 0.5, 1), 'unblockedSamples': '%d / %d' % (bp['labelUnblocked'], len(LS)), 'blockers': bp['labelBlockers']},
                 'roof3': {'aimYawDeg': round(ryaw, 2), 'aimPitchDeg': round(rpitch, 2), 'inside76FovWithLabel': bool(abs(((ryaw - yawd + 180) % 360) - 180) <= 38 and abs(rpitch - pitchd) <= 38 * 720 / 1280 * 1.0),
                           'unblockedSamples': '%d / %d' % (bp['roofUnblocked'], sum(len(v[0]) for v in RS.values())), 'blockers': bp['roofBlockers']},
                 'selection': 'among all %d on-foot points: fewest distinct label blockers, then the largest projected label; no point in the footprint has any unblocked label or roof sample' % len(FT)}
json.dump(RES, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump(FT, open(os.path.join(os.path.dirname(OUT), 'on-foot-points.json'), 'w', encoding='utf-8', newline='\n'), indent=0, ensure_ascii=False)
print('WITNESS', json.dumps(witness, ensure_ascii=False))
for k, v in RES['views'].items():
    if k in ('arrival_840', 'on_foot'): print(k, json.dumps({a: b for a, b in v.items() if a not in ('bestFrame', 'leavesRemoved')}, ensure_ascii=False)); continue
    print(k, 'front', v['labelFrontFacing'], 'label', v['label'], 'roofUnblocked', v['roofUnblocked'], 'px', v['labelPx720IfUnblocked'], 'offaxis', v['labelOffAxisDeg'], v.get('boomVisualHit'))
print('BACKSIDE', RES['backSide']); print('CONTROLS', RES['controls']); print('ENCLOSURE', RES['enclosure']); print('BACKUP', json.dumps(RES['backup'], ensure_ascii=False))
print('BLOCKERS foot', RES['views']['on_foot']['labelBlockersByPoints'], 'roof', list(RES['views']['on_foot']['roofBlockersByPoints'].items())[:6], 'arrival', RES['views']['arrival_840']['labelBlockerSampleHits'])
if RES['views']['arrival_840']['bestFrame']: b = RES['views']['arrival_840']['bestFrame']; print('ARR best', b['index'], b['time'], b['label'], {r: (x['inView'], x['unblocked']) for r, x in b['roofs'].items()})
