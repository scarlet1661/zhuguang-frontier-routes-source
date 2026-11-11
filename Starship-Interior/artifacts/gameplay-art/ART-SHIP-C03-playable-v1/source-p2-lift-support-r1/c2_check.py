# ART-SHIP-C03 lift carriage repair candidate-p2-lift-support-r1 (Claude, MAIN456): checks from the exported FBX read raw, the data files, and
# two section drawings cut from the real triangles (PIL, CPU; no render).
# Usage: python c2_check.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True; import fbx_raw; from tri_kit import tri_of
ROOT, W = sys.argv[1:3]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1))
D = jl(os.path.join(W, 'c2.json')); BR = jl(os.path.join(W, 'build-report.json')); CT = jl(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-support-repair-main456.json')); EN = CT['envelope']; TOL = CT['tolerancesCm']
P0 = os.path.join(SHIP, 'staging-p0'); P2 = os.path.join(SHIP, 'candidate-p2-lift-support'); G0 = jl(os.path.join(P0, 'reports', 'geometry.json')); G2 = jl(os.path.join(P2, 'reports', 'geometry-p2.json')); RU = jl(os.path.join(P2, 'data', 'reuse.json')); S2 = jl(os.path.join(P2, 'data', 's2.json'))
res = {}; errors = []; notes = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False, default=str)[:600] if info is not None else ''))
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
# ---------------- A. the exported file
f = 'SM_C03_CargoLift_Carriage'; path = os.path.join(W, 'fbx', f + '.fbx'); M = fbx_raw.model_mesh(path, f); top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 5) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 5) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; sc = [round(v, 5) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
U = [(x, -y, z) for x, y, z in M['vertices']]; tris = sum(len(p) - 2 for p in M['polygons']); lo = [round(min(v[i] for v in U), 3) for i in range(3)]; hi = [round(max(v[i] for v in U), 3) for i in range(3)]
nrm = list(M['normals'].values())[0]; k = 0; worst = 1.0; vol = 0.0
for p in M['polygons']:
    a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)) or 1
    for _ in p: worst = min(worst, dot(nrm[k], (n[0] / l, n[1] / l, n[2] / l))); k += 1
    for i in range(1, len(p) - 1): vol += dot(M['vertices'][p[0]], cross(M['vertices'][p[i]], M['vertices'][p[i + 1]])) / 6
want_vol = D['beam']['volumeCm3']['new beam'] * 2 + 220 * 54 * 5.0
check('A %s: one model at the ship origin, unit scale 1, Lcl Rotation 0,0,180, no texture, two UV channels, flat normals with their faces' % f, len(fbx_raw.find(objs, 'Model')) == 1 and not fbx_raw.find(objs, 'Texture') and usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-3 and tr == [0, 0, 0] and sc == [1, 1, 1] and len(M['uvs']) == 2 and worst > 0.99, [usf, rot, tr, sc, worst])
check('A closed solids facing outward: signed volume of the file %.1f cm3 = two channel beams (%.1f each, was 24000 solid) + the bridge plate (59400)' % (vol, D['beam']['volumeCm3']['new beam']), abs(vol - want_vol) < 1.0, [vol, want_vol])
fk = lambda pts: tuple(sorted((round(x, 3), round(y, 3), round(z, 3)) for x, y, z in pts)); want = sorted(fk([p['V'][i] for i in fc]) for p in D['pieces'] for fc in p['F']); got = sorted(fk([U[i] for i in poly]) for poly in M['polygons'])
check('A the file is exactly the swept geometry: %d polygons, each a face of c2.json (corner positions equal to 0.001 cm)' % len(got), want == got, [len(want), len(got)])
check('A budget: one replacement mesh, %d triangles (limit %d; the frozen carriage has %d), slot %s as the original, no texture' % (tris, CT['budget']['trianglesMax'], G0['files'][f]['triangles'], M['materials']), tris == D['triangles'] <= CT['budget']['trianglesMax'] and M['materials'] == G0['files'][f]['slots'], [tris, M['materials']])
# ---------------- B. envelope and what is kept
b0 = G0['files'][f]['boundsUECm']; check('B outer envelope kept: file bounds X %.0f..%.0f, Y %.0f..%.0f as staging-p0; top Z %.0f unchanged; lowest Z %.0f is the frozen bridge plate' % (lo[0], hi[0], lo[1], hi[1], hi[2], lo[2]), lo[:2] == b0['min'][:2] and hi == b0['max'] and lo[2] == b0['min'][2], [lo, hi, b0])
beamv = [v for v in U if v[0] < -870.5 or v[0] > -649.5]; bl = [min(v[i] for v in beamv) for i in range(3)]; bh = [max(v[i] for v in beamv) for i in range(3)]; lx = [v[0] for v in beamv if v[0] < -760]; rx = [v[0] for v in beamv if v[0] > -760]
check('B beams: left X %.0f..%.0f, right X %.0f..%.0f, Y %.0f..%.0f (the contract envelope); underside trimmed from Z -30 to %.1f (allowed: %.1f or higher); top at -22' % (min(lx), max(lx), min(rx), max(rx), bl[1], bh[1], bl[2], EN['newBottomMin']),
      [min(lx), max(lx)] == EN['leftX'] and [min(rx), max(rx)] == EN['rightX'] and [bl[1], bh[1]] == EN['Y'] and bl[2] >= EN['newBottomMin'] and bh[2] == -22.0, [bl, bh])
