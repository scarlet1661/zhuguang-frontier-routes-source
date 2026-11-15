# ART-SHIP-C03 MAIN523 backup (Claude): read-only C03 cold-chain pump repair robot state -> action entry map. No animation, no rule change,
# no new image. Sources (contract SHAs checked): WayfarerEngineer.cpp (job phases, Target(), PlayerTakeover), WayfarerRepair.cpp (Station / Duration /
# TakesOver - read for the action -> station table), WayfarerEngineerPawn.cpp (Advance: drive-damage branch with the BenchMotion arm vs the cold-chain
# branch with walk + CanWork + face-the-screen), WayfarerVesselBinding.cpp (ServiceStation, VesselStations), WayfarerBenchKeys.inl (tips), bindings
# services.pump + terminal_pump, P16 Cooling_B render mesh. Exact point-triangle / ray-triangle on the render mesh. Usage: python p25_pump_map.py <out json>
import sys, os, json, math, re, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); PRIV = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-lighting-main523.json'), encoding='utf-8'))
SRC = {}
for s in CT['sources']:
    if s['path'].endswith(('.cpp', '.inl')) or s['path'].endswith(os.path.join('Content', 'Vessels', 'C03', 'bindings.json')): SRC[os.path.relpath(s['path'], GAME).replace(os.sep, '/')] = {'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']}
REPAIR = os.path.join(PRIV, 'WayfarerRepair.cpp'); SRC[os.path.relpath(REPAIR, GAME).replace(os.sep, '/')] = {'sha256': sha(REPAIR), 'note': 'not in the contract list; read for the action -> station table'}
def line_of(fn, pat):
    for i, l in enumerate(open(os.path.join(PRIV, fn), encoding='utf-8'), 1):
        if pat in l: return i
    return None
BIND = os.path.join(LAB, 'Content', 'Vessels', 'C03', 'bindings.json'); B = json.load(open(BIND, encoding='utf-8')); P = B['services']['pump']
def find_key(o, path=''):
    if isinstance(o, dict):
        if o.get('key') == 'terminal_pump': return o, path
        for k, v in o.items():
            r = find_key(v, path + '/' + k)
            if r: return r
    elif isinstance(o, list):
        for i, v in enumerate(o):
            r = find_key(v, path + '[%d]' % i)
            if r: return r
    return None
