# ART-FLIGHT-03 candidate-soft-edge-p1, backup (Claude, MAIN538): one proposed two-line third-greenhouse sign rectangle on the berth-facing side of
# the existing meadow hangar wall panel wpart_01855. No sign geometry is made; this only fixes a rectangle and tests it from three existing walkable
# standing points with the same deterministic segment test as MAIN534 (g534_gate.py), against the CURRENT meadow scene (w07c_scene.py, every
# world/meadow visual part incl. the shared FreightHangar, conversion proven 0.0 cm) plus the docked C-03 hull and landing gear.
# Usage: python g538_mount.py <scene.npz> <scene.json> <out json>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
NPZ, SJ, OUT = sys.argv[1:4]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FLIGHT-03-soft-edge-main538.json')); BK = CT['backup']; SP = BK['sourcePanel']
MAN = jl(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json')); MP = {p['id']: p for p in MAN['parts']}
Z = np.load(NPZ, allow_pickle=True); TR, OWN, PORT = Z['tris'].astype(float), Z['owner'], Z['port']; SC = jl(SJ); assert SC['maxBoundsErrCm'] == 0.0
assert MP[SP['id']]['boundsMin'] == SP['boundsMin'] and MP[SP['id']]['boundsMax'] == SP['boundsMax'], 'panel bounds changed'
# ---- docked C-03 occluders: hull + landing gear at the berth (MAIN262 final docked position, vessel root + 98.5) ----
def tris(path):
    doc = K.read(path); out = []
    for g in [n for n in doc['top'] if n.name == 'Objects'][0].kids:
        if g.name != 'Geometry': continue
        V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s0 = np.r_[0, e[:-1] + 1]
        out.append(V[np.array([[cor[s], cor[s + k], cor[s + k + 1]] for s, en in zip(s0, e) for k in range(1, en - s)])])
    return np.concatenate(out)
C03 = os.path.join(GA, 'ART-SHIP-C03-playable-v1'); SHIPF = ['candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx'] + ['candidate-p9-gear-material/fbx/SM_C03_Gear_%s_%s.fbx' % (g, p) for g in ('Nose', 'MainLeft', 'MainRight') for p in ('Inner', 'Outer', 'Pad')]
NAT = jl(os.path.join(LAB, 'Automation', 'Evidence', 'World262-20261031', 'runtime-20261031-140854-716984e2', 'world262-native.json')); DOCK = [s for s in NAT['stations'] if s['id'] == 'meadow'][0]['arrivalFrames'][-1]
dock = np.array(DOCK['positionUEcm']); SHIP = np.concatenate([tris(os.path.join(C03, *f.split('/'))) for f in SHIPF]) + PORT + dock + np.array([0, 0, 98.5])
OCC = np.concatenate([TR, SHIP]); OWNO = np.r_[OWN, ['C03 hull / gear'] * len(SHIP)]
# ---- the proposed rectangle (contract start point; width / height at the contract maximum) ----
n = np.array(BK['worldFrontNormal'], float); assert BK['minStandOffCm'] <= 0.5
panelFrontY = SP['boundsMin'][1]; plane_y = panelFrontY - 0.5                                                   # 0.5 cm proud of the panel face, on its -Y side
Wd, Hd = float(BK['maxWidthCm']), float(BK['maxHeightCm']); CZ = float(BK['candidateCenterStartingPointOnly'][2])
right = np.cross([0, 0, 1.0], -n); right /= np.linalg.norm(right); up = np.array([0, 0, 1.0])                  # screen-right of a viewer facing the sign (UE left-handed)
pb = np.array([SP['boundsMin'], SP['boundsMax']])
LAYOUT = {'titleCapCm': 36.0, 'statusCapCm': 36.0, 'linePitchCm': 46.0, 'longestLineChars': max(len(BK['copy'][k]) for k in ('title', 'shortage', 'restoring', 'recovered'))}
LAYOUT['blockHeightCm'] = LAYOUT['linePitchCm'] + LAYOUT['statusCapCm']; LAYOUT['longestLineWidthCm'] = LAYOUT['longestLineChars'] * LAYOUT['statusCapCm']
assert LAYOUT['blockHeightCm'] <= Hd and LAYOUT['longestLineWidthCm'] <= Wd
def blocked(eye, pts):
    v0, e1, e2 = OCC[:, 0], OCC[:, 1] - OCC[:, 0], OCC[:, 2] - OCC[:, 0]; out = []
    for p in pts:
        d = p - eye; h = np.cross(d, e2); a = np.einsum('ij,ij->i', e1, h); ok = np.abs(a) > 1e-12; f = np.zeros_like(a); f[ok] = 1 / a[ok]; s = eye - v0
        u = f * np.einsum('ij,ij->i', s, h); q = np.cross(s, e1); v = f * (q @ d); t = f * np.einsum('ij,ij->i', e2, q)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < 1 - 1e-4); out.append(OWNO[np.argmin(np.where(hit, t, 9))] if hit.any() else None)
    return out
