# ART-K01-01 starboard hull prep (Claude, MAIN415): read-only geometry scan of Hull_Main (part_02484) for the starboard material continuation.
# Blender 5.2 background, CPU only, no render, nothing written outside <out>: BVH nearest / ray queries on the read-only source parts (UE cm frame,
# distances and hits only, so the mirrored frame does not matter).
#  - every source face of part_02484 (batch_013.fbx polygon order): centre, outward normal, slot, area;
#  - starboard rule = the frozen port rule mirrored (k2_params part_02484: y < -150, ny < -0.2, not mat_0241  ->  y > 150, ny > 0.2, not mat_0241);
#    the port rule re-applied to the source must reproduce candidate-port-section-p0 data/changed-faces.json exactly (rule check);
#  - for each starboard face: the mirrored port-region face with the same three corners (<= 0.05 cm), vertex distance to the mirrored port region,
#    every other part within 2 cm (contact) and 10 cm (near) of its corners, visibility from the two engineering MAIN415 capture views and the
#    sbOblique camera of the frozen CPU frames (4 samples, front-facing only, first hit part recorded) and its pixel position in a 1920x1080 frame;
#  - the faces between the two regions (deck crown / roof / module / bow / aft) counted by why they are not in either region.
# Usage: blender -b --factory-startup --python k5_scan.py -- <游戏 root> <dir with k1_fbx> <ART-K01-01 dir> <out json>
import bpy, sys, os, json, math, hashlib, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, ART, OUT = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); FL = np.array([1.0, -1.0, 1.0]); HID = 'part_02484'; GAP = 2.0; NEAR = 10.0; TOL = 0.05
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
LAB = os.path.join(G, 'Starship-Unreal-Lab'); SD = os.path.join(LAB, 'SourceData'); MANP = os.path.join(SD, 'import-manifest.json'); BATCH = os.path.join(SD, 'FBX', 'batch_013.fbx')
MANL = json.load(open(MANP, encoding='utf-8'))['parts']; MAN = {p['id']: p for p in MANL}
CMPP = os.path.join(LAB, 'Automation', 'Evidence', 'Exterior415', 'compare-prepared', 'e70dc447605a4d92bb4f5d349ccd8aa0fdb2129636d0ca74384dc1d2f9919da0', 'comparison.json')
VWP = os.path.join(ART, 'candidate-starboard-section-p0', 'source', 'k4_views.json'); CFP = os.path.join(ART, 'candidate-port-section-p0', 'data', 'changed-faces.json')
CMP = json.load(open(CMPP, encoding='utf-8')); VW = json.load(open(VWP, encoding='utf-8'))
VIEWS = {'engOblique': {'eye': CMP['views']['oblique']['eyeUeCm'], 'target': CMP['views']['oblique']['targetUeCm'], 'fovH': CMP['views']['oblique']['horizontalFov'],
                        'from': 'Exterior415 comparison.json views.oblique (pending native capture)'},
         'engRear': {'eye': CMP['views']['rear']['eyeUeCm'], 'target': CMP['views']['rear']['targetUeCm'], 'fovH': CMP['views']['rear']['horizontalFov'],
                     'from': 'Exterior415 comparison.json views.rear (pending native capture)'},
         'sbOblique': dict(VW['views']['sbOblique'], **{'from': 'candidate-starboard-section-p0 source/k4_views.json sbOblique = renders/1080/sb_oblique_*.png'})}
# ---------------------------------------------------------------- every part of the ship (UE cm), the hull source
byfbx = {}
for p in MANL:
    if p.get('fbx') and p.get('slots'): byfbx.setdefault(p['fbx'], []).append(p)
TR, OW, PID = [], [], []
H = None
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        W = mm['V'] * 100.0 * FL + np.asarray(p['origin'], float); T = W[mm['corners'][k1_fbx.triangles(mm)]]
        PID.append(p['id']); TR.append(T); OW.append(np.full(len(T), len(PID) - 1, np.int32))
        if p['id'] == HID: H = mm
TRI = np.concatenate(TR); OWN = np.concatenate(OW); hk = PID.index(HID)
def bvh(mask):
    T = TRI[mask]; idx = np.nonzero(mask)[0]; V = T.reshape(-1, 3)
    return BVHTree.FromPolygons([tuple(v) for v in V], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], all_triangles=True), idx