old_bridge = next(p for p in jl(os.path.join(P0, 'data', 'layout.json'))['pieces'] if p['name'] == 'lift_bridge_plate'); check('B bridge plate: the frozen piece, vertex for vertex', D['pieces'][2]['V'] == old_bridge['V'] and D['pieces'][2]['F'] == old_bridge['F'])
# real openings: probe rays through the underside and through the inboard notches must not meet any triangle of the file
T = tri_of(U, M['polygons'])
def ray_hits(o, d, far):
    o = np.array(o, float); d = np.array(d, float); a, b, c = T[:, 0], T[:, 1], T[:, 2]; e1, e2 = b - a, c - a; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - a; u = (s * h).sum(1) * inv; q = np.cross(s, e1); v = (q * d).sum(1) * inv; t = (e2 * q).sum(1) * inv
    return int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < far)).sum())
XB = D['beam']['leftXBreaks']; probes = 0; blocked = 0
for mx in (lambda x: x, lambda x: -1520.0 - x):
    for x in np.linspace(XB[1] + 0.3, XB[2] - 0.3, 4):                           # underside: straight up from below, in the open part of the channel (arm layers and shoe lane)
        for y in np.linspace(-437, -243, 25): probes += 1; blocked += ray_hits((mx(x), y, -29.5), (0, 0, 1), 7.2)      # must reach the roof sheet only: stop short of it
    for nc in D['beam']['openings']['inboardNotches']:                           # notches: straight inboard through the inboard wall, below the notch top
        for y in np.linspace(nc['y'][0] + 0.3, nc['y'][1] - 0.3, 5):
            for z in (-28.3, -27.6, -26.9): probes += 1; blocked += ray_hits((mx(XB[4] - 0.2), y, z), (1 if mx(0) == 0 else -1, 0, 0), 2.0)
