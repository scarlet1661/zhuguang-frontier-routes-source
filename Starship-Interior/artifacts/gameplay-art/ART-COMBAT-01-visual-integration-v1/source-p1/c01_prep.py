# ART-COMBAT-01-P0 (Claude): CPU preparation of the integration preview. Runs the frozen K-01 prep (ship reference from the current import),
# builds the asset-reuse map (every reused file by path + SHA, checked against its frozen package SHA256SUMS), evaluates each beat (target
# pose, turret joints through the frozen GP010 design module, socket / muzzle / thrust anchors, the SYNTHETIC IF-35 / G2 payloads, ownHit
# snapped onto the hull) and each shot through the frozen UI-04 fix2 reference model (what the HUD and the world cues show), and writes the
# camera table, the event map and the chase-distance ladder. Writes only into <work>/data.
# Usage: python c01_prep.py <source dir> <游戏 root> <work dir>
import sys, os, json, hashlib, math, subprocess, copy
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import c01_common as C, c01_ui as CU
GP10_SRC = os.path.join(ROOT, C.PKG['GP010-socket'], 'source')
sys.path.insert(1, GP10_SRC)
import k01d_design as D                                                  # frozen GP010 design (P0 mechanism, unchanged in P1 / socket fix)
M, UI4_SRC = CU.load_model(ROOT, C.PKG)                                  # frozen UI-04 fix2 reference model
DATA = os.path.join(WORK, 'data'); os.makedirs(DATA, exist_ok=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def dump(name, obj):
    json.dump(obj, open(os.path.join(DATA, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- 1 K-01 ship reference (frozen prep, current import)
r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(GP10_SRC, 'k01d_prep.py'), GP10_SRC, ROOT, WORK], capture_output=True, text=True, encoding='utf-8')
if r.returncode:
    sys.exit('k01d_prep failed: ' + r.stdout[-800:] + r.stderr[-800:])
print(r.stdout.strip().splitlines()[-1], flush=True)
Z = np.load(os.path.join(DATA, 'ship-current-B.npz')); TRI_UE = Z['tris'].astype(np.float64) * C.UE; CAT = Z['cat']; CATS = [str(c) for c in Z['cats']]
NAMES = [str(n) for n in Z['names']]; OBJ = Z['obj']

# ---------------------------------------------------------------- 2 asset reuse map
USE = {'GP007-P2': ['fbx/SM_GP007_%s_LOD0.fbx' % c for c in ('hull', 'drive_l', 'drive_r', 'drive_main', 'sensor', 'power', 'cooling_l', 'cooling_r',
                                                                'weapon_body', 'weapon_barrels', 'weapon_door_l', 'weapon_door_r')] +
                   ['textures/T_GP007_%s.png' % t for t in ('BaseColor', 'Normal', 'ORM', 'EmissiveMask')] + ['material-bindings.json', 'lod-mapping.json'],
       'GP007-P1': ['assembly.json', 'markers.json'],
       'GP008-P1': ['textures/standard/T_GP008_%s.png' % t for t in ('muzzle', 'tracer', 'metal_hit', 'fault_spark', 'thrust')] + ['effects.json'],
       'GP009-P1': ['layout.json'] + ['textures/%s.png' % t for t in ('T_GP009_TargetFrame_Clear', 'T_GP009_TargetFrame_Weak', 'T_GP009_TargetFrame_Lost',
                                                                      'T_GP009_OffscreenArrow_Clear', 'T_GP009_OffscreenArrow_Weak', 'T_GP009_OffscreenArrow_Lost',
                                                                      'T_GP009_Plate', 'T_GP009_TagPlate', 'T_GP009_ComponentSlot', 'T_GP009_ThreatHatch',
                                                                      'T_GP009_LostDash', 'T_GP009_FillHatch')],
       'UI04-P1': ['textures/icons/48/enc_intent_defend.png', 'layout.json', 'state-table.csv'],
       'UI04-fix2': ['source/%s' % f for f in ('enc_model.py', 'enc_spec.json', 'enc_copy.json', 'enc_build.py', 'enc_icon.py', 'ui_common.py', 'ui_dl.py',
                                               'ui_hud.py', 'ui_screens.py', 'ui_spec.json')] + ['state-table.csv'],
       'GP010-P0': ['data/sites.json', 'data/joints.json', 'source/k01d_design.py'],
       'GP010-P1': ['fbx/SM_K01Def_%s_LOD0.fbx' % p for p in ('base_T2', 'yaw', 'arm', 'carrier')] + ['data/assembly-p1.json', 'data/material-binding.json',
                                                                                                       'data/interfaces-p1.json'],
       'GP010-socket': ['fbx/SM_K01Def_barrels_LOD0.fbx', 'source/k01d_prep.py', 'source/k01d_design.py', 'source/k01_ref.py', 'source/k01d_site.py', 'source/k01d_geom.py']}
assets, bad = [], []
for pk, files in USE.items():
    d = os.path.join(ROOT, C.PKG[pk]); sums = os.path.join(d, 'SHA256SUMS.txt')
    listed = {l[66:]: l[:64] for l in open(sums, encoding='utf-8-sig').read().splitlines() if l.strip()}
    for f in files:
        h = sha(os.path.join(d, f)); ok = listed.get(f) == h
        bad += [] if ok else ['%s/%s' % (pk, f)]
        assets.append({'package': pk, 'packagePath': C.PKG[pk], 'packageSums': sha(sums), 'path': C.PKG[pk] + '/' + f, 'sha256': h, 'listedInPackage': ok})
tc = os.path.join(ROOT, C.TERMINAL_CAPTURE)                              # P1 terminal shot: Codex Shipping capture (read only, UI-04 CAP terminal)
assets.append({'package': 'evidence', 'packagePath': None, 'packageSums': None, 'path': C.TERMINAL_CAPTURE, 'sha256': sha(tc), 'listedInPackage': None,
               'note': 'terminal view background; the encounter world is not visible in a terminal view'})
REF = json.load(open(os.path.join(DATA, 'reference.json'), encoding='utf-8'))
contracts = {k: {'path': p, 'sha256': sha(os.path.join(ROOT, p))} for k, p in C.CONTRACTS.items()}
dump('asset-reuse.json', {'schema': 'combat01-asset-reuse/1', 'note': 'every reused file by exact path + SHA-256, re-hashed now and found in its frozen package SHA256SUMS; '
                          'nothing is copied into the preview package or redrawn', 'packages': {k: C.PKG[k] for k in USE}, 'assets': assets,
                          'shipReference': {'how': 'frozen GP010 k01d_prep.py on the current K-01 import (reference.json lists its inputs and SHA)', 'inputs': REF.get('inputs')},
                          'contracts': contracts})
if bad:
    sys.exit('reused files not matching their frozen packages: %s' % bad[:5])


# ---------------------------------------------------------------- 3 beats: poses, anchors, synthetic payloads
def closest_on_tris(p, T):
    """closest point on each triangle (Ericson, vectorised) -> (point, distance) of the nearest"""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1); bp = p - b; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1); cp = p - c; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-12, 1e-12, va + vb + vc); v, w = vb / den, vc / den
    q = a + ab * v[:, None] + ac * w[:, None]
    with np.errstate(divide='ignore', invalid='ignore'):
        cand = [(d1 <= 0) & (d2 <= 0), (d3 >= 0) & (d4 <= d3), (vc <= 0) & (d1 >= 0) & (d3 <= 0), (d6 >= 0) & (d5 <= d6), (vb <= 0) & (d2 >= 0) & (d6 <= 0),
                (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)]
        val = [a, b, a + ab * (d1 / np.where(d1 - d3 == 0, 1, d1 - d3))[:, None], c, a + ac * (d2 / np.where(d2 - d6 == 0, 1, d2 - d6))[:, None],
               b + (c - b) * ((d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, 1, (d4 - d3) + (d5 - d6)))[:, None]]
    for m, vv in reversed(list(zip(cand, val))):
        q = np.where(m[:, None], vv, q)
    dist = np.linalg.norm(q - p, axis=1); i = int(np.argmin(dist))
    return q[i], float(dist[i]), i