name = lambda o: MP[o]['sourcePath'].replace('OrbitalWorld/meadow/', '') + ' (%s)' % o if o in MP else str(o)
FLOOR = MP['wpart_01878']['boundsMax'][2] - PORT[2]; FOC = 640 / math.tan(math.radians(76 / 2))
STANDS = [('airlock exit (C-03 boarding side, +Y)', [22 + 160, 800]), ('airlock to warehouse door, midway', [80, 1500]), ('in front of the warehouse door (door still closed)', [0, 2050])]
def standing(x, y):
    return [c['id'] for c in MAN['colliders'] if c['sourcePath'].startswith('OrbitalWorld/meadow/') and c['boundsMin'][0] - PORT[0] <= x <= c['boundsMax'][0] - PORT[0] and c['boundsMin'][1] - PORT[1] <= y <= c['boundsMax'][1] - PORT[1] and abs(c['boundsMax'][2] - PORT[2] - FLOOR) < 5]
col = MP['wpart_01828']
def evaluate(cx):
    C = np.array([cx, plane_y, CZ]); corners = [C + sx * Wd / 2 * right + sy * Hd / 2 * up for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; lo, hi = np.min(corners, 0), np.max(corners, 0)
    inside = bool(lo[0] >= pb[0, 0] and hi[0] <= pb[1, 0] and lo[2] >= pb[0, 2] and hi[2] <= pb[1, 2]); clear = bool(hi[0] < col['boundsMin'][0] or lo[0] > col['boundsMax'][0])
    S = np.array([C + (u - .5) * Wd * .9 * right + (v - .5) * Hd * .8 * up for v in np.linspace(0, 1, 3) for u in np.linspace(0, 1, 9)]); views = []
    for label, (x, y) in STANDS:
        feet = PORT + np.array([x, y, FLOOR]); eye = feet + np.array([0, 0, 168.0]); b = blocked(eye, S); d = C - eye; dist = float(np.linalg.norm(d))
        off = math.degrees(math.acos(max(-1, min(1, float((-d / dist) @ n))))); blk = {}
        for o in b:
            if o is not None: blk[name(o)] = blk.get(name(o), 0) + 1
        cap = LAYOUT['statusCapCm'] / dist * FOC
        views.append({'stand': label, 'feetBerthCm': [x, y, round(FLOOR, 1)], 'feetWorldCm': feet.round(1).tolist(), 'standingColliders': standing(x, y), 'eyeWorldCm': eye.round(1).tolist(), 'distanceCm': round(dist, 1),
                      'offNormalDeg': round(off, 1), 'aimYawDeg': round(math.degrees(math.atan2(d[1], d[0])), 1), 'aimPitchDeg': round(math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), 1),
                      'unblocked': '%d / %d' % (sum(o is None for o in b), len(S)), 'blockers': blk,
                      'px720': {'signHeight': round(Hd / dist * FOC, 1), 'titleCap': round(LAYOUT['titleCapCm'] / dist * FOC, 1), 'statusCap': round(cap, 1), 'glyphWidthFactor': round(math.cos(math.radians(off)), 3),
                                'statusGlyphWidthPx': round(cap * math.cos(math.radians(off)), 1)}})
    score = min(v['px720']['statusGlyphWidthPx'] for v in views) if inside and clear and all(int(v['unblocked'].split(' / ')[0]) == len(S) for v in views) else -1
    return C, corners, lo, hi, inside, clear, S, views, score