check('B real openings (E456-01): %d probe rays through the underside and through the six inboard notches meet no face of the file; nothing is hidden or left to collision settings' % probes, blocked == 0 and probes == 290, [probes, blocked])
w = D['beam']['wallsCm']; check('B walls kept: roof sheet %.2f cm, outboard wall %.2f, inboard wall %.2f, end blocks %.2f, hanger strip %.1f x %.2f' % (w['roofSheet'], w['outboardWall'], w['inboardWall'], w['endBlocks'], w['hangerStrip'][0], w['hangerStrip'][1]), min(w['roofSheet'], w['outboardWall'], w['inboardWall'], w['endBlocks']) > 0.1, w)
notes.append('the roof sheet is only %.2f cm thick: the frozen support reaches Z -22.3 (top slider shoe and top rail) and the top face must stay at Z -22, so %.2f cm of sheet and %.2f cm of clearance is all there is; a thicker roof needs the support lowered, which this repair may not do' % (w['roofSheet'], w['roofSheet'], 0.3 - w['roofSheet']))
notes.append('folded, the support hangs 0.2 cm below the trimmed underside (support lowest Z -28.7, beam walls end at -28.5); it stays inside the old envelope and 0.5 cm above the hull strip')
# ---------------- C. sweep
S = D['sweep']; N = S['newBeams']; O = S['frozenBeams']; moving = {k: v for k, v in N.items() if 'Support' in k and 'Mount' not in k}
check('C room for the whole support motion, %d positions, real triangles: no moving support part touches the new beams; smallest gap %.2f cm (target %.1f)' % (S['positions'], min(v['min'] for v in moving.values()), TOL['nonJointClearance']), len(moving) == 7 and all(v['hits'] == 0 and v['min'] >= TOL['nonJointClearance'] for v in moving.values()), moving)
check('C the only intersection is the listed fixed joint: hanger strip into SM_C03_CargoLift_SupportMount, at every position', N['beams vs SM_C03_CargoLift_SupportMount']['hits'] > 0 and D['allowedIntersections'] == ['SM_C03_CargoLift_Carriage hanger strip x SM_C03_CargoLift_SupportMount (fixed joint)'])
check('C sill (E456-02), 100 slide positions: new beams clear of the hull by %.2f cm and of the liner by %.2f cm, %.1f cm above the deck; platform gap still %.1f cm' % (N['beams vs SM_C03_Hull (slide)']['min'], N['beams vs SM_C03_Interior (r1) (slide)']['min'], N['beams vs SM_C03_Deck (slide)']['min'], N['beams vs SM_C03_CargoLift_Platform']['min']),
      all(N[k]['hits'] == 0 for k in N if 'slide' in k or 'Platform' in k) and N['beams vs SM_C03_Hull (slide)']['min'] >= 0.1 and N['beams vs SM_C03_Interior (r1) (slide)']['min'] >= 0.1 and N['beams vs SM_C03_CargoLift_Platform']['min'] == O['beams vs SM_C03_CargoLift_Platform']['min'])
hit_old = sorted(k.split('Support')[-1] for k, v in O.items() if 'Support' in k and v['hits']); check('C the same method reproduces both blockers on the frozen beams: pierced by %s; crossing the hull strip (t %s..%s) and the liner (t %s..%s)' % (', '.join(hit_old), O['beams vs SM_C03_Hull (slide)']['tFrom'], O['beams vs SM_C03_Hull (slide)']['tTo'], O['beams vs SM_C03_Interior (r1) (slide)']['tFrom'], O['beams vs SM_C03_Interior (r1) (slide)']['tTo']),
      {'Arm1A', 'Arm1B', 'Arm2A', 'Arm2B'} <= set(hit_old) and O['beams vs SM_C03_Hull (slide)']['hits'] > 0 and O['beams vs SM_C03_Interior (r1) (slide)']['hits'] > 0, hit_old)
check('C joints and formulas unchanged: support formulas equal the frozen key matrices to %.1e cm; largest joint mismatch %.1e cm (limit %.2f); tab and shoe gaps stay %.2f cm' % (S['kinematicsMaxMatrixErrorCm'], S['jointMaxMismatchCm'], TOL['jointMismatch'], S2['design']['tabToPlatformGapCm']), S['kinematicsMaxMatrixErrorCm'] < 1e-6 and S['jointMaxMismatchCm'] <= TOL['jointMismatch'] and S2['design']['tabToPlatformGapCm'] == TOL['existingVisualConnection'] == S2['design']['shoeToRailGapCm'])
# ---------------- section drawings from the real triangles
def font(n):
    for fn in ('msyh.ttc', 'simhei.ttf', 'arial.ttf'):
        try: return ImageFont.truetype('C:/Windows/Fonts/' + fn, n)
        except Exception: pass
    return ImageFont.load_default()