SITES = json.load(open(os.path.join(DATA, 'sites.json'), encoding='utf-8')); O2 = np.array(SITES['T2']['originUeCm'])


def turret_world(joints):
    """part -> (R_UE, t_UE) of the T2 assembly; the barrels' native muzzle sockets (+X) through the full chain"""
    W = D.world(joints); out = {}
    for pid, (R, t) in W.items():
        out[pid] = (np.diag(C.UE) @ R @ np.diag(C.UE), O2 + t * C.UE)
    mz = {}
    for n, p in D.muzzles().items():
        Rb, tb = W['barrels']; mz[n] = {'positionUe': (O2 + (Rb @ p + tb) * C.UE).tolist(), 'directionUe': ((Rb @ np.array([1.0, 0, 0])) * C.UE).tolist()}
    return out, mz


hull = TRI_UE[np.array([CATS[c] == 'hull' for c in CAT])]
seq = {'n': 10}


def eid():
    seq['n'] += 1; return {'epoch': 'E1', 'sequence': seq['n']}


BEATS = []
for b in C.BEATS:
    tp = C.target_pose(b); ts = C.turret_state(b)
    J = D.stow_joints(ts['stowS'], tuple(ts['aim'])); TW, MZ = turret_world(J)
    deployed = b['target']['weapons'] == 'deployed'
    fx, g2 = {'targetFired': [], 'ownHit': [], 'targetDisabled': []}, []
    cards = []
    for ev in b['events']:
        if ev['kind'] == 'targetFired':
            m = np.array(C.target_point(b, C.GP007_MUZZLE[ev['muzzle']])); aim = np.array(ev['aimAtUe']); d = aim - m; L = float(np.linalg.norm(d)); d /= L
            pay = {'eventId': eid(), 'sourceActorId': 'interceptor', 'positionCm': m.tolist(), 'effectId': 'muzzle', 'directionUE': d.tolist()}
            fx['targetFired'].append(pay)
            cards += [{'effect': 'muzzle', 'side': 'enemy', 'positionUe': m.tolist(), 'xAxisUe': d.tolist(), 'frame': 3, 'event': pay['eventId']},
                      {'effect': 'tracer', 'side': 'enemy', 'positionUe': (m + d * min(0.45 * L, L - 300)).tolist(), 'xAxisUe': d.tolist(), 'frame': None,
                       'event': pay['eventId'], 'pathLengthCm': L, 'headFraction': 0.45}]
        elif ev['kind'] == 'ownHit':
            q, dd, i = closest_on_tris(np.array(ev['nearUe'], float), hull); t = hull[i]
            n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n)
            n = n if n @ (q - np.array([q[0], 0.0, 150.0])) > 0 else -n        # outward: away from the ship's long axis
            pay = {'eventId': eid(), 'sourceActorId': 'k01', 'positionCm': q.tolist(), 'effectId': 'metal_hit', 'normalUE': n.tolist()}
            fx['ownHit'].append(pay)
            cards.append({'effect': 'metal_hit', 'side': 'hit', 'positionUe': (q + n * 0.5).tolist(), 'xAxisUe': n.tolist(), 'frame': 4, 'event': pay['eventId'],
                          'snappedFromUe': list(ev['nearUe']), 'snapDistanceCm': round(dd, 3)})
        elif ev['kind'] == 'ownTurretFired':
            m = MZ[ev['muzzle']]; p = np.array(m['positionUe']); d = np.array(m['directionUe']); L = float(np.linalg.norm(np.array(tp['positionUe']) - p))
            pay = {'eventId': eid(), 'sourceActorId': 'k01', 'turretId': 'k01_t2', 'muzzleId': ev['muzzle'], 'effectId': 'muzzle', 'positionCm': p.tolist(),
                   'directionUE': d.tolist(), 'contract': ev['contract']}
            g2.append(pay)
            cards += [{'effect': 'muzzle', 'side': 'own', 'positionUe': p.tolist(), 'xAxisUe': d.tolist(), 'frame': 3, 'event': pay['eventId']},
                      {'effect': 'tracer', 'side': 'own', 'positionUe': (p + d * (0.35 * L)).tolist(), 'xAxisUe': d.tolist(), 'frame': None, 'event': pay['eventId'],
                       'pathLengthCm': L, 'headFraction': 0.35}]
    thrust = []
    for n, loc in C.GP007_THRUST.items():
        thrust.append({'effect': 'thrust', 'side': 'thrust', 'nozzle': n, 'positionUe': C.target_point(b, loc), 'xAxisUe': (tp['R'] @ np.array([-1.0, 0, 0])).tolist(),
                       'frame': 0, 'scale': 1.5 if n == 'thrust_main' else 1.0})
    BEATS.append({'id': b['id'], 'shot': b['shot'], 'zh': b['zh'], 'uiState': b['uiState'], 'distanceText': b['distanceText'],
                  'target': {'positionUe': tp['positionUe'], 'yawDeg': tp['yawDeg'], 'pitchDeg': tp['pitchDeg'], 'weapons': b['target']['weapons'],
                             'rangeFromOrbitCentreM': b['target']['rangeM'], 'azDeg': b['target']['azDeg'], 'elDeg': b['target']['elDeg']},
                  'turret': dict(ts, joints={k: round(v, 6) for k, v in J.items()}, sockets=MZ,
                                 parts={pid: {'rotationUe': R.tolist(), 'translationUe': t.tolist()} for pid, (R, t) in TW.items()},
                                 g1={'available': True, 'phase': ts['phase'], 'stowS': ts['stowS'], 'yawDeg': J['yaw'], 'armDeg': J['arm'], 'carrierPitchDeg': J['pitch'],
                                     'site': 'T2', 'note': 'SYNTHETIC G1 snapshot (planned-contract-not-implemented)'}),
                  'if35': fx, 'g2': g2, 'cards': cards, 'thrustCards': thrust,
                  'events': [dict(e, synthetic=True) for e in b['events']]})

