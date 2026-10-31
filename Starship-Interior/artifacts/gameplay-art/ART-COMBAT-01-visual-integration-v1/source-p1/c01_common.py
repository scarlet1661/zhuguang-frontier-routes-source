# ART-COMBAT-01-P0 (Claude, MAIN250): shared definition of the first self-defence encounter integration preview - frozen package paths,
# the five beats (threat detected / choose response / self-defence / escape / ended awaiting player navigation takeover), the interceptor
# path, the K-01 turret pose per beat (G1 single-S mapping, prototype limits), the SYNTHETIC events (IF-31 / IF-35 / G2, all labelled), the
# two installed cameras (external orbit default, seated cockpit eye) and the projection used by the HUD and the metrics. numpy only.
# Frames: UE ship frame (cm, +X forward, +Y starboard, +Z up, ship at the world origin as in the runtime); Blender build frame B = UE with y
# negated (the K-01 / GP007 / GP010 convention).
import math, json, os
import numpy as np

GA = 'Starship-Interior/artifacts/gameplay-art/'
PKG = {'GP007-P1': GA + 'ART-GP-007-interceptor-grey-v1/staging-p1', 'GP007-P2': GA + 'ART-GP-007-interceptor-visual-v1/staging-p2',
       'GP008-P1': GA + 'ART-GP-008-combat-feedback-v1/staging-p1', 'GP009-P1': GA + 'ART-GP-009-encounter-hud-v1/staging-p1',
       'UI04-P1': GA + 'ART-UI-04-encounter-guidance-v1/staging-p1', 'UI04-fix2': GA + 'ART-UI-04-encounter-guidance-v1/staging-p1-fix2',
       'GP010-P0': GA + 'ART-GP-010-K01-defense-grey-v1/staging-p0', 'GP010-P1': GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-material',
       'GP010-socket': GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix'}
CONTRACTS = {'combat': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-COMBAT-01-visual-integration-main250.json',
             'encounter': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json',
             'turret': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-P1-main248.json',
             'request': 'Starship-Unreal-Lab/Docs/ArtRequests.md',
             'cameraSource': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp',
             'cameraHeader': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerCharacter.h',
             'mechanisms': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerMechanisms.h',
             'gp007Engineering': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-007-P2-main223-engineering.json'}
UE = np.array([1.0, -1.0, 1.0])
RES = {'1080p': (1920, 1080), '720p': (1280, 720)}

# ---------------------------------------------------------------- installed cameras (WayfarerCharacter.cpp / .h, read only)
ORBIT = {'centre': (0.0, 0.0, 100.0), 'yawRad': -0.68, 'elevationRad': 0.36, 'distanceCm': 3100.0, 'fovHDeg': 52.0, 'distanceRangeCm': (2200.0, 16000.0),
         'source': 'UpdateOrbit(): Center (0,0,100), Direction(cos yaw cos el, sin yaw cos el, sin el) * Distance, FieldOfView 52; defaults OrbitYaw -.68, '
                   'Elevation .36, Distance 3100 (WayfarerCharacter.h); ZoomOrbit clamps 2200..16000'}
SEAT = {'actorUe': (725.0, 0.0, 111.0), 'eyeOffsetCm': 76.0, 'fovHDeg': 76.0,
        'source': 'ToggleSeat(): SetActorLocation(Unity(0,.12,7.25) + (0,0,99)), Unity(X,Y,Z) = (Z,X,Y)*100 (WayfarerMechanisms.h); CrewCamera relative (0,0,76), '
                  'FieldOfView 76; control rotation zero (looks +X); seated free look only while dragging'}
CHASE_LADDER_M = (20.0, 45.0, 80.0, 140.0, 240.0)                      # Codex GP007-P2 chase captures 2000 / 4500 / 8000 / 14000 / 24000 cm


def cam_external():
    c = np.array(ORBIT['centre']); y, e = ORBIT['yawRad'], ORBIT['elevationRad']
    d = np.array([math.cos(y) * math.cos(e), math.sin(y) * math.cos(e), math.sin(e)])
    return {'view': 'external', 'eyeUe': (c + d * ORBIT['distanceCm']).tolist(), 'lookUe': c.tolist(), 'fovHDeg': ORBIT['fovHDeg'], 'roll': 0.0}


def cam_seated():
    eye = np.array(SEAT['actorUe']) + [0, 0, SEAT['eyeOffsetCm']]
    return {'view': 'seated', 'eyeUe': eye.tolist(), 'lookUe': (eye + [1000.0, 0, 0]).tolist(), 'fovHDeg': SEAT['fovHDeg'], 'roll': 0.0}


def basis(cam):
    """UE camera basis: forward f, right r (UE +Y side when looking +X), up u"""
    f = np.array(cam['lookUe'], float) - cam['eyeUe']; f /= np.linalg.norm(f)
    r = np.cross([0, 0, 1.0], f); r = r / np.linalg.norm(r) if np.linalg.norm(r) > 1e-9 else np.array([0, 1.0, 0])
    r = -r if r @ np.cross(f, [0, 0, 1.0]) > 0 else r                    # UE is left-handed: right = up x forward
    u = np.cross(f, r); u = -u if u[2] < 0 else u
    return f, r, u


def project(cam, P, res=(1920, 1080)):
    """UE points -> screen pixels (x right, y down) and depth; horizontal FOV as in UE"""
    W, H = res; f, r, u = basis(cam); P = np.atleast_2d(np.asarray(P, float)) - cam['eyeUe']
    z = P @ f; fx = (W / 2) / math.tan(math.radians(cam['fovHDeg']) / 2)
    with np.errstate(divide='ignore', invalid='ignore'):
        x = W / 2 + (P @ r) / z * fx; y = H / 2 - (P @ u) / z * fx
    return np.stack([x, y], 1), z


def px_per_cm(cam, dist_cm, res=(1920, 1080)):
    return (res[0] / 2) / math.tan(math.radians(cam['fovHDeg']) / 2) / dist_cm


# ---------------------------------------------------------------- GP007 interceptor (assembly cm, UE axes, AABB centre at the origin)
GP007_HALF = np.array([600.0, 330.0, 160.0])                            # P1 assembly.json length 1200 cm; half extents of the closed-pose AABB (approx.)
GP007_MUZZLE = {'muzzle_l': (537.7522, -12.4496, -113.4294), 'muzzle_r': (537.7522, 12.4496, -113.4294)}   # deployedCandidateCm (markers.json)
GP007_THRUST = {'thrust_main': (-600.0, 0.0, -37.3487), 'thrust_l': (-568.8761, -290.4899, -37.3487), 'thrust_r': (-568.8761, 290.4899, -37.3487)}


def rot_yaw_pitch(yaw, pitch):
    """UE FRotator (yaw about +Z toward +Y, pitch nose up) -> 3x3 matrix in UE axes"""
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]); Ry = np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])
    return Rz @ Ry


