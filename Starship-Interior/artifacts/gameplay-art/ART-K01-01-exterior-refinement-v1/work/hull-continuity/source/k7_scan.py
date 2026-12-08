# ART-K01-01 hull continuity prep (Claude, MAIN417 / MAIN418): read-only scan of Hull_Main (part_02484) for the top / tail material continuity.
# Blender 5.2 background, CPU only, NO render, nothing written outside <out dir>: BVH nearest / ray queries only (UE cm frame).
# Geometry = the installed state: part_02484 is the installed port-sample FBX (the contract base), the four other replaced parts are their installed
# candidate FBX, every other part is its source batch. Triangle ids below are polygon indices of the BASE FBX; the source face of each base
# triangle (polygon index of batch_013.fbx) is found by its three positions (float32 tolerance) and written beside it.
# Per base triangle: centre, outward normal, area, slot, source face, sky exposure (share of 32 hemisphere rays that leave the ship), every other
# part within 2 cm (contact) / 10 cm (near), twist corners (source corner normal against its face), and the number of pixels it owns in the two
# engineering capture views (per-pixel first hit at 1920x1080, the cameras of the MAIN416 originals). The two id buffers are saved for the range
# mark on the original capture.
# Usage: blender -b --factory-startup --python k7_scan.py -- <游戏 root> <dir with k1_fbx> <ART-K01-01 dir> <out dir>
import bpy, sys, os, json, math, hashlib, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, ART, OUT = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); FL = np.array([1.0, -1.0, 1.0]); HID = 'part_02484'; GAP = 2.0; NEAR = 10.0; F32 = 2e-6; RW, RH = 1920, 1080; NRAY = 32
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
PR = json.load(open(os.path.join(SRC, 'k7_params.json'), encoding='utf-8'))
LAB = os.path.join(G, 'Starship-Unreal-Lab'); SD = os.path.join(LAB, 'SourceData'); MANP = os.path.join(SD, 'import-manifest.json'); BATCH = gp(PR['source']['fbx'])
MANJ = json.load(open(MANP, encoding='utf-8')); MANL = MANJ['parts']; MAN = {p['id']: p for p in MANL}
for k, e in PR['installedFbx'].items(): assert sha(gp(e['path'])) == e['sha256'], ('installed FBX changed', k)
assert sha(BATCH) == PR['source']['sha256'], 'source batch changed'
VIEWS = PR['views']
# ---------------------------------------------------------------- every part of the ship in the installed state (UE cm)
byfbx = {}
for p in MANL:
    if p.get('fbx') and p.get('slots') and p['id'] not in PR['installedFbx']: byfbx.setdefault(p['fbx'], []).append(p)
TR, OW, PID = [], [], []
def add(pid, mm):
    W = mm['V'] * 100.0 * FL + np.asarray(MAN[pid]['origin'], float); T = W[mm['corners'][k1_fbx.triangles(mm)]]
    PID.append(pid); TR.append(T); OW.append(np.full(len(T), len(PID) - 1, np.int32)); return T
INST = {}
for pid, e in sorted(PR['installedFbx'].items()):
    INST[pid] = k1_fbx.batch_models(gp(e['path']), wanted={pid})[pid]; add(pid, INST[pid])
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        if p['id'] in models: add(p['id'], models[p['id']])
TRI = np.concatenate(TR); OWN = np.concatenate(OW); hk = PID.index(HID); H0 = int(np.nonzero(OWN == hk)[0][0])
def bvh(mask):
    T = TRI[mask]; idx = np.nonzero(mask)[0]; V = T.reshape(-1, 3)
    return BVHTree.FromPolygons([tuple(v) for v in V], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], all_triangles=True), idx