B_ALL, I_ALL = bvh(np.ones(len(TRI), bool)); B_OTH, I_OTH = bvh(OWN != hk)
print('K5_SCAN context parts', len(PID), 'triangles', len(TRI), round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- hull faces, both rules
oH = np.asarray(MAN[HID]['origin'], float); W = H['V'] * 100.0 * FL + oH; T = W[H['corners'][k1_fbx.triangles(H)]]
assert np.all(H['sizes'] == 3) and len(T) == len(H['starts'])
NN = -np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); AR = np.linalg.norm(NN, axis=1) / 2; N = NN / np.maximum(np.linalg.norm(NN, axis=1, keepdims=True), 1e-12); C = T.mean(1)
SLOT = [H['slots'][int(m)] for m in H['mat']]
star = [f for f in range(len(T)) if C[f, 1] > 150 and N[f, 1] > 0.2 and SLOT[f] != 'mat_0241']
port = [f for f in range(len(T)) if C[f, 1] < -150 and N[f, 1] < -0.2 and SLOT[f] != 'mat_0241']
CF = json.load(open(CFP, encoding='utf-8'))['parts'][HID]; p0set = set(CF['changeableSourceFaces'])
rulecheck = {'portRuleFaces': len(port), 'p0ChangeableSourceFaces': len(p0set), 'identical': set(port) == p0set}
print('K5_SCAN starboard rule faces', len(star), 'port rule', rulecheck, flush=True)
def why_not(f):
    if SLOT[f] == 'mat_0241': return 'module mat_0241'
    n = N[f]
    if n[2] > 0.85: return 'roof (top facing)'
    if n[2] < -0.85: return 'underside (bottom facing)'
    if abs(C[f, 1]) <= 150 and abs(n[1]) > 0.2: return 'deck-crown band |y| <= 150'
    if n[0] > 0.6: return 'bow (forward facing)'
    if n[0] < -0.6: return 'aft (rear facing)'
    if (C[f, 1] > 0) != (n[1] > 0): return 'facing the other side (inner face)'
    return 'other (|ny| <= 0.2)'
other = {}; starset = set(star)
for f in range(len(T)):
    if f in p0set or C[f, 1] <= 0 or f in starset: continue
    k = why_not(f); e = other.setdefault(k, {'faces': 0, 'areaCm2': 0.0}); e['faces'] += 1; e['areaCm2'] += float(AR[f])
# ---------------------------------------------------------------- mirror match against the port region (positions within TOL)
PM = {}
for g in sorted(p0set):
    Q = T[g] * FL; PM.setdefault(tuple(np.round(Q.mean(0), 0)), []).append((g, Q))
pm_tris = np.array([T[g] * FL for g in sorted(p0set)]); B_PM = BVHTree.FromPolygons([tuple(v) for v in pm_tris.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(pm_tris))], all_triangles=True)
def mirror_match(f):
    c = C[f]
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for g, Q in PM.get((round(c[0]) + dx, round(c[1]) + dy, round(c[2]) + dz), []):
                    if all(np.min(np.linalg.norm(Q - q, axis=1)) <= TOL for q in T[f]): return g
    return -1
# ---------------------------------------------------------------- per starboard face: symmetry, contacts, near parts, visibility, pixels
def basis(v):
    e = Vector((v['eye'][0], -v['eye'][1], v['eye'][2])); t = Vector((v['target'][0], -v['target'][1], v['target'][2])); f = (t - e).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); return e, f, r, u, (1920 / 2) / math.tan(math.radians(v['fovH']) / 2)
BAS = {k: basis(v) for k, v in VIEWS.items()}
def pixel(k, p):
    e, f, r, u, fp = BAS[k]; d = Vector((p[0], -p[1], p[2])) - e; z = d.dot(f)
    return [round(960 + fp * d.dot(r) / z, 1), round(540 - fp * d.dot(u) / z, 1)] if z > 1 else None
faces = []
for f in star:
    rec = {'face': f, 'slot': SLOT[f], 'areaCm2': round(float(AR[f]), 2), 'centreUeCm': [round(float(x), 1) for x in C[f]], 'normalUe': [round(float(x), 3) for x in N[f]]}
    g = mirror_match(f); rec['mirrorPortFace'] = g
    rec['symmetryMaxCm'] = round(max(B_PM.find_nearest(Vector(tuple(q)))[3] for q in T[f]), 3)
    cont, near = {}, {}
    for q in list(T[f]) + [C[f]]:
        for loc, nrm, i, dist in B_OTH.find_nearest_range(Vector(tuple(q)), NEAR):
            pid = PID[OWN[I_OTH[i]]]; near[pid] = min(near.get(pid, 1e9), dist)
            if dist <= GAP: cont[pid] = min(cont.get(pid, 1e9), dist)
    rec['contacts'] = {k: round(v, 3) for k, v in sorted(cont.items())}; rec['near'] = {k: round(v, 2) for k, v in sorted(near.items()) if k not in cont}
    vis, blk, px = {}, {}, {}
    for k, v in VIEWS.items():
        eye = np.asarray(v['eye'], float); px[k] = pixel(k, C[f])
        if N[f] @ (eye - C[f]) <= 0: vis[k] = 0.0; blk[k] = 'back-facing'; continue
        ok = 0; first = None
        for s in [C[f]] + [0.75 * T[f, j] + 0.25 * C[f] for j in range(3)]:
            p = s + 0.2 * N[f]; d = p - eye; L = float(np.linalg.norm(d))
            hit = B_ALL.ray_cast(Vector(tuple(eye)), Vector(tuple(d / L)), L - 0.5)
            if hit[0] is None: ok += 1
            elif first is None: first = PID[OWN[I_ALL[hit[2]]]]
        vis[k] = ok / 4.0; blk[k] = first
    rec['visible'] = vis; rec['firstOccluder'] = blk; rec['pixel1920'] = px
    faces.append(rec)