def spherical(range_m, az_deg, el_deg, centre=ORBIT['centre']):
    a, e = math.radians(az_deg), math.radians(el_deg)
    return (np.array(centre) + range_m * 100.0 * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])).tolist()


# ---------------------------------------------------------------- K-01 turret (G1, MAIN248): T2 preferred candidate, P0 mechanism
T2_ORIGIN_UE = (-300.0, 0.0, 373.0)                                     # P0 data/sites.json originUeCm
CARRIER_PIVOT_LOCAL = (0.0, 0.0, 100.0)                                 # yaw 9.5 + arm hinge 20.5 + arm 70 above the mounting plane
LIMITS = {'yaw': (-175.0, 175.0), 'elevation': (-5.0, 75.0)}


def turret_aim(target_ue):
    """yaw / elevation of the barrels toward a UE point from the deployed carrier pivot (prototype limits; not a firing arc)"""
    piv = np.array(T2_ORIGIN_UE) + CARRIER_PIVOT_LOCAL; d = np.asarray(target_ue, float) - piv
    yaw = math.degrees(math.atan2(d[1], d[0])); el = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
    ok = LIMITS['yaw'][0] <= yaw <= LIMITS['yaw'][1] and LIMITS['elevation'][0] <= el <= LIMITS['elevation'][1]
    return yaw, el, ok