B_ALL, I_ALL = bvh(np.ones(len(TRI), bool)); B_OTH, I_OTH = bvh(OWN != hk)
print('K7_SCAN context parts', len(PID), 'triangles', len(TRI), round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- hull: base triangles and their source faces
B = INST[HID]; S = k1_fbx.batch_models(BATCH, wanted={HID})[HID]
assert (B['sizes'] == 3).all() and (S['sizes'] == 3).all()
def tri_pos(mm): return mm['V'][mm['corners'][mm['starts'][:, None] + np.arange(3)[None, :]]]
def keys(T): return [tuple(sorted(tuple(np.round(v / 1e-5).astype(np.int64)) for v in t)) for t in T]
KB = {}
for i, k in enumerate(keys(tri_pos(B))): KB.setdefault(k, []).append(i)
SF = np.full(len(B['starts']), -1, np.int64); DEV = {'position': 0.0, 'normal': 0.0, 'uv0': 0.0, 'uv1': 0.0}; unmatched = []
for sf, k in enumerate(keys(tri_pos(S))):
    c = KB.get(k, [])
    if len(c) != 1: unmatched.append(sf); continue
    bf = c[0]; cs = S['starts'][sf] + np.arange(3); cb = B['starts'][bf] + np.arange(3)
    d = {'position': np.abs(S['V'][S['corners'][cs]] - B['V'][B['corners'][cb]]).max(), 'normal': np.abs(S['N'][cs] - B['N'][cb]).max(),
         'uv0': np.abs(S['UV']['UVMap'][cs] - B['UV']['UVMap'][cb]).max(), 'uv1': np.abs(S['UV']['SourceProjection'][cs] - B['UV']['SourceProjection'][cb]).max()}
    if max(d.values()) >= F32 or S['slots'][S['mat'][sf]] != B['slots'][B['mat'][bf]]: unmatched.append(sf); continue
    assert SF[bf] < 0; SF[bf] = sf
    for q in d: DEV[q] = max(DEV[q], float(d[q]))
CF = json.load(open(gp(PR['portFaces']['path']), encoding='utf-8'))['parts'][HID]; p0set = set(CF['changeableSourceFaces'])
mapcheck = {'sourceFaces': int(len(S['starts'])), 'baseTriangles': int(len(B['starts'])), 'mappedOneToOne': int((SF >= 0).sum()), 'unmatchedSourceFaces': len(unmatched),
            'unmatchedEqualsPortRegion': set(unmatched) == p0set, 'baseTrianglesWithoutSource': int((SF < 0).sum()),
            'baseTrianglesWithoutSourceAllOnPortSlot': bool((B['mat'][SF < 0] == B['slots'].index('mat_k01port')).all()),
            'portSlotTriangles': int((B['mat'] == B['slots'].index('mat_k01port')).sum()),
            'maxDeviationFromSource': {q: float('%.3g' % v) for q, v in DEV.items()}, 'tolerance': F32}
print('K7_SCAN map', mapcheck, flush=True)
assert mapcheck['unmatchedEqualsPortRegion'] and mapcheck['baseTrianglesWithoutSourceAllOnPortSlot']
T = TRI[OWN == hk]; nH = len(T); assert nH == len(B['starts'])
NN = -np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); AR = np.linalg.norm(NN, axis=1) / 2; N = NN / np.maximum(np.linalg.norm(NN, axis=1, keepdims=True), 1e-12); C = T.mean(1)
SLOT = [B['slots'][int(m)] for m in B['mat']]; CN = B['N'] * FL
# ---------------------------------------------------------------- sky exposure: fixed hemisphere set around the outward normal
def hemi(n):
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0]); t = np.cross(n, a); t /= np.linalg.norm(t); b = np.cross(n, t); out = []
    for i in range(NRAY):
        z = math.sqrt((i + 0.5) / NRAY); r = math.sqrt(1 - z * z); ph = i * 2.399963229728653                         # cosine-weighted golden-angle set
        out.append(r * math.cos(ph) * t + r * math.sin(ph) * b + z * n)
    return out
EXPO = np.zeros(nH)
for f in range(nH):
    if AR[f] < 1e-6: continue
    p = Vector(tuple(C[f] + 0.5 * N[f])); EXPO[f] = sum(1 for d in hemi(N[f]) if B_ALL.ray_cast(p, Vector(tuple(d)), 1e6)[0] is None) / NRAY