def cut(Tr, axis, val):                                                       # segments where the plane axis = val cuts the triangles
    out = []
    for t in Tr:
        pts = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if (a[axis] - val) * (b[axis] - val) < 0: pts.append(a + (b - a) * (val - a[axis]) / (b[axis] - a[axis]))
        if len(pts) == 2: out.append(pts)
    return out
SUPT = {fn: np.concatenate([tri_of(p['V'], p['F']) for p in S2['pieces'] if p['file'] == fn]) for fn in sorted(S2['parts'])}; OLDT = np.concatenate([tri_of(p['V'], p['F']) for p in jl(os.path.join(P0, 'data', 'layout.json'))['pieces'] if p['name'] == 'lift_beam_0'])
PLT = np.concatenate([tri_of(p['V'], p['F']) for p in jl(os.path.join(P0, 'data', 'layout.json'))['pieces'] if p['file'] == 'SM_C03_CargoLift_Platform']); os.makedirs(os.path.join(W, 'views'), exist_ok=True)
im = Image.new('RGB', (1600, 900), '#14232d'); dr = ImageDraw.Draw(im); dr.text((40, 24), 'SM_C03_CargoLift_Carriage 左边梁横剖（折叠姿态，cargo_lift t = 0）', font=font(30), fill='#e7eef0'); dr.text((40, 70), '由真实三角面切出的 CPU 剖面，非引擎画面。单位厘米，左为外侧，右为平台。', font=font(20), fill='#a7bec8')
for col, (yv, title) in enumerate(((-300.0, 'Y −300：普通截面'), (-340.0, 'Y −340：经过连接片缺口'))):
    sx = 42.0; ox = 70 + col * 780; pos = lambda p: (ox + (p[0] + 887.5) * sx, 190 + (-21.0 - p[2]) * sx); dr.text((ox, 130), title, font=font(24), fill='#dce5e9')
    for seg in cut(OLDT, 1, yv): dr.line([pos(seg[0]), pos(seg[1])], fill='#5d6f7b', width=2)
    for seg in cut(T, 1, yv): dr.line([pos(seg[0]), pos(seg[1])], fill='#f2f5f6', width=4)
    for seg in cut(PLT, 1, yv): dr.line([pos(seg[0]), pos(seg[1])], fill='#8fa3ae', width=3)
    for fn, tt in SUPT.items():
        for seg in cut(tt, 1, yv): dr.line([pos(seg[0]), pos(seg[1])], fill='#70d4d2' if fn.endswith(('Mount', 'Rail')) else '#ffbd70', width=3)