# ---------------------------------------------------------------- 4 shots: cameras, projections and the UI-04 model output
def ui_state(bt, view, cam, ui_override=None):
    b = next(x for x in BEATS if x['id'] == bt['id'])
    if cam is None:                                                      # terminal: no world camera, the model draws no target in this view
        proj = {'screen': 'off', 'centrePx': [0.0, 0.0], 'bboxPx': {'x': 0.0, 'y': 0.0}, 'depthCm': 0.0}
    else:
        xy, z = C.project(cam, C.corners(C.beat(bt['id'])))
        c, zc = C.project(cam, b['target']['positionUe'])
        if zc[0] <= 0:
            scr = 'behind'
        elif 0 <= c[0, 0] <= 1920 and 0 <= c[0, 1] <= 1080:
            scr = 'on'
        else:
            scr = 'off'
        size = {'x': float(np.ptp(xy[:, 0])), 'y': float(np.ptp(xy[:, 1]))} if (z > 0).all() else {'x': 0.0, 'y': 0.0}
        proj = {'screen': scr, 'centrePx': [float(c[0, 0]), float(c[0, 1])], 'bboxPx': size, 'depthCm': float(zc[0])}
    s = CU.build_state(M, b, view, proj, C.beat(bt['id'])['escape'], ui_override)
    o = M.surfaces(s); R = M.layout(s)
    return s, o, R, proj