ALT = {}
for cx in (PORT[0] + 700, PORT[0] + 1000, PORT[0] + 1400):
    r = evaluate(cx); ALT['%.0f' % (cx - PORT[0])] = {'score(min status glyph width px)': round(r[8], 1), 'views': [(v['stand'], v['unblocked'], v['offNormalDeg'], v['px720']['statusCap'], v['px720']['statusGlyphWidthPx']) for v in r[7]]}
best = max(ALT, key=lambda k_: ALT[k_]['score(min status glyph width px)']); C, corners, lo, hi, inside, clear, S, views, score = evaluate(PORT[0] + float(best))
res = {'schema': 'g538-mount/1', 'panel': {'id': SP['id'], 'sourcePath': SP['sourcePath'], 'boundsWorldCm': SP['boundsMin'] and [SP['boundsMin'], SP['boundsMax']], 'boundsBerthCm': (pb - PORT).round(2).tolist(), 'frontFaceWorldY': panelFrontY, 'slots': SP['slots'], 'fbx': SP['fbx']},
       'rectangle': {'centreWorldCm': C.round(2).tolist(), 'centreBerthCm': (C - PORT).round(2).tolist(), 'widthCm': Wd, 'heightCm': Hd, 'standOffCm': round(panelFrontY - plane_y, 2), 'frontNormalWorld': n.tolist(),
                     'basisWorld': {'textRight': right.round(6).tolist(), 'textUp': up.tolist(), 'front': n.tolist()}, 'cornersWorldCm': [c.round(2).tolist() for c in corners], 'cornersBerthCm': [(c - PORT).round(2).tolist() for c in corners],
                     'boundsWorldCm': [lo.round(2).tolist(), hi.round(2).tolist()], 'insidePanelFace': inside, 'clearOfColumnWpart01828': clear, 'chosenFrom': ALT, 'chosenCentreBerthX': float(best),
                     'frame': 'berth = world - meadow port origin %s (manifest world cm used once)' % PORT.round(1).tolist()},
       'layout': LAYOUT | {'copy': BK['copy'], 'font': {'path': 'Starship-Unreal-Lab/SourceData/RuntimeWorld/NotoSansSC.ttf', 'sha256': sha(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'NotoSansSC.ttf'))},
                           'material': {'reuse': '/Game/Wayfarer/Runtime/World/Materials/MI_label_wpart_02322 (same colour as the old label)', 'sha256': sha(os.path.join(LAB, 'Content', 'Wayfarer', 'Runtime', 'World', 'Materials', 'MI_label_wpart_02322.uasset'))}},
       'views': views, 'occluders': {'sceneParts': SC['parts'], 'sceneTriangles': int(len(TR)), 'ship': SHIPF, 'shipTriangles': int(len(SHIP)), 'shipPose': 'MAIN262 final docked position %s + root (0, 0, 98.5); boarding stair / ramps not modelled' % dock.tolist()},
       'eyeRule': 'feet + 168 cm (WayfarerCharacter: capsule 92 + CrewCamera 76), FOV 76 (focal %.1f px at 1280)' % FOC, 'assets': 0, 'renders': 0}
res['verdict'] = 'pass' if all(int(v['unblocked'].split(' / ')[0]) == len(S) for v in views) and inside else 'partial' if any(int(v['unblocked'].split(' / ')[0]) == len(S) for v in views) else 'stop'
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('ALT', json.dumps(ALT, ensure_ascii=False)); print('RECT', res['rectangle']['centreBerthCm'], res['rectangle']['boundsWorldCm'], 'inside', inside, clear, 'standoff', res['rectangle']['standOffCm'], 'right', right)
for v in views: print(v['stand'], v['feetBerthCm'], v['standingColliders'], 'dist', v['distanceCm'], 'off', v['offNormalDeg'], 'aim', v['aimYawDeg'], v['aimPitchDeg'], v['unblocked'], v['blockers'], v['px720'])
print('VERDICT', res['verdict'])