# ---------------------------------------------------------------- the five beats (contract "shots"); everything event-like is SYNTHETIC
TINT = {'enemy': '#FFB46A', 'own': '#BFE8FF', 'hit': '#FFD9A0', 'thrust': '#9FD8FF'}   # preview tints only: faction colours are a runtime Tint
# Bearings are measured from the orbit centre (0, 0, 100): azimuth from +X toward starboard +Y, elevation above the horizontal. They were
# chosen against the two installed cameras: the default orbit looks aft-starboard and 20.6 deg down, the seat looks forward +-38 deg, so each
# beat is seen directly in one view and through the off-screen arrow in the other.
BEATS = [
    {'id': 'S1', 'shot': 'threat detected', 'zh': '发现威胁', 'uiState': 'A5', 'distanceText': '80 m',
     'target': {'rangeM': 80.0, 'azDeg': 145.0, 'elDeg': -4.0, 'heading': 'toShip', 'weapons': 'closed'},
     'turret': {'phase': 'stowed', 'S': 1.0, 'aim': None},
     'events': [{'kind': 'identified', 'contract': 'IF-31 (MAIN241)', 'args': {'identity': 'hostile'}}], 'escape': None, 'thrust': True},
    {'id': 'S2', 'shot': 'choose response', 'zh': '选择应对', 'uiState': 'A8', 'distanceText': '45 m',
     'target': {'rangeM': 45.0, 'azDeg': 22.0, 'elDeg': 8.0, 'heading': 'toShip', 'weapons': 'deployed'},
     'turret': {'phase': 'stowed', 'S': 1.0, 'aim': None},
     'events': [{'kind': 'threat', 'contract': 'IF-31 (MAIN241)', 'args': {}},
                {'kind': 'targetFired', 'contract': 'IF-35 (MAIN241)', 'muzzle': 'muzzle_r', 'aimAtUe': (640.0, 140.0, 300.0)}],
     'escape': None, 'thrust': True},
    {'id': 'S3', 'shot': 'self-defense', 'zh': '自卫', 'uiState': 'B4', 'distanceText': '45 m',
     'target': {'rangeM': 45.0, 'azDeg': 128.0, 'elDeg': 0.5, 'heading': 'toShip', 'weapons': 'deployed'},
     'turret': {'phase': 'ready', 'S': 0.0, 'aim': 'target'},
     'events': [{'kind': 'targetFired', 'contract': 'IF-35 (MAIN241)', 'muzzle': 'muzzle_l', 'aimAtUe': (-120.0, 170.0, 330.0)},
                {'kind': 'ownHit', 'contract': 'IF-35 (MAIN241)', 'nearUe': (-60.0, 190.0, 320.0)},
                {'kind': 'ownTurretFired', 'contract': 'G2 (MAIN248, planned, enabled=false)', 'muzzle': 'muzzle_l'},
                {'kind': 'ownTurretFired', 'contract': 'G2 (MAIN248, planned, enabled=false)', 'muzzle': 'muzzle_r'}],
     'escape': None, 'thrust': True},
    {'id': 'S4', 'shot': 'escape', 'zh': '脱离', 'uiState': 'B2', 'distanceText': '110 m',
     'target': {'rangeM': 110.0, 'azDeg': 152.0, 'elDeg': -4.0, 'heading': 'toShip', 'weapons': 'closed'},
     'turret': {'phase': 'stowing', 'S': 0.62, 'aim': 'held'},
     'events': [{'kind': 'intent', 'contract': 'IF-27 / IF-31 (MAIN241)', 'args': {'intent': 'escape', 'result': 'accepted'}}],
     'escape': {'escapeState': 'inProgress', 'escapeProgress': 0.6}, 'thrust': True},
    {'id': 'S5', 'shot': 'ended awaiting player navigation takeover', 'zh': '结束 · 等待玩家恢复导航', 'uiState': 'R2', 'distanceText': None,
     'target': {'rangeM': 240.0, 'azDeg': 156.0, 'elDeg': -7.0, 'heading': 'away', 'weapons': 'closed'},
     'turret': {'phase': 'stowed', 'S': 1.0, 'aim': None},
     'events': [{'kind': 'ended', 'contract': 'IF-31 / IF-33 (MAIN241)', 'args': {'outcome': 'escaped'}, 'navResume': 'await_player'}],
     'escape': None, 'thrust': False},
]
VIEWS = ('external', 'seated')
PLAYER_ORBIT = {'yawRad': -0.9, 'elevationRad': 0.18, 'distanceCm': 4000.0,
                'why': 'player-dragged / zoomed orbit (ApplyLookDelta drag, ZoomOrbit 2200..16000) - NOT the default; chosen by a hull-occlusion ray search '
                       'so the S3 exchange is framed (at the default distance 3100 the hull hides the interceptor from this side)'}
SHOTS = [{'id': '%s-%s' % (b['id'], v[:3]), 'beat': b['id'], 'view': v, 'camera': 'default'} for b in BEATS for v in VIEWS] + \
        [{'id': 'S3-orb', 'beat': 'S3', 'view': 'external', 'camera': 'playerOrbit'}]