TA, TE1, TE2 = TRI_UE[:, 0], TRI_UE[:, 1] - TRI_UE[:, 0], TRI_UE[:, 2] - TRI_UE[:, 0]
GLASS = np.array([NAMES[o].split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort') for o in OBJ])


def hull_blocked(o, p):
    """Moller-Trumbore against every current-import triangle except the canopy glass (clear in the preview)"""
    d = np.asarray(p, float) - o; L = np.linalg.norm(d); d = d / L
    h = np.cross(d, TE2); a = (TE1 * h).sum(1); ok = (np.abs(a) > 1e-9) & ~GLASS; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = o - TA; u = f * (s * h).sum(1); q = np.cross(s, TE1); v = f * (q @ d); t = f * (TE2 * q).sum(1)
    return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1) & (t < L - 30)).any())


SHOTS, EVMAP = [], []
for sh in C.SHOTS_P1:
    cam = C.shot_camera(sh); bt = C.beat(sh['beat']); b = next(x for x in BEATS if x['id'] == sh['beat'])
    s, o, R, proj = ui_state(bt, sh['view'], cam, sh.get('uiState'))
    fxpx, occ, tur_vis, centre_occ = [], [], False, None
    if cam is not None:
        dT = C.dist_cm(cam, b['target']['positionUe']); dTur = C.dist_cm(cam, np.array(C.T2_ORIGIN_UE) + [0, 0, 60])
        for cd in b['cards']:
            dd = C.dist_cm(cam, cd['positionUe']); k = C.px_per_cm(cam, dd)
            nom = {'muzzle': (100, 60), 'tracer': (400, 10), 'metal_hit': (60, 100)}[cd['effect']]
            (pxy,), (pz,) = C.project(cam, [cd['positionUe']])
            fxpx.append({'effect': cd['effect'], 'side': cd['side'], 'distanceCm': round(dd, 1), 'nominalLengthPx': round(nom[0] * k, 2), 'nominalWidthPx': round(nom[1] * k, 2),
                         'anchorPx': [round(float(pxy[0]), 1), round(float(pxy[1]), 1)], 'inFront': bool(pz > 0)})
        eye = np.array(cam['eyeUe']); tpz = C.target_pose(bt); samp = [np.array(tpz['positionUe']) + tpz['R'] @ (np.array(k) * C.GP007_HALF * 0.6)
                                                                       for k in [(0, 0, 0)] + [(i, j, l) for i in (-1, 1) for j in (-1, 1) for l in (-1, 1)]]
        occ = [hull_blocked(eye, p) for p in samp] if proj['screen'] == 'on' else []
        centre_occ = occ[0] if occ else None                             # P1 rule: the centre ray decides "own hull hides the target"
        tq = np.array(C.T2_ORIGIN_UE) + [0, 0, 60]; (tqx,), (tqz,) = C.project(cam, [tq])
        tur_vis = bool(tqz > 0 and 0 <= tqx[0] <= 1920 and 0 <= tqx[1] <= 1080 and not hull_blocked(eye, tq))
    SHOTS.append({'id': sh['id'], 'beat': sh['beat'], 'view': sh['view'], 'camera': sh['camera'], 'eyeUe': cam['eyeUe'] if cam else None, 'lookUe': cam['lookUe'] if cam else None,
                  'p1': {k: sh[k] for k in ('explicitPage', 'renderFrom', 'hold', 'background', 'uiState') if k in sh},
                  'targetHullOcclusion': (round(sum(occ) / len(occ), 3) if occ else None), 'targetCentreOccluded': centre_occ, 'turretInViewUnoccluded': tur_vis,
                  'fovHDeg': cam['fovHDeg'] if cam else None,
                  'fovVDeg1080': round(math.degrees(2 * math.atan(math.tan(math.radians(cam['fovHDeg']) / 2) * 1080 / 1920)), 3) if cam else None,
                  'distanceToTargetM': round(dT / 100, 2) if cam else None, 'distanceToTurretM': round(dTur / 100, 2) if cam else None, 'target': proj,
                  'gp007LengthPx': round(1200 * C.px_per_cm(cam, dT), 1) if cam else None, 'effects': fxpx, 'uiState': s['id'],
                  'hud': {'strip': (M.COPY[o['strip']['phrase']] + (' ' + o['strip']['name'] if o['strip'].get('name') else '')) if o['strip'] else None,
                          'target': ({'kind': o['target']['kind'], 'style': o['target']['style'], 'distance': (o['target'].get('tag') or {}).get('distance')} if o['target'] else None),
                          'intent': M.COPY[o['intentDock']['label']] if o['intentDock'] else None, 'components': o['compDock'],
                          'alert': o['alert']['text'] if o['alert'] else None, 'toast': o['toast']['text'] if o['toast'] else None,
                          'hold': o['hold'], 'world': o['world'], 'layoutKeys': sorted(R)}})