print('K7_SCAN exposure done', round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- contacts / near parts
faces = []
for f in range(nH):
    cont, near = {}, {}
    for q in list(T[f]) + [C[f]]:
        for loc, nrm, i, dist in B_OTH.find_nearest_range(Vector(tuple(q)), NEAR):
            pid = PID[OWN[I_OTH[i]]]; near[pid] = min(near.get(pid, 1e9), dist)
            if dist <= GAP: cont[pid] = min(cont.get(pid, 1e9), dist)
    cb = B['starts'][f] + np.arange(3)
    faces.append({'triangle': f, 'sourceFace': int(SF[f]), 'slot': SLOT[f], 'areaCm2': round(float(AR[f]), 3), 'centreUeCm': [round(float(x), 2) for x in C[f]],
                  'normalUe': [round(float(x), 4) for x in N[f]], 'exposure': round(float(EXPO[f]), 3), 'twistCorners': int(sum(1 for k in range(3) if CN[cb[k]] @ N[f] < 0)),
                  'contacts': {k: round(v, 3) for k, v in sorted(cont.items())}, 'near': {k: round(v, 2) for k, v in sorted(near.items()) if k not in cont}})
print('K7_SCAN contacts done', round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- id buffers: first hit per pixel, the engineering capture cameras
def basis(v):
    e = Vector((v['eye'][0], -v['eye'][1], v['eye'][2])); t = Vector((v['target'][0], -v['target'][1], v['target'][2])); f = (t - e).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); return e, f, r, u, (RW / 2) / math.tan(math.radians(v['fovH']) / 2)
IDB = {}; VST = {}
for k, v in VIEWS.items():
    e, f, r, u, fp = basis(v); eye = Vector(tuple(v['eye'])); buf = np.full((RH, RW), -1, np.int32); t1 = time.time()
    fb, rb, ub = np.array(f), np.array(r), np.array(u); xs = (np.arange(RW) + 0.5) - RW / 2; cast = B_ALL.ray_cast
    for y in range(RH):
        Dr = (fb * fp + ub * (RH / 2 - (y + 0.5)))[None, :] + xs[:, None] * rb[None, :]
        Dr /= np.linalg.norm(Dr, axis=1, keepdims=True); Dr[:, 1] *= -1.0; rowbuf = buf[y]                           # Blender frame -> UE frame
        for x, d in enumerate(Dr.tolist()):
            hit = cast(eye, Vector(d))
            if hit[0] is not None: rowbuf[x] = I_ALL[hit[2]]
    IDB[k] = buf; own = np.where(buf >= 0, OWN[np.maximum(buf, 0)], -1)
    cnt = np.bincount((buf[own == hk] - H0).ravel(), minlength=nH)
    # unoccluded projected pixel area of every front-facing hull triangle (analytic)
    ev = np.asarray(v['eye'], float); D = (T - ev) * FL; z = D @ fb; X = RW / 2 + fp * (D @ rb) / np.maximum(z, 1e-6); Y = RH / 2 - fp * (D @ ub) / np.maximum(z, 1e-6)
    pa = np.abs((X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])) / 2
    front = np.einsum('ij,ij->i', N, ev - C) > 0; inside = (z > 1).all(1)
    for i, rec in enumerate(faces):
        rec.setdefault('pixels', {})[k] = int(cnt[i]); rec.setdefault('projectedPx', {})[k] = round(float(pa[i]), 2) if front[i] and inside[i] else 0.0
        rec.setdefault('pixelCentre', {})[k] = [round(float(X[i].mean()), 1), round(float(Y[i].mean()), 1)] if inside[i] else None
    parts_px = np.bincount(own[own >= 0].ravel(), minlength=len(PID))
    VST[k] = {'shipPixels': int((buf >= 0).sum()), 'hullPixels': int((own == hk).sum()), 'seconds': round(time.time() - t1, 1),
              'pixelsByPart': {PID[i]: int(n) for i, n in sorted(enumerate(parts_px), key=lambda kv: -kv[1])[:24] if n > 0}}
    print('K7_SCAN view', k, VST[k]['shipPixels'], VST[k]['hullPixels'], VST[k]['seconds'], flush=True)
os.makedirs(OUT, exist_ok=True)
np.savez_compressed(os.path.join(OUT, 'idbuf.npz'), own=OWN, hull_part=np.int32(hk), hull_first=np.int32(H0), **{'id_' + k: b for k, b in IDB.items()})
refs = sorted({k for r in faces for k in list(r['contacts']) + list(r['near'])} | {q for s in VST.values() for q in s['pixelsByPart']})
SLOTS = {m['id']: m for m in MANJ['materials']}
parts = {q: {'name': MAN[q]['name'], 'sourcePath': MAN[q].get('sourcePath'), 'slots': MAN[q]['slots'], 'shaders': sorted({SLOTS[s]['shader'] for s in MAN[q]['slots'] if s in SLOTS}),
             'boundsMinUeCm': [round(x, 1) for x in MAN[q]['boundsMin']], 'boundsMaxUeCm': [round(x, 1) for x in MAN[q]['boundsMax']]} for q in refs}
json.dump({'task': 'MAIN417 / MAIN418 hull continuity prep, raw scan (read only)', 'frame': 'UE cm (x forward, y starboard, z up)', 'resolution': [RW, RH],
           'sources': {'batch_013.fbx': sha(BATCH), 'import-manifest.json': sha(MANP), 'installedFbx': {k: e['sha256'] for k, e in PR['installedFbx'].items()}, 'portFaces': sha(gp(PR['portFaces']['path']))},
           'views': VIEWS, 'mapCheck': mapcheck, 'hull': {'origin': MAN[HID]['origin'], 'slots': B['slots'], 'triangles': nH}, 'viewStats': VST, 'partOrder': PID,
           'faces': faces, 'parts': parts, 'seconds': round(time.time() - T0, 1)}, open(os.path.join(OUT, 'scan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('K7_SCAN_OK', round(time.time() - T0, 1), flush=True)