dr.text((40, 760), '白：新边梁（开口槽形，底到 Z −28.5）   灰细线：原实心边梁（底到 Z −30）   灰：平台', font=font(21), fill='#e2e8e9'); dr.text((40, 800), '青：上导轨（经吊条与边梁固定连接）和下导轨、连接片   橙：剪叉臂、销、滑块', font=font(21), fill='#e2e8e9')
dr.text((40, 840), '顶板只有 %.2f 厘米厚：冻结的支承最高到 Z −22.3，顶面 Z −22 不能动。' % w['roofSheet'], font=font(21), fill='#a7bec8'); im.save(os.path.join(W, 'views', 'section-1-across-folded.png'))
im = Image.new('RGB', (1600, 900), '#14232d'); dr = ImageDraw.Draw(im); dr.text((40, 24), '左边梁内侧壁纵剖（X −871.7）与支承下降', font=font(30), fill='#e7eef0'); dr.text((40, 70), '由真实三角面切出的 CPU 剖面，非引擎画面。上：全长，高度放大 6 倍。下：平台降到一半（t = 0.75）时沿 X −883 的剖面。', font=font(20), fill='#a7bec8')
pos = lambda p: (60 + (p[1] + 441.0) * 7.3, 170 + (-21.0 - p[2]) * 44.0)
for seg in cut(T, 0, -871.7): dr.line([pos(seg[0]), pos(seg[1])], fill='#f2f5f6', width=4)
for seg in cut(SUPT['SM_C03_CargoLift_SupportRail'], 0, -871.7): dr.line([pos(seg[0]), pos(seg[1])], fill='#70d4d2', width=3)
dr.text((60, 520), '内侧壁的三个缺口从底面向上开到 Z −26.75，连接片（青）随平台从缺口向下退出。', font=font(21), fill='#e2e8e9')
sys.path.insert(0, HERE);
def RXm(c, phi): Mx = np.eye(4); cs, sn = math.cos(phi), math.sin(phi); Mx[1, 1], Mx[1, 2], Mx[2, 1], Mx[2, 2] = cs, -sn, sn, cs; Mx[1, 3] = c[0] - cs * c[0] + sn * c[1]; Mx[2, 3] = c[1] - sn * c[0] - cs * c[1]; return Mx
pos = lambda p: (300 + (p[1] + 441.0) * 4.6, 560 + (-21.0 - p[2]) * 2.3)
for seg in cut(T, 0, -883.0): dr.line([pos(seg[0]), pos(seg[1])], fill='#f2f5f6', width=3)
for fn, tt in SUPT.items():
    Mx = np.array(S2['parts'][fn]['shipSpace']['0.750']); Mx = Mx.copy(); Mx[1, 3] += 260.0; q = tt @ Mx[:3, :3].T + Mx[:3, 3]        # shown in the carriage frame (the 260 cm slide taken out)
    for seg in cut(q, 0, -883.0): dr.line([pos(seg[0]), pos(seg[1])], fill='#ffbd70', width=3)
dr.text((60, 850), '橙：剪叉臂穿过敞开的底面向下展开；边梁只剩顶板和两端端块在这个剖面里。', font=font(21), fill='#e2e8e9'); im.save(os.path.join(W, 'views', 'section-2-along-notches-and-open.png'))
# ---------------- R. backup item: the existing robot work action at the two cooling cabinets (measured by r2_sweep.py on the frozen clip)
RS = jl(os.path.join(W, 'robot-sweep.json')); BK = CT['backup']; srcs = {os.path.basename(s['path']): s for s in BK['sources']}; LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); PRIV = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
inl = open(os.path.join(PRIV, 'WayfarerBenchKeys.inl'), encoding='utf-8').read(); tipx = [float(c) for c in inl.split('TipExtended(')[1].split(')')[0].split(',')]; RL = RS['robotLocal']; tip = RL['tipAtFullReach']['localUECm']
check('R sources read only and unchanged: WayfarerBenchKeys.inl, WayfarerRobotVisual.cpp, cooling-service.json, markers.json match the contract SHA; the frozen bench-work blend was opened read-only and not saved',
      all(sha(p) == srcs[os.path.basename(p)]['sha256'] for p in (os.path.join(PRIV, 'WayfarerBenchKeys.inl'), os.path.join(PRIV, 'WayfarerRobotVisual.cpp'), os.path.join(P0, 'data', 'cooling-service.json'), os.path.join(P0, 'data', 'markers.json'))) and RS['source']['saved'] is False and sha(os.path.join(os.path.dirname(SHIP), 'ART-GP-006-ROBOT-bench-work-v1', 'staging-p0', 'blend', 'RobotA_bench_work.blend')) == RS['source']['sha256'])