TERM, TERM_PATH = find_key(B)
feet, contact, yaw = np.array(P['feet'], float), np.array(P['contact'], float), float(P['yaw']); panel = np.array(TERM['position'], float)
assert P['feet'] == CT['backup']['station']['feet'] and P['contact'] == CT['backup']['station']['contact'] and P['yaw'] == CT['backup']['station']['yaw']
inl = open(os.path.join(PRIV, 'WayfarerBenchKeys.inl'), encoding='utf-8').read(); vec = lambda n: np.array([float(x) for x in re.search(r'%s\(([^)]*)\)' % n, inl).group(1).split(',')])
TR, TE = vec('TipRest'), vec('TipExtended')
def Rz(deg): c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
eye = feet + [0, 0, 150]; faceYaw = math.degrees(math.atan2(panel[1] - feet[1], panel[0] - feet[0]))
tipE90, tipE_face = feet + Rz(yaw) @ TE, feet + Rz(faceYaw) @ TE; tipR90 = feet + Rz(yaw) @ TR
def tris(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    T, F = [], []
    for f, (a, b) in enumerate(zip(starts, ends)):
        cc = corner[a:b + 1]
        for k in range(1, len(cc) - 1): T.append(V[[cc[0], cc[k], cc[k + 1]]]); F.append(f)
    return np.array(T), np.array(F)
COOL = os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', 'SM_C03_Cooling_B.fbx'); T, F = tris(COOL)
def pt_tri(p, t):
    a, b, c = t; ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return a
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: return a + d1 / (d1 - d3) * ab
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: return a + d2 / (d2 - d6) * ac
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: return b + (d4 - d3) / ((d4 - d3) + (d5 - d6)) * (c - b)
    den = 1 / (va + vb + vc); return a + ab * vb * den + ac * vc * den
def nearest(p):                                                                       # exhaustive over every Cooling_B triangle (complete, not a nearest-k shortcut)
    best = (1e9, None, None)
    for i, t in enumerate(T):
        q = pt_tri(p, t); d = float(np.linalg.norm(p - q))
        if d < best[0]: best = (d, i, q)
    n = -np.cross(T[best[1]][1] - T[best[1]][0], T[best[1]][2] - T[best[1]][0]); n /= np.linalg.norm(n)
    return {'distanceCm': round(best[0], 4), 'point': np.round(best[2], 3).tolist(), 'polygon': int(F[best[1]]), 'outwardNormal': np.round(n, 4).tolist()}
def ray(o, d, maxd=1e9):
    best = None
    for i, t in enumerate(T):
        e1, e2 = t[1] - t[0], t[2] - t[0]; h = np.cross(d, e2); a = e1 @ h
        if abs(a) < 1e-12: continue
        f = 1 / a; sv = o - t[0]; u = f * (sv @ h)
        if u < -1e-9 or u > 1 + 1e-9: continue
        q = np.cross(sv, e1); v = f * (d @ q)
        if v < -1e-9 or u + v > 1 + 1e-9: continue
        tt = f * (e2 @ q)
        if 1e-9 < tt <= maxd and (best is None or tt < best[0]): best = (tt, i)
    return None if best is None else {'distanceCm': round(best[0], 4), 'point': np.round(o + best[0] * d, 3).tolist(), 'polygon': int(F[best[1]])}
ax90 = Rz(yaw) @ np.array([1.0, 0, 0]); axF = Rz(faceYaw) @ np.array([1.0, 0, 0])
tr0 = feet + [0, 0, 124.0]; seg = contact - tr0; Lseg = float(np.linalg.norm(seg)); hitTrace = ray(tr0, seg / Lseg, Lseg)
EP = 'WayfarerEngineerPawn.cpp'; EN = 'WayfarerEngineer.cpp'; RP = 'WayfarerRepair.cpp'
ln = lambda fn, pat: '%s:%s' % (fn, line_of(fn, pat))
STATES = [
 {'state': 'walk to the pump (phase travelling)', 'entry': ln(EN, 'if(Wait.IsEmpty()&&(!A.AtStation||A.Station!=Station(Next)))Wait=TEXT("travelling")'), 'drive': ln(EP, 'Target=WFEngineer::Target(G.Session.Data());YieldToPlayer(Dt);'),
  'motion': 'walk only: WorkGoal(Target) -> StationPoints()["pump"] = services.pump feet (VesselStations), RequestWalk / AdvanceWalk; the arm is not driven', 'class': 'existing: move'},
 {'state': 'wait for authorisation / materials (permission, budget, funds, materials)', 'entry': ln(EN, 'if(!B(C,"parts"))Wait=TEXT("permission");'), 'drive': ln(EP, 'Attendance={Target,CanWork(),Blocked||Yielding};'),
  'motion': 'the pawn still walks to Station(Next) and stands there (Target does not depend on the wait); it faces the terminal when CanWork(); no arm', 'class': 'existing: move / stand only'},
 {'state': 'actual repair at the pump (phase working, action replace, 4 s)', 'entry': ln(EN, 'Set(J,"phase","working");'), 'drive': ln(EP, 'if(Attendance.AtStation){FVector Panel;Runtime->Cabin->ScreenPoint(Target,Panel);SetActorRotation'),
  'motion': 'stands at the feet point and turns to terminal_pump (yaw %.1f deg); WorkClock -> TickEngineer; Bench.AtBench is NOT called in this branch, so the arm stays at rest' % faceYaw, 'class': 'GAP: no arm drive'},
 {'state': 'diagnose / isolate / retest (pump event)', 'entry': ln(RP, 'FString Station(const FString& A)'), 'drive': ln(EP, 'Target=WFEngineer::Target(G.Session.Data());YieldToPlayer(Dt);'),
  'motion': 'these actions map to the engineering station, not the pump (WFRepair::Station); same walk + stand branch, no arm (the engineering arm only runs in the drive-damage branch)', 'class': 'GAP (engineering station, cold-chain branch): no arm drive'},
 {'state': 'fetch the spare core (action spare)', 'entry': ln(RP, 'FString Station(const FString& A)'), 'drive': '-', 'motion': 'equipment station, walk + stand, no arm', 'class': 'existing: move / stand only'},
 {'state': 'player takeover', 'entry': ln(EN, 'void PlayerTakeover('), 'drive': ln(EP, 'Target=WFEngineer::Target(G.Session.Data());YieldToPlayer(Dt);'),
  'motion': 'job held -> Target() empty -> walk to standby; nothing to retract in this branch', 'class': 'existing: move'},
 {'state': 'yield to a nearby player', 'entry': ln(EP, 'void AWayfarerEngineerPawn::YieldToPlayer'), 'drive': ln(EP, 'void AWayfarerEngineerPawn::YieldToPlayer'), 'motion': 'escape step away from the player; no attendance while yielding', 'class': 'existing: move'},
 {'state': 'reference: drive damage at engineering', 'entry': ln(EP, 'if(WFDriveDamage::CrewAssigned(G.Session.Data())){'), 'drive': ln(EP, 'if(Ready&&RobotBody)Bench.AtBench(Dt,Authorized);'),
  'motion': 'AdvanceToDriveConsole -> AdvanceAtService(services.engineering): turn to the service yaw, readiness trace, Bench.AtBench(authorised) extends the arm; Bench.Release on takeover / player near / return', 'class': 'existing: arm'}]
doc = {'schema': 'c03-main523-pump-work-entry-map/1', 'task': 'MAIN523 backup: read-only C03 cold-chain pump repair robot state -> action entry map', 'author': 'Claude', 'sources': SRC,
       'station': {'servicesPump': P, 'terminalPump': TERM, 'terminalPumpJsonPath': TERM_PATH, 'from': 'bindings.json (sha %s)' % sha(BIND)},
       'actionToStation': {'diagnose': 'engineering', 'isolate': 'engineering', 'restart_fan': 'engineering', 'spare': 'equipment', 'replace': 'pump', 'retest': 'engineering', 'durationsS': {'replace': 4, 'spare': 1, 'diagnose / isolate / retest / restart_fan': 2}, 'source': ln(RP, 'FString Station(const FString& A)')},
       'states': STATES,
       'geometry': {'eyeToTerminalCm': round(float(np.linalg.norm(panel - eye)), 2), 'canWorkLimitCm': 150, 'faceYawAtStationDeg': round(faceYaw, 2), 'servicesYawDeg': yaw,
                    'tipsShipCm (flat-solve assumption)': {'restAtServicesYaw': np.round(tipR90, 3).tolist(), 'extendedAtServicesYaw': np.round(tipE90, 3).tolist(), 'extendedAtFaceYaw': np.round(tipE_face, 3).tolist()},
                    'extendedTipToContactCm': {'atServicesYaw': round(float(np.linalg.norm(tipE90 - contact)), 3), 'atFaceYaw (what the current branch would show)': round(float(np.linalg.norm(tipE_face - contact)), 3)},
                    'coolingB': {'mesh': 'candidate-p16-coldchain-detail/fbx/SM_C03_Cooling_B.fbx', 'sha256': sha(COOL), 'nearestToContact': nearest(contact), 'nearestToExtendedTipAtServicesYaw': nearest(tipE90), 'alongToolFromExtendedTip': ray(tipE90, ax90), 'alongToolAtFaceYaw': ray(tipE_face, axF)},
                    'readinessTrace': {'from': np.round(tr0, 3).tolist(), 'to': contact.tolist(), 'lengthCm': round(Lseg, 2), 'firstRenderMeshHit': hitTrace}},
       'gap': 'Cold-chain pump work never drives the arm: the cold-chain branch of AWayfarerEngineerPawn::Advance walks, stands and faces terminal_pump; Bench.AtBench / Release run only inside AdvanceAtService, which only the drive-damage branch calls. services.pump contact / yaw are loaded (VesselStations keeps only the feet) but unused for the arm.',
       'minimalInterface': {'reuse': 'AWayfarerEngineerPawn::AdvanceAtService(Dt, ServiceBerth, ProbeContact, ServiceYaw, Returning, Authorized) and FBenchMotion, unchanged',
                            'proposal': 'in the cold-chain branch, while the job phase is "working" and Target has a services row (pump, and engineering for diagnose / isolate / retest), call AdvanceAtService with ServiceStation(Target) instead of the plain stand-and-face step; on any other phase, takeover, yield or job end call it with Returning=true so Bench.Release retracts before walking. Attendance / CanWork / WorkClock / TickEngineer stay exactly as they are, so job timing, rules and saves do not change.',
                            'contactMapping': 'services.pump feet (-850, 226.8, -30), contact (-871.2, 277.0, 93.45), yaw 90 - the engineering pose shifted 520 cm aft; extended tip 0.348 cm from the contact under the flat-solve assumption, Cooling_B face values below',
                            'notDone': 'no code, animation, skeleton, curve, path, timing or rule edit here; the engineering contact table is not re-delivered'},
       'staticLimits': ['ship-space tips assume a flat ground solve at the berth (no pitch / roll)', 'the readiness trace runs on the Pawn collision channel in the game; only the P16 render mesh is tested here', 'yaw: the current branch faces terminal_pump (%.1f deg); the arm pose is authored for the services yaw (90 deg)' % faceYaw],
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(doc, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PUMP_MAP', json.dumps(doc['geometry'], ensure_ascii=False)[:1500]); print([ (s['state'], s['entry'], s['drive'], s['class']) for s in STATES])