for b in BEATS:
    for e in b['events']:
        row = {'beat': b['id'], 'kind': e['kind'], 'contract': e['contract'], 'synthetic': True}
        if e['kind'] in ('targetFired', 'ownHit'):
            row['payload'] = b['if35'][e['kind']][0 if e['kind'] == 'ownHit' else [x for x in b['events'] if x['kind'] == 'targetFired'].index(e)]
            row['presentation'] = M.FX_OF[e['kind']]; row['decidedBy'] = 'UI-04 fix2 enc_model.consume / world (IF-35: cue only for a NEW event, none while held)'
        elif e['kind'] == 'ownTurretFired':
            row['payload'] = next(g for g in b['g2'] if g['muzzleId'] == e['muzzle'])
            row['presentation'] = ['GP008 muzzle (own)', 'GP008 tracer (own)']
            row['decidedBy'] = 'G2 ownTurretFired is planned / enabled=false and NOT in the UI-04 model; shown here only as a labelled synthetic preview'
        else:
            row['payload'] = e.get('args'); row['presentation'] = 'HUD / journal per UI-04 state %s' % b['uiState']; row['decidedBy'] = 'UI-04 fix2 enc_model'
        EVMAP.append(row)
UNKNOWN = ['rate of fire, damage, hit chance and shot timing: not defined anywhere; one representative frame per cue',
           'final firing arc / safe no-fire zones (T1 antenna, C2 / A2 / A2f, hull): engineering-pending, prototype limits only',
           'own-fire impact on the target: no event exists (IF-35 has targetFired / ownHit / targetDisabled only) - not shown',
           'faction tint, intensity, playback rate: runtime Tint / Intensity (preview tints only)',
           'automatic navigation resume: not done; R2 waits for the player C takeover (IF-33)',
           'component damage (IF-29): not synthesised - components stay unknown (dock hidden), including after the ownHit cue',
           'G1 snapshot backend, G2 event, IF-25..IF-35 live data: planned, not implemented; every value here is synthetic']
