# ART-GP-010-P0 (Claude): interface data of the turret greybox from the design, the build and the motion study - assembly.json, joints.json,
# markers.json, collision-proposal.json - plus mesh checks (closed / manifold shells, outward normals, UE degenerate-drop rule, coplanar
# overlaps > 1 mm^2) and the raw FBX reading (UnitScaleFactor, axes, Lcl transform, vertices = design in float32, materials).
# All data in UE axes (cm, +X forward, +Y right, +Z up). Part-local values are relative to the parent pivot; site values are K-01 ship UE cm.
# Usage: python k01d_data.py <source dir> <work dir>
import sys, os, json, math
import numpy as np
SRC, WORK = sys.argv[1:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D, k01d_fbx as FB
SITES = json.load(open(os.path.join(WORK, 'data', 'sites.json'), encoding='utf-8'))
BUILD = json.load(open(os.path.join(WORK, 'data', 'build-report.json'), encoding='utf-8'))
MOT = json.load(open(os.path.join(WORK, 'data', 'motion.json'), encoding='utf-8'))
DES = np.load(os.path.join(WORK, 'data', 'design.npz'))
UE = np.array([1.0, -1.0, 1.0])


def r4(v):
    return [round(float(x), 4) + 0.0 for x in v]


def ue(p):
    return np.asarray(p, float) * UE


CONTENT = {'base': 'stationary site adapter: conformal plinth (bottom 1 cm over the current roof, 4 cm minimum plate) + slewing-ring outer race r 60-80 (inner wall dark)',
           'yaw': 'turntable drum r 72 (dark bearing seal band), two hinge brackets for the arm, barrel rest with a dark pad',
           'arm': 'elevating yoke: two side arms, hinge boss r 9 tapering to the tip (half-width 7); driven in step from the brackets (actuators: 待工程验证)',
           'carrier': 'pitch cradle with trunnion stubs (dark end caps) at the arm tips',
           'barrels': 'twin barrels with collars and muzzle brakes, dark bores; rigid on the carrier (collars embedded 4 cm in the cradle front)'}
PIVOT = {'base': 'site origin: mount base centre on the mounting plane', 'yaw': 'yaw axis on the race top + 0.5 cm bearing gap',
         'arm': 'arm hinge axis (30 cm above the mounting plane)', 'carrier': 'trunnion (pitch) axis at the arm tips', 'barrels': 'same as carrier (rigid child)'}
TRI = {k: v['triangles'] for k, v in BUILD['parts'].items()}
AS = {'schema': 'k01def-assembly/1', 'id': 'ART-GP-010-P0', 'status': 'prototype greybox (MAIN244); transforms rebuild the ready (deployed) pose; not engine-verified, not installed',
      'coordinates': {'unit': 'cm', 'forward': '+X', 'right': '+Y', 'up': '+Z', 'origin': 'mount base centre on the proposed mounting plane (site origin)', 'importScale': 1,
                      'FBXUnitScaleFactor': 1,
                      'fbx': 'file values are cm in Blender axes (+X forward, +Y port) exported with axis_forward -Y / up Z: model node Lcl Rotation (0,0,180), GlobalSettings '
                             'Coord -X / Front +Y / Up +Z, as the accepted GP007-P1 FBX; UE = file x (1, -1, 1); do not rotate again',
                      'localVsShip': 'parts[].translationCm / rotationDegrees are local to the parent pivot (UE axes); siteTransforms place the root in K-01 ship UE cm'},
      'root': 'base', 'parts': [], 'siteTransforms': {}, 'budgets': {'trianglesPerSiteAssembly': BUILD['totals']['perSiteAssembly'], 'trianglesAllFbx': BUILD['totals']['triangles'],
                                                                       'limit': 6000, 'materials': list(D.MAT), 'materialLimit': 2}}
for pid in D.ORDER:
    AS['parts'].append({'partId': pid, 'parent': D.PARENT[pid], 'mesh': 'SM_K01Def_' + pid if pid != 'base' else {'T1': 'SM_K01Def_base_T1', 'T2': 'SM_K01Def_base_T2'},
                        'fbx': 'fbx/SM_K01Def_%s.fbx' % pid if pid != 'base' else {'T1': 'fbx/SM_K01Def_base_T1.fbx', 'T2': 'fbx/SM_K01Def_base_T2.fbx'},
                        'translationCm': r4(ue(D.OFFSET[pid])), 'rotationDegrees': {'pitch': 0.0, 'yaw': 0.0, 'roll': 0.0}, 'scale': [1.0, 1.0, 1.0],
                        'pivot': PIVOT[pid], 'content': CONTENT[pid], 'shells': BUILD['parts']['base_T1' if pid == 'base' else pid]['shells'],
                        'triangles': {'T1': TRI['base_T1'], 'T2': TRI['base_T2']} if pid == 'base' else TRI[pid],
                        'jointToParent': {'yaw': 'yaw', 'arm': 'arm', 'carrier': 'pitch'}.get(pid, 'rigid' if pid == 'barrels' else None)})
for k, s in SITES.items():
    AS['siteTransforms'][k] = {'originUeCm': s['originUeCm'], 'rotationDegrees': {'pitch': 0.0, 'yaw': 0.0, 'roll': 0.0}, 'mountingPlaneZCm': s['mountingPlaneZCm'],
                               'gp007Axis': s['axes'], 'originReferenceM': s['transform']['originReferenceM'],
                               'conversion': 'reference (KestrelExterior.blend dump, m, +x starboard, +y nose, +z up) -> UE cm: (X, Y, Z) = 100 * (y, x, z); '
                                             'origin = GP007 axis (x 0, y %.2f m) on this mounting plane' % s['axes']['refAxisM'][1],
                               'plinth': {k2: v for k2, v in s['plinth'].items() if k2 != 'bottomVertexZSiteCm'}}
# ---------------------------------------------------------------- joints
sp = D.LIMITS['stowSplit']
J = {'schema': 'k01def-joints/1', 'status': 'prototype limits and stow transforms; NOT final aiming limits, firing arcs or timings',
     'angleSenses': {'yaw': '+X turns toward +Y (starboard): UE FRotator Yaw', 'pitchLike': '+X turns toward +Z (nose up): UE FRotator Pitch'},
     'joints': [
         {'jointId': 'yaw', 'type': 'revolute', 'parent': 'base', 'child': 'yaw', 'pivotCm': r4(ue(D.OFFSET['yaw'])), 'pivotSiteCm': r4(ue(D.OFFSET['yaw'])),
          'axis': [0.0, 0.0, 1.0], 'positiveSense': 'yaw', 'illustration': {'+90 deg': 'barrels point +Y (starboard)', '-90 deg': 'barrels point -Y (port)'},
          'limitsDeg': list(D.LIMITS['yaw']), 'readyDeg': 0.0, 'stowedDeg': 0.0, 'note': '+-175 cable-wrap stop (no slip ring at P0); prototype'},
         {'jointId': 'arm', 'type': 'revolute', 'parent': 'yaw', 'child': 'arm', 'pivotCm': r4(ue(D.OFFSET['arm'])), 'pivotSiteCm': [0.0, 0.0, D.P['hingeZ']],
          'axis': [0.0, 1.0, 0.0], 'positiveSense': 'pitchLike', 'illustration': {'arm direction at angle a': '(-sin a, 0, cos a) in the yaw frame: +90 lies the arm flat aft'},
          'limitsDeg': list(D.LIMITS['arm']), 'readyDeg': 0.0, 'stowedDeg': 90.0},
         {'jointId': 'pitch', 'type': 'revolute', 'parent': 'arm', 'child': 'carrier', 'pivotCm': r4(ue(D.OFFSET['carrier'])), 'pivotSiteCmAtReady': [0.0, 0.0, D.P['hingeZ'] + D.P['armL']],
          'axis': [0.0, 1.0, 0.0], 'positiveSense': 'pitchLike', 'illustration': {'barrel direction': '(cos e, 0, sin e) in the yaw frame with elevation e = arm + pitch'},
          'limitsDeg': list(D.LIMITS['pitch']), 'readyDeg': 0.0, 'stowedDeg': -90.0, 'note': 'range includes the stow compensation pitch = -arm'},
         {'jointId': 'barrels', 'type': 'fixed', 'parent': 'carrier', 'child': 'barrels', 'pivotCm': [0.0, 0.0, 0.0], 'note': 'rigid at P0 (no recoil slide)'}],
     'aimingAtS0': {'yawDeg': list(D.LIMITS['yaw']), 'elevationDeg': list(D.LIMITS['elevation']), 'elevationIs': 'arm + pitch (arm = 0 at S = 0)'},
     'stow': {'variable': 'S in [0, 1]: 0 deployed (ready), 1 stowed', 'split': sp,
              'phaseA': 'S 0..%.1f: u = smoothstep(S / %.1f); yaw = yaw0 (1 - u); elevation = el0 (1 - u); arm = 0; pitch = elevation' % (sp, sp),
              'phaseB': 'S %.1f..1: w = smoothstep((S - %.1f) / %.1f); arm = 90 w; elevation = 0; pitch = -arm (barrels stay level); yaw = 0' % (sp, sp, 1 - sp),
              'heldAim': 'yaw0 / el0 are the aim when S left 0; aim input is ignored while S > 0 and resumes only at S = 0',
              'reversible': 'every joint is a continuous function of S (smoothstep has zero slope at both phase ends): pausing holds the pose, reversing retraces it, '
                            'no jump; no duration is proposed (timing belongs to gameplay)',
              'stowedPose': {'yaw': 0.0, 'arm': 90.0, 'pitch': -90.0, 'heightAboveMountingPlaneCm': MOT['sites']['T1']['envelope']['stowedHeightAboveMountingPlaneCm']}},
     'samples': []}
for S in (0.0, 0.15, 0.3, 0.5, 0.65, 0.8, 1.0):
    for aim in ((0.0, 0.0), (60.0, 30.0)):
        j = D.stow_joints(S, aim); W = D.world(j)
        row = {'S': S, 'heldAim': list(aim), 'jointsDeg': {k: round(v, 4) for k, v in j.items()},
               'localRotators': {'yaw': {'pitch': 0.0, 'yaw': round(j['yaw'], 4), 'roll': 0.0}, 'arm': {'pitch': round(j['arm'], 4), 'yaw': 0.0, 'roll': 0.0},
                                 'carrier': {'pitch': round(j['pitch'], 4), 'yaw': 0.0, 'roll': 0.0}},
               'pivotsSiteCm': {pid: r4(ue(W[pid][1])) for pid in ('yaw', 'arm', 'carrier')}}
        J['samples'].append(row)
# ---------------------------------------------------------------- markers
MK = {'schema': 'k01def-markers/1', 'status': 'JSON transforms only; candidate sockets for later code; not engine sockets',
      'coordinates': 'local = barrels part frame (UE axes, cm); forward +X along the barrel; world = full hierarchy x site transform', 'markers': {}}
for name, p in D.muzzles().items():
    m = {'part': 'barrels', 'localPositionCm': r4(ue(p)), 'localForward': [1.0, 0.0, 0.0], 'side': 'port (-Y)' if name.endswith('_l') else 'starboard (+Y)', 'world': {}}
    for key, s in SITES.items():
        o = np.array(s['originUeCm'])
        for tag, j in (('ready', D.stow_joints(0.0)), ('aim yaw +60 el +30', D.stow_joints(0.0, (60, 30))), ('stowed', D.stow_joints(1.0))):
            R, t = D.world(j)['barrels']; pw = ue(R @ p + t) + o; fw = ue(R @ np.array([1.0, 0, 0]))
            m['world'].setdefault(key, {})[tag] = {'positionUeCm': r4(pw), 'forwardUe': r4(fw)}
    MK['markers'][name] = m
MK['markers']['mount_origin'] = {'part': 'base', 'localPositionCm': [0.0, 0.0, 0.0], 'localForward': [1.0, 0.0, 0.0], 'note': 'site origin'}
MK['markers']['aim_pivot'] = {'part': 'carrier', 'localPositionCm': [0.0, 0.0, 0.0], 'localForward': [1.0, 0.0, 0.0], 'note': 'trunnion axis centre; 100 cm above the plane when ready'}
# ---------------------------------------------------------------- collision proposal (part-local, UE axes)
def bx(cid, owner, lo, hi, note=''):
    lo, hi = np.array(lo, float), np.array(hi, float)
    return {'id': cid, 'owner': owner, 'shape': 'box', 'centreCm': r4((lo + hi) / 2), 'halfExtentCm': r4((hi - lo) / 2), 'rotationDegrees': {'pitch': 0.0, 'yaw': 0.0, 'roll': 0.0}, 'note': note}


def cap(cid, owner, a, b, r, note=''):
    a, b = np.array(a, float), np.array(b, float); c = (a + b) / 2; L = float(np.linalg.norm(b - a))
    return {'id': cid, 'owner': owner, 'shape': 'capsule', 'centreCm': r4(c), 'radiusCm': r, 'cylinderLengthCm': round(L, 4), 'axisLocal': r4((b - a) / L), 'note': note}


ns = 16; drum = [r4(ue((D.P['drumR'] / math.cos(math.pi / ns) * math.cos(2 * math.pi * k / ns), D.P['drumR'] / math.cos(math.pi / ns) * math.sin(2 * math.pi * k / ns), z)))
                  for z in (0.0, D.P['drumTop'] - D.P['yawZ']) for k in range(ns)]
plinth_lo = {k: max(s['plinth']['bottomVertexZSiteCm']) for k, s in SITES.items()}
CO = {'schema': 'k01def-collision-proposal/1', 'status': 'simplified following-collision proposal for Codex; NOT engine collision, no UCX, no physics asset',
      'coordinates': 'part-local cm, UE axes, relative to the owner pivot; shapes follow their owner part through the joints',
      'shapes': [bx('race', 'base', (-80, -80, D.P['raceZ0']), (80, 80, D.P['raceZ1']), 'slewing-ring race'),
                 {'id': 'plinth_T1', 'owner': 'base', 'site': 'T1', **{k: v for k, v in bx('', '', (-86, -86, plinth_lo['T1']), (86, 86, 0.0)).items() if k not in ('id', 'owner')},
                  'note': 'flat slab from the highest plinth bottom vertex to the plane; the conformal underside (1-5.4 cm over the roof) is left to the hull collision'},
                 {'id': 'plinth_T2', 'owner': 'base', 'site': 'T2', **{k: v for k, v in bx('', '', (-86, -86, plinth_lo['T2']), (86, 86, 0.0)).items() if k not in ('id', 'owner')},
                  'note': 'T2 wedge: only the slab above the highest bottom vertex; the wedge below (up to 35 cm at the front) needs the render mesh or a convex hull per facet'},
                 {'id': 'drum', 'owner': 'yaw', 'shape': 'convex', 'verticesCm': drum, 'note': '16-gon prism circumscribing the drum'},
                 bx('bracket_l', 'yaw', (-10, -38, 6.5), (10, -31, 30.5)), bx('bracket_r', 'yaw', (-10, 31, 6.5), (10, 38, 30.5)),
                 bx('barrel_rest', 'yaw', (60, -17, 6.5), (72, 17, D.P['restTop'] - D.P['yawZ'])),
                 bx('arm_l', 'arm', (-9, -30, -9), (9, -23, 77)), bx('arm_r', 'arm', (-9, 23, -9), (9, 30, 77)),
                 bx('cradle', 'carrier', (-30, -22.5, -12), (38, 22.5, 12), 'includes the trunnion stubs'),
                 cap('barrel_l', 'barrels', (40.5, -9.5, 0), (173.5, -9.5, 0), 6.5, 'collar radius; muzzle brake inside'),
                 cap('barrel_r', 'barrels', (40.5, 9.5, 0), (173.5, 9.5, 0), 6.5)],
      'closedVsMotion': {k: {'stowedUeCm': MOT['sites'][k]['envelope']['stowedUeCm'], 'readyUeCm': MOT['sites'][k]['envelope']['deployedReadyUeCm'],
                             'fullMotionMovingPartsUeCm': MOT['sites'][k]['envelope']['fullMotionMovingPartsUeCm'],
                             'maxHorizontalRadiusFromAxisCm': MOT['sites'][k]['envelope']['maxHorizontalRadiusFromAxisCm'],
                             'maxHeightAboveMountingPlaneCm': MOT['sites'][k]['envelope']['maxHeightAboveMountingPlaneCm'],
                             'note': 'closed (stowed) bounds are not full-motion bounds; opening sweep extrema from motion.json'} for k in SITES}}
# ---------------------------------------------------------------- mesh checks
def shells_of(V, ls, lt, lv):
    par = list(range(len(V)))
    def fd(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for s, t in zip(ls, lt):
        vs = lv[s:s + t]
        for v in vs[1:]:
            a, b = fd(int(vs[0])), fd(int(v)); par[a] = b
    return np.array([fd(i) for i in range(len(V))])


def mesh_check(pid):
    V, ls, lt, lv, mi = (DES[pid + k] for k in ('_V', '_loopStart', '_loopTotal', '_loopVert', '_mat'))
    F = [tuple(lv[s:s + t]) for s, t in zip(ls, lt)]; T = D.tris_of(F)
    E = {}
    for f in F:
        for i in range(len(f)):
            e = (int(f[i]), int(f[(i + 1) % len(f)])); E[e] = E.get(e, 0) + 1
    open_ = sum(1 for e, c in E.items() if c != 1 or E.get((e[1], e[0]), 0) != 1)
    lab = shells_of(V, ls, lt, lv); vols = []
    for u in np.unique(lab):
        fs = [f for f in F if lab[f[0]] == u]; vols.append(D.signed_volume(V, fs))
    v32 = (V * UE).astype(np.float32).astype(np.float64); p0, p1, p2 = v32[T[:, 0]], v32[T[:, 1]], v32[T[:, 2]]
    c2 = (np.cross(p1 - p2, p0 - p2) ** 2).sum(1); area_mm2 = np.sqrt(c2) / 2 * 100.0
    # coplanar overlap > 1 mm^2 within the part (bucketed by plane)
    P_ = V[T]; N = np.cross(P_[:, 1] - P_[:, 0], P_[:, 2] - P_[:, 0]); L = np.linalg.norm(N, axis=1); N = N / L[:, None]
    sg = np.where(np.abs(N[:, 0]) > 1e-9, np.sign(N[:, 0]), np.where(np.abs(N[:, 1]) > 1e-9, np.sign(N[:, 1]), np.sign(N[:, 2])))
    Nc = N * sg[:, None]; d = (Nc * P_[:, 0]).sum(1); key = [tuple(np.round(n, 5)) + (round(float(x), 3),) for n, x in zip(Nc, d)]
    groups = {}
    for i, k in enumerate(key):
        groups.setdefault(k, []).append(i)
    cop = 0
    for k, g in groups.items():
        if len(g) < 2:
            continue
        lab_t = lab[T[g, 0]]
        if len(set(lab_t.tolist())) > 1:                                   # faces of two different shells in one plane
            for a in range(len(g)):
                for b in range(a + 1, len(g)):
                    if lab_t[a] != lab_t[b]:
                        A_, B_ = P_[g[a]], P_[g[b]]
                        if np.all(A_.min(0) <= B_.max(0) - 1e-3) and np.all(B_.min(0) <= A_.max(0) - 1e-3):
                            cop += 1
    return {'triangles': len(T), 'polygons': len(F), 'shells': int(len(np.unique(lab))), 'openOrNonManifoldEdges': open_, 'shellVolumesCm3': [round(v, 2) for v in vols],
            'allShellsOutward': all(v > 0 for v in vols), 'ueDropRuleFaces': int((c2 < 1e-8).sum()), 'facesBelow0.01mm2': int((area_mm2 < 0.01).sum()),
            'minFaceAreaMm2': round(float(area_mm2.min()), 4), 'coplanarCrossShellCandidates': cop, 'materials': sorted({D.MAT[k] for k in mi.tolist()})}


MC = {pid: mesh_check(pid) for pid in sorted({k[:-2] for k in DES.files if k.endswith('_V')})}
# ---------------------------------------------------------------- raw FBX
RAW = {}
for pid in MC:
    c = FB.component(os.path.join(WORK, 'fbx', 'SM_K01Def_%s.fbx' % pid)); g = c['global']
    Vd = DES[pid + '_V'].astype(np.float32).astype(np.float64)
    RAW[pid] = {'fbxVersion': c['fbxVersion'], 'unitScaleFactor': g.get('UnitScaleFactor', [None])[-1], 'originalUnitScaleFactor': g.get('OriginalUnitScaleFactor', [None])[-1],
                'upAxis': g.get('UpAxis', [None])[-1], 'upAxisSign': g.get('UpAxisSign', [None])[-1], 'frontAxis': g.get('FrontAxis', [None])[-1], 'frontAxisSign': g.get('FrontAxisSign', [None])[-1],
                'coordAxis': g.get('CoordAxis', [None])[-1], 'coordAxisSign': g.get('CoordAxisSign', [None])[-1],
                'lclTranslation': [float(x) for x in c['lcl'].get('Lcl Translation', [0, 0, 0])[-3:]], 'lclRotation': [float(x) for x in c['lcl'].get('Lcl Rotation', [0, 0, 0])[-3:]],
                'lclScaling': [float(x) for x in c['lcl'].get('Lcl Scaling', [1, 1, 1])[-3:]], 'vertices': len(c['vertices']), 'triangles': int(len(c['triangles'])),
                'materials': c['materials'], 'maxVertexDiffToDesignCm': float(np.abs(c['vertices'] - Vd).max()) if c['vertices'].shape == Vd.shape else None,
                'uvLayers': c['uvLayers'], 'normalLayers': c['normalLayers'], 'modelName': c['modelName']}
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
for name, obj in (('assembly.json', AS), ('joints.json', J), ('markers.json', MK), ('collision-proposal.json', CO)):
    json.dump(obj, open(os.path.join(WORK, 'data', name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(MC, open(os.path.join(WORK, 'reports', 'mesh-checks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(RAW, open(os.path.join(WORK, 'reports', 'roundtrip-raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01D_DATA_OK', {k: (v['openOrNonManifoldEdges'], v['allShellsOutward'], v['ueDropRuleFaces'], v['coplanarCrossShellCandidates']) for k, v in MC.items()},
      {k: (v['unitScaleFactor'], v['lclRotation'], v['maxVertexDiffToDesignCm']) for k, v in RAW.items()}, flush=True)
