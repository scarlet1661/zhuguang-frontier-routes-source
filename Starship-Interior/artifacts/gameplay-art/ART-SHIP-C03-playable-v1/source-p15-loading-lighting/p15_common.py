# ART-SHIP-C03 candidate-p15-loading-lighting (Claude, MAIN484): shared scene for the port loading work lights.
# Reads only frozen packages (raw FBX, UE cm = raw * (1, -1, 1)); nothing is written back. Methods copied from P11 / P12 / P14 (nothing imported from
# frozen packages). Moving parts are posed with the frozen matrices:
#   cargo doors / lift carriage / platform: staging-p0 mechanisms.json partTransforms (t0 / tMid / t1)
#   ramps: partTransforms[parent][key] @ candidate-p1-mechanisms m1.json liftRamps localToParent ('0.00' upright / '0.50' / '1.00' down)
#   supports: candidate-p2-lift-support lift-support.json shipSpace ('0.000' ... '1.000')
#   the three states = candidate-p1-mechanisms-r1 transfer-sequence.json steps 2 / 4 / 6 (carriage and platform keys exactly as listed there)
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
P = lambda *a: os.path.join(SHIP, *a)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
L0 = jl(P('staging-p0', 'data', 'layout.json'))
STATIC = {'SM_C03_Hull': (P('candidate-p7-exterior-material', 'fbx', 'SM_C03_Hull.fbx'), jl(P('candidate-p4-windshield', 'data', 'p4.json'))['hullPieces']),
          'SM_C03_Interior': (P('candidate-p5-window-liner', 'fbx', 'SM_C03_Interior.fbx'), jl(P('candidate-p5-window-liner', 'data', 'p5.json'))['interiorPieces']),
          'SM_C03_Deck': (P('staging-p0', 'fbx', 'SM_C03_Deck.fbx'), None), 'SM_C03_Cooling_A': (P('staging-p0', 'fbx', 'SM_C03_Cooling_A.fbx'), None),
          'SM_C03_Cooling_B': (P('staging-p0', 'fbx', 'SM_C03_Cooling_B.fbx'), None)}
DOORS = {'SM_C03_CargoDoor_Fore': ('cargo_door_fore', P('candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Fore.fbx')),
         'SM_C03_CargoDoor_Aft': ('cargo_door_aft', P('candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Aft.fbx'))}
LIFT = {'SM_C03_CargoLift_Carriage': P('candidate-p2-lift-support-r1', 'fbx', 'SM_C03_CargoLift_Carriage.fbx'), 'SM_C03_CargoLift_Platform': P('staging-p0', 'fbx', 'SM_C03_CargoLift_Platform.fbx'),
        'SM_C03_CargoLift_RampFore': P('candidate-p1-mechanisms', 'fbx', 'SM_C03_CargoLift_RampFore.fbx'), 'SM_C03_CargoLift_RampAft': P('candidate-p1-mechanisms', 'fbx', 'SM_C03_CargoLift_RampAft.fbx'),
        'SM_C03_CargoLift_RampGround': P('candidate-p1-mechanisms', 'fbx', 'SM_C03_CargoLift_RampGround.fbx')}
SUP = {n: P('candidate-p2-lift-support', 'fbx', n + '.fbx') for n in ['SM_C03_CargoLift_Support' + s for s in ('Arm1A', 'Arm1B', 'Arm2A', 'Arm2B', 'Mount', 'Rail', 'SliderBottom', 'SliderTop')]}
MECHP = P('staging-p0', 'data', 'mechanisms.json'); M1P = P('candidate-p1-mechanisms', 'data', 'm1.json'); LSP = P('candidate-p2-lift-support', 'data', 'lift-support.json'); SEQP = P('candidate-p1-mechanisms-r1', 'data', 'transfer-sequence.json')
MECH = {m['id']: m for m in jl(MECHP)['mechanisms']}; M1 = jl(M1P); RAMPS = {r['file']: r for r in M1['liftRamps']['ramps'].values()}; LS = jl(LSP)['parts']; SEQ = {s['step']: s for s in jl(SEQP)['poses']}
STEP = {'deck': '2', 'extended': '4', 'ground': '6'}
def state_keys(state, aft_door='t1', fore_door='t0'):
    s = SEQ[STEP[state]]; sup = {'deck': '0.000', 'extended': '0.500', 'ground': '1.000'}[state]
    k = lambda v: '%.2f' % v
    return {'carriage': s['carriageKey'], 'platform': s['platformKey'], 'ramp': {'SM_C03_CargoLift_RampFore': k(s['rampFore']), 'SM_C03_CargoLift_RampAft': k(s['rampAft']), 'SM_C03_CargoLift_RampGround': k(s['rampGround'])},
            'sup': sup, 'SM_C03_CargoDoor_Aft': aft_door, 'SM_C03_CargoDoor_Fore': fore_door, 'step': s['step'], 'name': s['name'], 'sequenceAftDoor': s['cargoDoorAft']}