# P1 (user 2026-10-30): the P0 shots stay (same cameras, before / after) plus the rule cases - a page the player opened (S2-sea-page), own
# hull hiding the target (S3-occ, a port-side player orbit that the P0 framing search rejected), pause, navigation save failure and a
# terminal. Holds reuse the UI-04 fix2 states N6 / S3 / N5. renderFrom: same camera and same world cues as an existing shot (no new render).
OCCLUSION_ORBIT = {'yawRad': -0.9, 'elevationRad': 0.12, 'distanceCm': 3100.0,
                   'why': 'player-dragged orbit at the default distance from the port side: the K-01 hull hides the S3 interceptor (P0 probe 5 / 9 samples)'}
TERMINAL_CAPTURE = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261029-222758-00f0acf4/repair-26-12.png'   # UI-04 CAP terminal (read only)
SHOTS_P1 = SHOTS + [
    {'id': 'S2-sea-page', 'beat': 'S2', 'view': 'seated', 'camera': 'default', 'explicitPage': True, 'renderFrom': 'S2-sea'},
    {'id': 'S3-occ', 'beat': 'S3', 'view': 'external', 'camera': 'occlusionOrbit'},
    {'id': 'H-pause', 'beat': 'S3', 'view': 'external', 'camera': 'default', 'uiState': 'N6', 'hold': 'pause'},
    {'id': 'H-save', 'beat': 'S4', 'view': 'external', 'camera': 'default', 'uiState': 'S3', 'hold': 'save_failed', 'renderFrom': 'S4-ext'},
    {'id': 'H-term', 'beat': 'S4', 'view': 'terminal', 'camera': 'none', 'uiState': 'N5', 'hold': 'terminal', 'background': TERMINAL_CAPTURE},
]


def beat(bid):
    return next(b for b in BEATS if b['id'] == bid)


def cam_orbit(yaw, el, dist):
    c = np.array(ORBIT['centre']); d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
    return {'view': 'external', 'eyeUe': (c + d * dist).tolist(), 'lookUe': c.tolist(), 'fovHDeg': ORBIT['fovHDeg'], 'roll': 0.0}


def shot_camera(sh):
    if sh['camera'] == 'playerOrbit':
        return cam_orbit(PLAYER_ORBIT['yawRad'], PLAYER_ORBIT['elevationRad'], PLAYER_ORBIT['distanceCm'])
    if sh['camera'] == 'occlusionOrbit':
        return cam_orbit(OCCLUSION_ORBIT['yawRad'], OCCLUSION_ORBIT['elevationRad'], OCCLUSION_ORBIT['distanceCm'])
    if sh['camera'] == 'none':
        return None
    return cam_external() if sh['view'] == 'external' else cam_seated()


def target_pose(b):
    t = b['target']; p = np.array(spherical(t['rangeM'], t['azDeg'], t['elDeg']))
    to_ship = np.array(ORBIT['centre']) - p
    if t['heading'] == 'toShip':
        fwd = to_ship
    elif t['heading'] == 'away':
        fwd = -to_ship
    else:                                                                # crossing: perpendicular to the line of sight, same height, heading aft
        fwd = np.cross([0, 0, 1.0], to_ship)
        fwd = -fwd if fwd[0] > 0 else fwd
    yaw = math.degrees(math.atan2(fwd[1], fwd[0])); pitch = math.degrees(math.atan2(fwd[2], math.hypot(fwd[0], fwd[1])))
    return {'positionUe': p.tolist(), 'yawDeg': yaw, 'pitchDeg': pitch, 'R': rot_yaw_pitch(yaw, pitch)}


def target_point(b, local):
    tp = target_pose(b); return (np.array(tp['positionUe']) + tp['R'] @ np.asarray(local, float)).tolist()


def turret_state(b):
    t = b['turret']; tp = target_pose(b)
    if t['aim'] == 'target':
        yaw, el, ok = turret_aim(tp['positionUe']); aim = (yaw, el)
    elif t['aim'] == 'held':                                             # the aim latched when stowing began = the S3 aim (G1: latch at stow start)
        aim = tuple(turret_state(beat('S3'))['aim']); ok = True
    else:
        aim, ok = (0.0, 0.0), True
    return {'phase': t['phase'], 'stowS': t['S'], 'aim': list(aim), 'withinPrototypeLimits': ok}


def corners(b):
    tp = target_pose(b); s = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * GP007_HALF
    return np.array(tp['positionUe']) + s @ tp['R'].T


def dist_cm(cam, p):
    return float(np.linalg.norm(np.asarray(p, float) - cam['eyeUe']))