dump('scenario.json', {'schema': 'combat01-scenario/1', 'status': 'SYNTHETIC integration preview; no backend, nothing enabled', 'frames': 'UE ship frame cm (+X fwd, +Y stbd, +Z up)',
                       'beats': BEATS, 'cameras': {'external': C.ORBIT, 'seated': C.SEAT, 'playerOrbit': C.PLAYER_ORBIT, 'occlusionOrbit': C.OCCLUSION_ORBIT}, 'tints': C.TINT})
# P1 continuous shot table: presentation order only (seconds of the preview cut, NOT combat timing, rate of fire or a gameplay clock)
SEQ, t = [], 0.0
CUT = {'S1': [('S1-ext', 3.0), ('S1-sea', 2.0)], 'S2': [('S2-sea', 3.0), ('S2-sea-page', 2.0), ('S2-ext', 2.0)],
       'S3': [('S3-ext', 3.0), ('S3-orb', 3.0), ('S3-occ', 2.0), ('S3-sea', 2.0), ('H-pause', 2.0)],
       'S4': [('S4-ext', 3.0), ('H-save', 2.0), ('H-term', 2.0), ('S4-sea', 2.0)], 'S5': [('S5-ext', 3.0), ('S5-sea', 2.0)]}
SH = {s['id']: s for s in SHOTS}
for b in C.BEATS:
    for sid, dur in CUT[b['id']]:
        s = SH[sid]; SEQ.append({'t0': t, 'duration': dur, 'shot': sid, 'beat': b['id'], 'beatName': b['shot'], 'view': s['view'], 'camera': s['camera'],
                                 'uiState': s['uiState'], 'branch': s['p1'].get('hold') or ('explicit page' if s['p1'].get('explicitPage') else None),
                                 'events': [e['kind'] for e in b['events']] if not s['p1'].get('hold') else ['(held: consumed without presentation)'],
                                 'transition': 'cut'})
        t += dur
assert sorted(x['shot'] for x in SEQ) == sorted(SH), 'every shot appears once in the sequence'
dump('shot-sequence.json', {'schema': 'combat01-shot-sequence/1', 'note': 'presentation order and cut lengths of the preview only - not combat timing, rate of fire, '
                            'cooldowns or a gameplay clock; hold branches show the installed gates of UI-04 N6 / S3 / N5', 'totalSeconds': t, 'cuts': SEQ})