print('K5_SCAN faces scanned', len(faces), round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- precedent: what the accepted port region touched (the same 2 cm rule)
port_cont = {}
for g in sorted(p0set):
    seen = set()
    for q in T[g]:
        for loc, nrm, i, dist in B_OTH.find_nearest_range(Vector(tuple(q)), GAP): seen.add(PID[OWN[I_OTH[i]]])
    for pid in seen: port_cont[pid] = port_cont.get(pid, 0) + 1
# ---------------------------------------------------------------- designed twists in the starboard faces (source corner normal against its face)
SN = H['N'] * FL
for rec in faces:
    f = rec['face']; rec['twistCorners'] = int(sum(1 for k in range(3) if SN[3 * f + k] @ N[f] < 0))
# ---------------------------------------------------------------- glass: every part with a Glass shader and its distance to the starboard faces
MATS = {m['id']: m for m in json.load(open(MANP, encoding='utf-8'))['materials']}
SVall = np.concatenate([T[f] for f in star]); glass = {}
for k, q in enumerate(PID):
    if any('Glass' in MATS[s]['shader'] for s in MAN[q]['slots'] if s in MATS):
        Tg = TRI[OWN == k].reshape(-1, 3); d = min(float(np.min(np.linalg.norm(Tg - v, axis=1))) for v in SVall[::1])
        glass[q] = {'name': MAN[q]['name'], 'sourcePath': MAN[q].get('sourcePath'), 'minVertexDistanceCm': round(d, 1)}
# ---------------------------------------------------------------- boundary with the installed port region
SV = np.unique(np.round(np.concatenate([T[f] for f in star]), 3), axis=0); PV = np.unique(np.round(np.concatenate([T[g] for g in p0set]), 3), axis=0)
dmin = min(float(np.min(np.linalg.norm(PV - v, axis=1))) for v in SV)
shared = len({tuple(v) for v in SV} & {tuple(v) for v in PV})
refs = sorted({k for r in faces for k in list(r['contacts']) + list(r['near'])} | {b for r in faces for b in r['firstOccluder'].values() if b and b != 'back-facing'} | set(port_cont))
SLOTS = {m['id']: m for m in json.load(open(MANP, encoding='utf-8'))['materials']}
parts = {q: {'name': MAN[q]['name'], 'sourcePath': MAN[q].get('sourcePath'), 'slots': MAN[q]['slots'],
             'shaders': sorted({SLOTS[s]['shader'] for s in MAN[q]['slots'] if s in SLOTS}), 'materialNames': [SLOTS[s].get('name') for s in MAN[q]['slots'] if s in SLOTS],
             'boundsMinUeCm': [round(x, 1) for x in MAN[q]['boundsMin']], 'boundsMaxUeCm': [round(x, 1) for x in MAN[q]['boundsMax']]} for q in refs}
json.dump({'task': 'MAIN415 starboard hull prep, raw scan (read only)', 'sources': {'batch_013.fbx': sha(BATCH), 'import-manifest.json': sha(MANP), 'comparison.json': sha(CMPP),
           'k4_views.json (frozen starboard package)': sha(VWP), 'changed-faces.json (frozen port package)': sha(CFP)},
           'views': VIEWS, 'rules': {'starboard': 'centre y > 150 cm, outward normal y > 0.2, slot != mat_0241', 'port (k2_params)': 'centre y < -150 cm, normal y < -0.2, slot != mat_0241'},
           'portRuleCheck': rulecheck, 'hull': {'faces': len(T), 'slots': H['slots'], 'starboardRuleFaces': len(star), 'starboardRuleAreaCm2': round(float(AR[star].sum()), 1),
           'portRegionAreaCm2': round(float(AR[sorted(p0set)].sum()), 1), 'starboardHalfNotInRule': {k: {'faces': v['faces'], 'areaCm2': round(v['areaCm2'], 1)} for k, v in sorted(other.items())}},
           'portBoundary': {'sharedVertexPositions': shared, 'minVertexDistanceCm': round(dmin, 2)}, 'portRegionContacts': port_cont, 'glassParts': glass,
           'faces': faces, 'parts': parts, 'seconds': round(time.time() - T0, 1)},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('K5_SCAN_OK', OUT, round(time.time() - T0, 1), flush=True)