check('R the measured clip is the installed motion: its foremost tool point at full reach is %.2f cm ahead of the robot origin, the installed TipExtended is %.2f; the robot root does not move between settled and stowed (%d frames)' % (tip[0], tipx[0], RL['frameCount']), abs(tip[0] - tipx[0]) < 0.01 and RL['rootStaysAtOriginMaxCmOrRad'] < 1e-6 and RL['tipAtFullReach']['bone'] == 'arm_tool', [tip, tipx])
for sid, s in RS['sites'].items():
    mv = s['stand']['movedFromMarkerCm']; c = s['contact']; sw = s['sweep']
    check('R %s: stand %s, yaw 90 (facing the cabinet), moved %.1f / %.1f cm from %s (allowed 40); contact %s on the service panel, outward normal (0, -1, 0), %.0f cm above the deck, inside the panel; the probe stops %.2f cm short' % (sid, s['stand']['positionUECm'], mv[0], mv[1], s['marker'], c['pointUECm'], c['heightAboveDeckCm'], c['tipToSurfaceCm']),
          max(abs(mv[0]), abs(mv[1])) <= 40 and c['insidePanel'] and abs(c['tipToSurfaceCm'] - 0.2) < 0.01 and s['stand']['positionUECm'][2] == -30.0, [s['stand'], c])
    check('R %s: the whole existing motion (mast up, reach, hold with scan, retract, mast down), %d frames, LOD0 triangles: no overlap with the cabinet, its panel, the cold bays, bulkheads or liner; only the probe comes within 12 cm of anything (closest %.2f cm, the contact itself)' % (sid, RL['frameCount'], sw['closest'][0]['minCm']),
          sw['overlapTrianglePairs'] == 0 and all(r['robotPart'] == 'arm_tool' for r in sw['closest']) and abs(sw['closest'][0]['minCm'] - 0.2) < 0.01 and len(sw['piecesTested']) >= 6, sw['closest'][:3])
notes.append('robot backup: geometry only. The installed berth, yaw and contact are K-01 constants in WayfarerEngineerPawn.cpp (lines 300 to 302), not read from markers; the C-03 deck (Z -30) and these stands are outside the installed K-01 ground and route ranges. Binding the two sites is engineering work; no new action is needed')
jd({'schema': 'c03-robot-contact-sites/1', 'units': 'UE cm, ship space', 'scope': 'backup item of MAIN456: placements for the EXISTING work action at the two cooling cabinets; no new animation, no change to cabinets, skeleton or action', 'verdict': 'reusable unchanged at both cabinets',
    'action': {'installedKeys': 'WayfarerBenchKeys.inl (ArmKeys by Work, MastKeys by Observe)', 'frozenClip': RS['source'], 'requiredSurfaceAheadOfRobotOriginCm': RS['requiredSurfaceAheadCm'], 'installedTipExtendedLocalUECm': tipx, 'measuredForemostToolPointLocalUECm': tip, 'note': 'the two tip values are different witness points of the same probe; both are 50.0 cm ahead',
               'sweptBoundsRobotLocalUECm': RL['sweptBoundsLocalUECm'], 'forwardMostExceptToolCm': RL['forwardMostExceptToolCm'], 'forwardMostByPartCm': RL['forwardMostByPartCm'], 'frames': RL['frames'], 'events': RL['events']},
    'sites': RS['sites'], 'rule': 'stand = marker X unchanged, Y = panel front face - 50.2; robot forward = ship +Y, robot right = ship -X; contact = probe line on the panel',
    'forEngineering': ['berth, yaw and contact are K-01 constants in WayfarerEngineerPawn.cpp:300-302; they must come from the ship for C-03', 'the readiness trace starts 124 cm above the feet (WayfarerEngineerPawn.cpp:331); the C-03 contact is %.1f cm above the deck, so the same trace works' % RS['sites']['cooling_a']['contact']['heightAboveDeckCm'],
                       'deck Z -30 and stand Y 226.8 are outside the installed K-01 ground window and route grid (MAIN456 is making these ship-specific)', 'the contact point is a proposal on the greybox service panel; there is no modelled port or switch there', 'vertex distances were taken on every third frame, triangle overlaps on every frame'],
    'notChecked': ['driving to the stand and back', 'the takeover clip', 'a player or cargo in the aisle', 'native collision']}, os.path.join(W, 'data', 'robot-contact-sites.json'))