def ue_matrix(name, ks):
    if name == 'SM_C03_CargoLift_Carriage': return np.array(MECH['cargo_lift']['partTransforms'][name][ks['carriage']], float)
    if name == 'SM_C03_CargoLift_Platform': return np.array(MECH['cargo_lift']['partTransforms'][name][ks['platform']], float)
    if name in RAMPS:
        par = RAMPS[name]['parent']; pk = ks['carriage'] if par.endswith('Carriage') else ks['platform']
        return np.array(MECH['cargo_lift']['partTransforms'][par][pk], float) @ np.array(RAMPS[name]['localToParent'][ks['ramp'][name]], float)
    if name in LS: return np.array(LS[name]['shipSpace'][ks['sup']], float)
    if name in DOORS: return np.array(MECH[DOORS[name][0]]['partTransforms'][name][ks[name]], float)
    raise KeyError(name)
def raw_tris(path):
    """triangles (UE cm, as drawn) of a raw FBX and the polygon index of each triangle"""
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; T, PF = [], []
    for f, (s, e) in enumerate(zip(starts, ends)):
        cs = cor[s:e + 1]
        for i in range(1, len(cs) - 1): T.append((V[cs[0]], V[cs[i]], V[cs[i + 1]])); PF.append(f)
    return np.array(T, float), np.array(PF), len(ends)
_CACHE = {}
def part(name, path, pieces=None):
    if name not in _CACHE:
        T, PF, nf = raw_tris(path)
        if pieces is None: pieces = [p for p in L0['pieces'] if p['file'] == name]
        pf = []
        for p in pieces: pf += [p['name']] * len(p['F'])
        own = [(name, pf[f] if len(pf) == nf else name) for f in PF]
        _CACHE[name] = (T, own, sha(path), len(pf) == nf)
    return _CACHE[name]
def scene(state=None, aft_door='t1', fore_door='t0', with_moving=True):
    """all triangles (n,3,3) + owners; moving parts posed for a state (None = static only)"""
    Ts, OWN, SRC = [], [], {}
    for n, (p, pcs) in STATIC.items():
        T, own, h, _ = part(n, p, pcs); Ts.append(T); OWN += own; SRC[rel(p)] = h
    if state and with_moving:
        ks = state_keys(state, aft_door, fore_door)
        for n, p in list(DOORS.items()) + list(LIFT.items()) + list(SUP.items()):
            pp = p[1] if n in DOORS else p; T, own, h, _ = part(n, pp, [] if n not in DOORS else None); M = ue_matrix(n, ks)
            Ts.append(T @ M[:3, :3].T + M[:3, 3]); OWN += [(n, o[1]) for o in own]; SRC[rel(pp)] = h
    return np.concatenate(Ts), OWN, SRC
class Rays:
    def __init__(self, T, OWN):
        self.T = T; self.OWN = OWN; self.E1 = T[:, 1] - T[:, 0]; self.E2 = T[:, 2] - T[:, 0]; n = np.cross(self.E1, self.E2); self.N = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    def first(self, o, d, skip=None):
        """first hit (t, owner, normal, index) along o + t d, d normalised; skip = boolean mask of triangles to ignore"""
        o = np.asarray(o, float); d = np.asarray(d, float); d = d / np.linalg.norm(d); E1, E2, T = self.E1, self.E2, self.T; p = np.cross(d, E2); det = (E1 * p).sum(1); ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, E1); v = (q @ d) * inv; t = (E2 * q).sum(1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
        if skip is not None: hit &= ~skip
        if not hit.any(): return None
        i = np.nonzero(hit)[0][np.argmin(t[hit])]; return float(t[i]), self.OWN[i], self.N[i], int(i)
    def blocked(self, a, b, end_tol=1.0, skip=None):
        """the first part hit between a and b (stopping end_tol short of b), or None when the segment is clear"""
        d = np.asarray(b, float) - np.asarray(a, float); L = np.linalg.norm(d); h = self.first(a, d, skip)
        return h[1] if h is not None and h[0] < L - end_tol else None