# P1 socket up-axis correction (Codex native re-import, read only)
VR = 'Starship-Unreal-Lab/Automation/Evidence/Deliveries251-20261030/native-20261030-213822/verify-result.json'
SFX = C.GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/data/socket-fix.json'
vr = json.load(open(os.path.join(ROOT, VR), encoding='utf-8')); sfx = json.load(open(os.path.join(ROOT, SFX), encoding='utf-8'))
dump('socket-up-correction.json', {'schema': 'combat01-socket-up-correction/1', 'package': C.PKG['GP010-socket'],
                                   'evidence': {'path': VR, 'sha256': sha(os.path.join(ROOT, VR))}, 'socketFixRecord': {'path': SFX, 'sha256': sha(os.path.join(ROOT, SFX))},
                                   'measured': {s['name']: {'positionCm': s['positionCm'], 'direction': s['direction'], 'up': s['up'], 'positionErrorCm': s['positionErrorCm'],
                                                            'directionErrorDegrees': s['directionErrorDegrees']} for s in vr['sockets']},
                                   'predictedInSocketFix': {n: v['predictedNative']['up'] for n, v in sfx['files']['fixed']['sockets'].items()},
                                   'correction': 'the native socket up axis is -Z (roll 180 deg), not the +Z the socket-fix README / socket-fix.json predicted; the calibrated '
                                                 'model only fixed the forward axis. Position and +X forward pass (Codex native import and reload). The interface uses position '
                                                 'and forward only, so the FBX is not changed and the frozen packages stay as they are.'})
PROBES = []                                                              # hull occlusion of the S3 target from port-side orbits (default distance)
b3 = C.beat('S3'); t3 = C.target_pose(b3)
s3 = [np.array(t3['positionUe']) + t3['R'] @ (np.array(k) * C.GP007_HALF * 0.6) for k in [(0, 0, 0)] + [(i, j, l) for i in (-1, 1) for j in (-1, 1) for l in (-1, 1)]]
for yaw, el, dist in ((-0.9, 0.12, 3100.0), (-0.9, 0.18, 3100.0), (-0.9, 0.18, 4000.0), (C.ORBIT['yawRad'], C.ORBIT['elevationRad'], C.ORBIT['distanceCm'])):
    cam = C.cam_orbit(yaw, el, dist); eye = np.array(cam['eyeUe'])
    PROBES.append({'yawRad': yaw, 'elevationRad': el, 'distanceCm': dist, 'beat': 'S3', 'targetSamplesBlocked': int(sum(hull_blocked(eye, p) for p in s3)), 'samples': len(s3)})
dump('cameras.json', {'schema': 'combat01-cameras/1', 'resolutions': C.RES, 'shots': SHOTS, 'occlusionProbes': PROBES,
                      'note': 'FOV is horizontal (UE); 720p uses the same camera; distances from the camera eye; projections at 1920x1080'})
dump('event-map.json', {'schema': 'combat01-event-map/1', 'allSynthetic': True, 'rows': EVMAP, 'unknown': UNKNOWN,
                        'notInvented': ['rate of fire', 'damage', 'final firing arc', 'save fields', 'automatic navigation resume']})
lad = []
for view in ('external', 'seated'):
    cam = C.cam_external() if view == 'external' else C.cam_seated()
    for dm in C.CHASE_LADDER_M:
        k = C.px_per_cm(cam, dm * 100)
        lad.append({'view': view, 'distanceM': dm, 'gp007LengthPx1080': round(1200 * k, 1), 'gp007LengthPx720': round(1200 * k * 2 / 3, 1),
                    'tracerWidthPx1080': round(10 * k, 2), 'tracerWidthPx720': round(10 * k * 2 / 3, 2), 'tracerLengthPx1080': round(400 * k, 1),
                    'muzzleLengthPx1080': round(100 * k, 1), 'metalHitPx1080': round(100 * k, 1)})
dump('distance-ladder.json', {'schema': 'combat01-distance-ladder/1', 'what': 'nominal on-screen sizes along the line of sight (broadside upper bound for the craft length) '
                              'at the Codex GP007-P2 chase distances, both installed FOVs', 'rows': lad})
print('C01_PREP_OK beats', len(BEATS), 'shots', len(SHOTS), 'assets', len(assets), flush=True)
