# ART-WORLD-07 candidate-visible-sign-p0 (Claude, MAIN541): the contract gate. The MAIN538 rectangle on wpart_01855 is re-tested from the SAME three
# standing points (MAIN538 backup/greenhouse-sign-mount.json) with the docked C-03 now carrying its deployed mechanisms, taken from the current
# binding (Content/Vessels/C03/bindings.json): mechanisms[].partTransforms.t1 (airlock stair upper / lower, cargo lift carriage / platform, both cargo
# doors) and jointMechanisms keys t = 1 (the three lift ramps), composed through scene.parents (ramp fore / aft -> carriage, ramp ground -> platform).
# Landing gear stays at its FBX rest pose (pads on the hangar floor = docked). Same segment test as MAIN534 / MAIN538; no route scan.
# Also checks that no stand capsule (r 32, h 178) touches a deployed part and that the sign keeps clear of every mechanism.
# Usage: python g541_gate.py <scene.npz> <scene.json> <out json>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
NPZ, SJ, OUT = sys.argv[1:4]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-greenhouse-sign-main541.json'); CT = jl(CON)
for s in CT['sources']: assert sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256'], s['path']
MO = jl(os.path.join(GA, 'ART-FLIGHT-03-quantum-boundary-v1', 'candidate-soft-edge-p1', 'backup', 'greenhouse-sign-mount.json')); MT = CT['main']['mount']
BIND = jl(os.path.join(LAB, 'Content', 'Vessels', 'C03', 'bindings.json'))['scene']
Z = np.load(NPZ, allow_pickle=True); TR, OWN, PORT = Z['tris'].astype(float), Z['owner'], Z['port']; SC = jl(SJ); assert SC['maxBoundsErrCm'] == 0.0
MAN = jl(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json')); MP = {p['id']: p for p in MAN['parts']}
def tris(path):
    doc = K.read(path); out = []
    for g in [n for n in doc['top'] if n.name == 'Objects'][0].kids:
        if g.name != 'Geometry': continue
        V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s0 = np.r_[0, e[:-1] + 1]
        out.append(V[np.array([[cor[s], cor[s + k], cor[s + k + 1]] for s, en in zip(s0, e) for k in range(1, en - s)])])
    return np.concatenate(out)
C03 = os.path.join(GA, 'ART-SHIP-C03-playable-v1'); SRC = {os.path.basename(s['path']).replace('.fbx', ''): os.path.join(GAME, *s['path'].split('/')) for s in CT['sources'] if s['path'].endswith('.fbx')}
STATIC = {'SM_C03_Hull': os.path.join(C03, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx')} | {'SM_C03_Gear_%s_%s' % (g, p): os.path.join(C03, 'candidate-p9-gear-material', 'fbx', 'SM_C03_Gear_%s_%s.fbx' % (g, p)) for g in ('Nose', 'MainLeft', 'MainRight') for p in ('Inner', 'Outer', 'Pad')}
DEPLOY_SRC = {**SRC, 'SM_C03_CargoLift_Carriage': os.path.join(C03, 'candidate-p14-lift-material', 'fbx', 'SM_C03_CargoLift_Carriage.fbx'),
              'SM_C03_CargoDoor_Aft': os.path.join(C03, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Aft.fbx'), 'SM_C03_CargoDoor_Fore': os.path.join(C03, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Fore.fbx')}
T1 = {}
for m in BIND['mechanisms']:
    for p, tt in (m.get('partTransforms') or {}).items(): T1[p] = np.array(tt['t1'], float)
for j in BIND['jointMechanisms']:
    for p in j['parts']:
        if p['id'] in DEPLOY_SRC: T1[p['id']] = np.array(p['keys'][-1]['matrix'], float); assert p['keys'][-1]['t'] == 1.0
PAR = BIND['parents']
def world_matrix(pid):
    M = T1.get(pid, np.eye(4)); par = PAR.get(pid)
    return world_matrix(par) @ M if par and par != 'ship' and par in T1 else M
NAT = jl(os.path.join(LAB, 'Automation', 'Evidence', 'World262-20261031', 'runtime-20261031-140854-716984e2', 'world262-native.json'))
DOCK = np.array([s for s in NAT['stations'] if s['id'] == 'meadow'][0]['arrivalFrames'][-1]['positionUEcm']); ROOT = PORT + DOCK + np.array([0, 0, 98.5])
parts, rep = {}, {}
for pid, path in STATIC.items(): parts[pid] = tris(path) + ROOT
for pid, path in DEPLOY_SRC.items():
    M = world_matrix(pid); T = tris(path); W = T @ M[:3, :3].T + M[:3, 3] + ROOT; parts[pid] = W
    rep[pid] = {'fbx': os.path.relpath(path, GAME).replace(os.sep, '/'), 'sha256': sha(path), 'deployedMatrix': M.round(6).tolist(), 'parent': PAR.get(pid, 'hull'), 'boundsBerthCm': [(W.reshape(-1, 3).min(0) - PORT).round(1).tolist(), (W.reshape(-1, 3).max(0) - PORT).round(1).tolist()]}
# sanity: the deployed stair foot must reach the binding's own marker 'airlock_outside' (on the ground at the foot of the deployed stair)
mk = np.array(BIND['markers']['airlock_outside']['position']) + ROOT; lowf = parts['SM_C03_AirlockStair_Lower'].reshape(-1, 3)
foot = {'markerBerthCm': (mk - PORT).round(1).tolist(), 'stairLowestZBerth': round(float(lowf[:, 2].min() - PORT[2]), 1), 'stairMaxYBerth': round(float(lowf[:, 1].max() - PORT[1]), 1),
        'floorTopBerth': round(MP['wpart_01878']['boundsMax'][2] - PORT[2], 1)}
SHIP = np.concatenate(list(parts.values())); SOWN = np.concatenate([[k] * len(v) for k, v in parts.items()])
OCC = np.concatenate([TR, SHIP]); OWNO = np.r_[OWN, SOWN]
C = np.array(MT['centreWorldCm'], float); n = np.array(MT['frontWorld'], float); right = np.array(MT['textRightWorld'], float); up = np.array([0, 0, 1.0]); Wd, Hd = MT['widthCm'], MT['heightCm']
assert np.allclose(np.array(MO['rectangle']['centreWorldCm']), C, atol=.01)
S = np.array([C + (u - .5) * Wd * .9 * right + (v - .5) * Hd * .8 * up for v in np.linspace(0, 1, 3) for u in np.linspace(0, 1, 9)])
def blocked(eye, pts):
    v0, e1, e2 = OCC[:, 0], OCC[:, 1] - OCC[:, 0], OCC[:, 2] - OCC[:, 0]; out = []
    for p in pts:
        d = p - eye; h = np.cross(d, e2); a = np.einsum('ij,ij->i', e1, h); ok = np.abs(a) > 1e-12; f = np.zeros_like(a); f[ok] = 1 / a[ok]; s = eye - v0
        u = f * np.einsum('ij,ij->i', s, h); q = np.cross(s, e1); v = f * (q @ d); t = f * np.einsum('ij,ij->i', e2, q)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < 1 - 1e-4); out.append(str(OWNO[np.argmin(np.where(hit, t, 9))]) if hit.any() else None)
    return out
def seg_box_dist(P, lo, hi):                                                                         # distance from the capsule axis segment to an AABB, sampled
    zs = np.linspace(P[2] + 32, P[2] + 178 - 32, 12); best = 1e9
    for z in zs: q = np.array([P[0], P[1], z]); d = np.maximum(np.maximum(lo - q, 0), q - hi); best = min(best, float(np.linalg.norm(d)))
    return best
views = []
for v in MO['views']:
    feet = np.array(v['feetWorldCm'], float); eye = feet + np.array([0, 0, 168.0]); b = blocked(eye, S); blk = {}
    for o in b:
        if o is not None: blk[o] = blk.get(o, 0) + 1
    clear = {pid: round(seg_box_dist(feet, W.reshape(-1, 3).min(0), W.reshape(-1, 3).max(0)) - 32, 1) for pid, W in parts.items() if pid in rep}
    views.append({'stand': v['stand'], 'feetBerthCm': v['feetBerthCm'], 'eyeWorldCm': eye.round(1).tolist(), 'unblocked': '%d / %d' % (sum(o is None for o in b), len(S)), 'blockers': blk,
                  'capsuleClearanceToDeployedPartsCm': dict(sorted(clear.items(), key=lambda kv: kv[1])[:3])})
signClear = {pid: round(float(np.min(np.abs(W.reshape(-1, 3)[:, 1] - C[1]))), 1) for pid, W in parts.items()}
res = {'schema': 'g541-gate/1', 'contract': sha(CON), 'rectangle': {'centreWorldCm': C.tolist(), 'front': n.tolist(), 'textRight': right.tolist(), 'sizeCm': [Wd, Hd]}, 'deployed': rep, 'stairFootCheck': foot,
       'landingGear': 'FBX rest pose (pads on the floor) = docked', 'notModelled': 'cargo-lift support arms / sliders (inside the lift envelope on the -Y side of the hull)',
       'views': views, 'nearestShipPartYGapToSignPlaneCm': min(signClear.values()), 'passed': all(v['unblocked'].startswith('27 /') for v in views) and all(min(v['capsuleClearanceToDeployedPartsCm'].values()) > 0 for v in views)}
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('FOOT', foot); [print(k, v['boundsBerthCm']) for k, v in rep.items()]
for v in views: print(v['stand'], v['unblocked'], v['blockers'], v['capsuleClearanceToDeployedPartsCm'])
print('SIGN gap', res['nearestShipPartYGapToSignPlaneCm'], 'PASSED', res['passed'])