# ---------------- data files
GEO ={'fbx': 'fbx/%s.fbx' % f, 'sha256': sha(path), 'triangles': tris, 'slots': M['materials'], 'boundsUECm': {'min': lo, 'max': hi}}; whole = G2['wholeShipTriangles'] - G0['files'][f]['triangles'] + tris
reused = [r for r in RU['reusedByPath'] if not r['path'].endswith('/' + f + '.fbx')] + [{'path': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support/fbx/%s.fbx' % n, 'sha256': g['sha256'], 'triangles': g['triangles']} for n, g in sorted(G2['files'].items())]
for r in reused: assert sha(os.path.join(ROOT, r['path'].replace('/', os.sep))) == r['sha256'], r['path']
check('reuse table: %d unchanged files by path and SHA (the eight support meshes among them), one replaced; triangles add up to the whole ship %d (limit 25000)' % (len(reused), whole), len(reused) == 43 and sum(r.get('triangles', 0) for r in reused) + tris == whole <= 25000, [len(reused), whole])
jd({'schema': 'c03-reuse-p2r1/1', 'previous': D['previous'], 'replacedHere': [{'file': f, 'replaces': 'staging-p0/fbx/%s.fbx' % f, 'oldSha256': G0['files'][f]['sha256'], 'newSha256': GEO['sha256'], 'oldTriangles': G0['files'][f]['triangles'], 'newTriangles': tris}], 'reusedByPath': reused,
    'interfaceDataUnchanged': [{'path': 'candidate-p2-lift-support/data/lift-support.json', 'sha256': sha(os.path.join(P2, 'data', 'lift-support.json'))}, {'path': 'candidate-p2-lift-support/data/binding-and-states.json', 'sha256': sha(os.path.join(P2, 'data', 'binding-and-states.json')), 'note': "its 'hidden' wording for poses 1 to 4 no longer holds: with the channel open underneath the folded support can be seen from below"},
                               {'path': 'staging-p0/data/mechanisms.json', 'sha256': sha(os.path.join(P0, 'data', 'mechanisms.json'))}, {'path': 'candidate-p1-mechanisms/data/mechanisms-p1.json', 'sha256': sha(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'mechanisms-p1.json'))}]}, os.path.join(W, 'data', 'reuse.json'))
jd({'schema': 'c03-lift-carriage-p2r1/1', 'units': 'UE cm', 'beam': D['beam'], 'allowedIntersections': D['allowedIntersections'], 'parentAndMotion': 'unchanged: SM_C03_CargoLift_Carriage, parent hull, cargo_lift partTransforms of staging-p0', 'collisionNote': 'the staging-p0 collision proposal still describes the beams as solid boxes down to Z -30; engineering decides the new simple collision'}, os.path.join(W, 'data', 'carriage-p2r1.json'))
jd({'schema': 'c03-lift-carriage-sweep/1', 'units': 'UE cm', 'sweep': S, 'reading': 'hits are intersecting triangle pairs; min equal to the near limit means nothing came closer than that'}, os.path.join(W, 'reports', 'sweep-p2r1.json'))
jd({'files': {f: GEO}, 'wholeShipTriangles': whole, 'wholeShipTrianglesBefore': G2['wholeShipTriangles'], 'triangleLimit': 25000}, os.path.join(W, 'reports', 'geometry-p2r1.json'))
jd({'passed': sum(res.values()), 'total': len(res), 'checks': res, 'errors': errors, 'notes': notes}, os.path.join(W, 'reports', 'check-p2r1.json'))
print('C2_CHECK %d/%d | carriage tris %d | whole ship %d' % (sum(res.values()), len(res), tris, whole))
for e_ in errors: print('  ', e_)
for n in notes: print('   note:', n)
