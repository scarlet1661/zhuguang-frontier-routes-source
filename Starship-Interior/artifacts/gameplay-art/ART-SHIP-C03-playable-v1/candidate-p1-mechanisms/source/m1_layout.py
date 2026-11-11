# ART-SHIP-C03 mechanisms increment candidate-p1 (Claude, MAIN452): the single definition of this increment. Pure Python, no Blender.
#   1  landing gear stowage: every leg becomes outer tube + telescoping inner section + level pad, plus two simple belly doors over a necessary
#      opening inside the concept bay. Deployed contact points and pad sizes are those of the frozen staging-p0; nothing of the hull outline,
#      the deck or the bay boundary moves. The whole retraction is sampled, not only its ends.
#   2  cargo lift transitions: three stowable ramp flaps (two on the carriage for the deck, one on the platform for the ground).
#   3  backup data: headroom map of the flight deck for the seat ingress note.
# Geometry is designed in the concept frame (metres, X starboard, Y forward, Z up; c03_hull.py read only) and converted once to UE cm.
# Usage: python m1_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
P0 = os.path.join(SHIP, 'staging-p0'); P0SHA = '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6'; assert sha(os.path.join(P0, 'SHA256SUMS.txt')) == P0SHA
for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(P0, f.replace('/', os.sep))) == h, f
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-mechanisms-main452.json'); CT = jl(CONP); assert CT['package']['sha256sums'] == P0SHA and CT['lift']['roverWheelRadiusCm'] == 8.5 and CT['lift']['maxRampDegrees'] == 10 and CT['lift']['maxDiscontinuityCm'] == 1
CON = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'ship-concepts', 'snowowl-c03-v2'); sys.dont_write_bytecode = True; sys.path.insert(0, CON); import c03_hull as H
L0 = jl(os.path.join(P0, 'data', 'layout.json')); DECK, GROUND, FLIGHT = -0.30, -2.60, 1.00; DECK_UNDER = DECK - 0.10; DOOR_T = 0.03; UE = lambda p: [round(100 * p[1], 3), round(100 * p[0], 3), round(100 * p[2], 3)]
assert (L0['levels']['deckZ'], L0['levels']['groundZ'], L0['levels']['flightDeckZ']) == (-30.0, -260.0, 100.0)
def belly(x, y):
    s = H.section(y); kz, (wb, zb), (ws, zl) = s[0][1], s[1], s[2]; ax = abs(x); return kz + (zb - kz) * ax / wb if ax <= wb else zb + (zl - zb) * (ax - wb) / (ws - wb) if ax <= ws else zl
# ------------------------------------------------------------------ small vector kit
add = lambda a, b: (a[0] + b[0], a[1] + b[1], a[2] + b[2]); sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); mul = lambda a, k: (a[0] * k, a[1] * k, a[2] * k); dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); norm = lambda a: math.sqrt(dot(a, a)); unit = lambda a: mul(a, 1 / norm(a))
def rot(p, o, n, ang):                                                        # Rodrigues: p about the axis through o along unit n by ang (radians, right-handed in the concept frame)
    v = sub(p, o); c, s = math.cos(ang), math.sin(ang); return add(o, add(add(mul(v, c), mul(cross(n, v), s)), mul(n, dot(n, v) * (1 - c))))
PIECES = []
def piece(file, name, V, F, smooth=()):
    V = [tuple(float(c) for c in v) for v in V]; c = [sum(v[i] for v in V) / len(V) for i in range(3)]; out = []
    for f in F:
        n = cross(sub(V[f[1]], V[f[0]]), sub(V[f[2]], V[f[0]])); m = [sum(V[i][k] for i in f) / len(f) for k in range(3)]; out.append(list(f) if dot(n, sub(m, c)) >= 0 else list(reversed(f)))
    PIECES.append({'file': file, 'name': name, 'V': V, 'F': out, 'smooth': sorted(set(smooth))})
def box(file, name, x0, x1, y0, y1, z0, z1): V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; piece(file, name, V, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
def tube(file, name, a, b, r, n=12, rings=1):
    d = unit(sub(b, a)); u = unit(cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))); v = cross(d, u); V = []
    for k in range(rings + 1):
        c = add(a, mul(sub(b, a), k / rings)); V += [add(c, add(mul(u, r * math.cos(2 * math.pi * (i + .5) / n)), mul(v, r * math.sin(2 * math.pi * (i + .5) / n)))) for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(rings) for i in range(n)]; piece(file, name, V, F + [tuple(range(n)), tuple(range(rings * n, (rings + 1) * n))], smooth=range(rings * n))
def hexa(file, name, a, b): piece(file, name, list(a) + list(b), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
# ================================================================== 1. landing gear
G0 = {g['id']: g for g in L0['layout']['gears']}
SPEC = {'gear_nose': {'file': 'SM_C03_Gear_Nose', 'bay': (-0.70, 0.70, 3.00, 5.00), 'H': (0.0, 3.20, -0.615), 'Js': (0.0, 4.43, -0.615), 'r': 0.15, 'rr': 0.10, 'lug': 0.15, 'yoke': 0.0},
        'gear_main_right': {'file': 'SM_C03_Gear_MainRight', 'bay': (2.60, 4.20, -14.00, -11.60), 'H': (3.00, -13.84, -0.625), 'Js': (3.30, -12.28, -0.47), 'r': 0.12, 'rr': 0.085, 'lug': 0.0, 'yoke': 0.65}}
m = SPEC['gear_main_right']; SPEC['gear_main_left'] = {**m, 'file': 'SM_C03_Gear_MainLeft', 'bay': (-m['bay'][1], -m['bay'][0], m['bay'][2], m['bay'][3]), 'H': (-m['H'][0], m['H'][1], m['H'][2]), 'Js': (-m['Js'][0], m['Js'][1], m['Js'][2])}
TA, TB, TC = 0.30, 0.85, 1.0                                                  # telescope retracts on 0..TA, the leg swings on TA..TB, the doors close on TB..1
clamp = lambda v: max(0.0, min(1.0, v)); GEAR = {}
for gid, S in SPEC.items():
    g0 = G0[gid]; cx, cy = g0['padCentreGround'][1] / 100, g0['padCentreGround'][0] / 100; pr, pt = g0['padRadius'], g0['padThickness']; Hh, Js = S['H'], S['Js']; Jd = (cx, cy, GROUND + pt + S['lug'])
    d = unit(sub(Jd, Hh)); Ld = norm(sub(Jd, Hh)); Ls = norm(sub(Js, Hh)); stroke = Ld - Ls; ds = unit(sub(Js, Hh)); n = unit(cross(d, ds)); theta = math.acos(max(-1, min(1, dot(d, ds)))); f = S['file']
    Lo = Ls - S['yoke'] - 0.02; Li = stroke + 0.20                              # outer tube ends where the yoke (or the joint) begins when stowed; the inner section keeps 20 cm inside when extended
    tube(f + '_Outer', gid + '_outer', Hh, add(Hh, mul(d, Lo)), S['r'], 12, 8); rod_end = Ld - S['yoke']; tube(f + '_Inner', gid + '_inner_rod', add(Hh, mul(d, rod_end - Li)), add(Hh, mul(d, rod_end)), S['rr'], 10, 6)
    if S['yoke']:                                                              # flat yoke from the rod end to the pad centre: thin, so it lies above the level pad when stowed
        side = unit(cross(d, n)); w = .15; t0 = -0.0; t1 = 0.03; a = add(Hh, mul(d, rod_end)); b = Jd
        q = lambda c: [add(add(c, mul(n, -w)), mul(side, t0)), add(add(c, mul(n, w)), mul(side, t0)), add(add(c, mul(n, w)), mul(side, t1)), add(add(c, mul(n, -w)), mul(side, t1))]
        up = side if side[2] > 0 or abs(side[2]) < 1e-6 else mul(side, -1)
        hexa(f + '_Inner', gid + '_inner_yoke', q(a), q(b))
    ring = [(cx + pr * math.cos(2 * math.pi * (i + .5) / 16), cy + pr * math.sin(2 * math.pi * (i + .5) / 16)) for i in range(16)]
    piece(f + '_Pad', gid + '_pad', [(x, y, GROUND) for x, y in ring] + [(x, y, GROUND + pt) for x, y in ring], [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)] + [tuple(range(16)), tuple(range(16, 32))], smooth=range(16))
    if S['lug']: tube(f + '_Pad', gid + '_pad_lug', (cx, cy, GROUND + pt - .01), (cx, cy, GROUND + pt + S['lug']), 0.08, 8, 1)
    GEAR[gid] = {'spec': S, 'H': Hh, 'Jd': Jd, 'Js': Js, 'd': d, 'n': n, 'theta': theta, 'Ld': Ld, 'Ls': Ls, 'stroke': stroke, 'Lo': Lo, 'Li': Li, 'pad': (cx, cy, pr, pt)}
def gear_xf(gid, part, t):
    g = GEAR[gid]; fa, gb = clamp(t / TA), clamp((t - TA) / (TB - TA)); ang = g['theta'] * gb; s = g['stroke'] * fa
    if part == 'Outer': return lambda p: rot(p, g['H'], g['n'], ang)
    if part == 'Inner': return lambda p: rot(sub(p, mul(g['d'], s)), g['H'], g['n'], ang)
    if part == 'Pad': j = rot(sub(g['Jd'], mul(g['d'], s)), g['H'], g['n'], ang); off = sub(j, g['Jd']); return lambda p: add(p, off)
# necessary belly opening: where the sampled leg crosses the skin, padded 3 cm, kept inside the concept bay; two door leaves cover it
def part_verts(file): return [v for p in PIECES if p['file'] == file for v in p['V']]
def dense(file):                                                              # extra points on the faces so thin parts cannot slip between samples
    out = []
    for p in PIECES:
        if p['file'] != file: continue
        out += p['V']
        for fc in p['F']:
            c = [sum(p['V'][i][k] for i in fc) / len(fc) for k in range(3)]; out.append(tuple(c)); out += [tuple((p['V'][i][k] + c[k]) / 2 for k in range(3)) for i in fc]
    return out
STEPS = 100
for gid, g in GEAR.items():
    f = g['spec']['file']; bx0, bx1, by0, by1 = g['spec']['bay']; cross_pts = []
    for part in ('Outer', 'Inner', 'Pad'):
        P = dense(f + '_' + part)
        for i in range(STEPS + 1):
            xf = gear_xf(gid, part, i / STEPS)
            for p in P:
                q = xf(p)
                bz = belly(q[0], q[1])
                if bz - 0.80 <= q[2] <= bz + 0.08: cross_pts.append(q)         # at the skin, and as far below it as an open door leaf hangs
    ox0 = max(bx0 + .02, min(q[0] for q in cross_pts) - .03); ox1 = min(bx1 - .02, max(q[0] for q in cross_pts) + .03); oy0 = max(by0 + .02, min(q[1] for q in cross_pts) - .03); oy1 = min(by1 - .02, max(q[1] for q in cross_pts) + .03)
    g['opening'] = (ox0, ox1, oy0, oy1); xm = (ox0 + ox1) / 2; NS = 8; ys = [oy0 + (oy1 - oy0) * k / NS for k in range(NS + 1)]
    for leaf, (xa, xb, hx) in (('A', (ox0, xm, ox0)), ('B', (xm, ox1, ox1))):
        xs = [xa, (xa + xb) / 2, xb]
        for a in range(NS):
            for b in range(2):
                c4 = [(xs[b], ys[a]), (xs[b + 1], ys[a]), (xs[b + 1], ys[a + 1]), (xs[b], ys[a + 1])]; hexa(f + '_Door' + leaf, '%s_door%s_%d_%d' % (gid, leaf, a, b), [(x, y, belly(x, y)) for x, y in c4], [(x, y, belly(x, y) + DOOR_T) for x, y in c4])
        h0 = (hx, oy0, belly(hx, oy0)); h1 = (hx, oy1, belly(hx, oy1)); ax = unit(sub(h1, h0)); free = ((xa + xb) / 2 if abs(hx - xa) < 1e-9 else (xa + xb) / 2, (oy0 + oy1) / 2); fp = (xb if abs(hx - xa) < 1e-9 else xa, free[1], belly(xb if abs(hx - xa) < 1e-9 else xa, free[1]))
        sgn = 1 if rot(fp, h0, ax, math.radians(90))[2] < fp[2] else -1; g['door' + leaf] = {'h0': h0, 'axis': ax, 'open': sgn * math.radians(90), 'width': xb - xa}
def door_xf(gid, leaf, t):
    dd = GEAR[gid]['door' + leaf]; ang = dd['open'] * (1 - clamp((t - TB) / (TC - TB))); return lambda p: rot(p, dd['h0'], dd['axis'], ang)
def any_xf(gid, part, t): return door_xf(gid, part[-1], t) if part.startswith('Door') else gear_xf(gid, part, t)
# sampled retraction: every dense point of every part at 101 positions against the hull skin, the bay, the deck, the open doors and the ground
SWEEP = {}
for gid, g in GEAR.items():
    f = g['spec']['file']; bx0, bx1, by0, by1 = g['spec']['bay']; ox0, ox1, oy0, oy1 = g['opening']; viol = []; minz = (9, None); stow = {'toSkinCm': 1e9, 'toDeckUndersideCm': 1e9, 'toBaySidesCm': 1e9}; per = []; lowest_after = {}
    for i in range(STEPS + 1):
        t = i / STEPS; zmin_t = 9; inside_top = -9
        for part in ('Outer', 'Inner', 'Pad'):
            xf = gear_xf(gid, part, t)
            for p in dense(f + '_' + part):
                q = xf(p); bz = belly(q[0], q[1]); zmin_t = min(zmin_t, q[2])
                if q[2] > bz + 1e-6:                                           # inside the hull: must be in the bay and under the deck
                    if not (bx0 - 1e-6 <= q[0] <= bx1 + 1e-6 and by0 - 1e-6 <= q[1] <= by1 + 1e-6): viol.append((round(t, 2), part, 'outside the bay', [round(c, 3) for c in q]))
                    if q[2] > DECK_UNDER + 1e-6: viol.append((round(t, 2), part, 'through the deck', [round(c, 3) for c in q]))
                    inside_top = max(inside_top, q[2])
                if abs(q[2] - bz) <= 0.04 and not (ox0 <= q[0] <= ox1 and oy0 <= q[1] <= oy1): viol.append((round(t, 2), part, 'through the skin beside the opening', [round(c, 3) for c in q]))
                if q[2] < bz and q[2] > bz - 0.75 and t < TB and not (ox0 + DOOR_T <= q[0] <= ox1 - DOOR_T): viol.append((round(t, 2), part, 'into an open door leaf', [round(c, 3) for c in q]))
                if q[2] < GROUND - 1e-6: viol.append((round(t, 2), part, 'below the ground', [round(c, 3) for c in q]))
                if i == STEPS: stow['toSkinCm'] = min(stow['toSkinCm'], 100 * (q[2] - bz - DOOR_T)); stow['toDeckUndersideCm'] = min(stow['toDeckUndersideCm'], 100 * (DECK_UNDER - q[2])); stow['toBaySidesCm'] = min(stow['toBaySidesCm'], 100 * min(q[0] - bx0, bx1 - q[0], q[1] - by0, by1 - q[1]))
        dz = 9
        for leaf in 'AB':
            xf = door_xf(gid, leaf, t)
            for p in part_verts(f + '_Door' + leaf): dz = min(dz, xf(p)[2])
        per.append({'t': round(t, 2), 'lowestLegZCm': round(100 * zmin_t, 1), 'lowestDoorZCm': round(100 * dz, 1), 'aboveGroundCm': round(100 * (min(zmin_t, dz) - GROUND), 1)})
    SWEEP[gid] = {'violations': viol[:40], 'violationCount': len(viol), 'stowedMarginsCm': {k: round(v, 1) for k, v in stow.items()}, 'samples': per, 'lowestDuringSweepCm': round(min(s['lowestLegZCm'] for s in per), 1), 'lowestDoorCm': round(min(s['lowestDoorZCm'] for s in per), 1),
                  'groundClearanceByProgress': {str(k): next(s['aboveGroundCm'] for s in per if abs(s['t'] - k) < 1e-9) for k in (0.0, 0.1, 0.3, 0.5, 0.7, 0.85, 1.0)}}
# ================================================================== 2. cargo lift ramp flaps (concept metres)
LF = L0['layout']['lift']; px0, px1 = LF['stowedMin'][1] / 100, LF['stowedMax'][1] / 100; py0, py1 = LF['stowedMin'][0] / 100, LF['stowedMax'][0] / 100; TH = LF['platformThicknessCm'] / 100; RUN, TIP = 0.48, 0.008; top = DECK + TH; by_aft, by_fore = py0 - .16, py1 + .16
RAMP = {}
def wedge(file, name, hinge, along, width_axis, w0, w1):                      # cross-section in the plane (along, z): hinge at the top, high end 8 cm, tip 0.8 cm, drawn DEPLOYED then turned up 90 degrees for t = 0
    sec = [(0, 0), (0, -TH), (RUN, -TH), (RUN, -TH + TIP)]
    def P(s, z, w): p = [0, 0, 0]; p[2] = hinge[2] + z; p[0 if along[0] else 1] = hinge[0 if along[0] else 1] + (along[0] or along[1]) * s; p[0 if width_axis == 0 else 1] = w; return tuple(p)
    dep = [P(s, z, w0) for s, z in sec] + [P(s, z, w1) for s, z in sec]; h0 = P(0, 0, w0); ax = unit(sub(P(0, 0, w1), h0)); tipd = P(RUN, -TH, (w0 + w1) / 2)
    sgn = 1 if rot(tipd, h0, ax, math.radians(90))[2] > tipd[2] else -1; up = [rot(p, h0, ax, sgn * math.radians(90)) for p in dep]
    piece(file, name, up, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); RAMP[name] = {'file': file, 'h0': h0, 'axis': ax, 'down': -sgn * math.radians(90), 'deployed': dep}
wedge('SM_C03_CargoLift_RampFore', 'lift_ramp_fore', (0, by_fore, top), (0, 1), 0, px0, px1); wedge('SM_C03_CargoLift_RampAft', 'lift_ramp_aft', (0, by_aft, top), (0, -1), 0, px0, px1); wedge('SM_C03_CargoLift_RampGround', 'lift_ramp_ground', (px0, 0, top), (-1, 0), 1, py0, py1)
slope = math.degrees(math.atan((TH - TIP) / RUN))
# ================================================================== 3. hull with the three belly openings: the frozen hull pieces, only the dark underside clipped
def clip_poly(poly, axis, bound, keep_less):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; ia = (a[axis] < bound) == keep_less or abs(a[axis] - bound) < 1e-9; ib = (b[axis] < bound) == keep_less or abs(b[axis] - bound) < 1e-9
        if ia: out.append(a)
        if ia != ib and abs(b[axis] - a[axis]) > 1e-12: t = (bound - a[axis]) / (b[axis] - a[axis]); out.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(3)))
    return out
def minus_rect(poly, x0, x1, y0, y1):                                        # polygon (UE cm) minus the prism over a rectangle: up to four convex leftovers
    res = []; rest = poly
    for axis, bound, less in ((0, x0, True), (0, x1, False), (1, y0, True), (1, y1, False)):
        part = clip_poly(rest, axis, bound, less); rest = clip_poly(rest, axis, bound, not less)
        if len(part) >= 3: res.append(part)
        if len(rest) < 3: break
    return res
area = lambda P: sum(norm(cross(sub(P[i], P[0]), sub(P[i + 1], P[0]))) for i in range(1, len(P) - 1)) / 2
HULL = [p for p in L0['pieces'] if p['file'] == 'SM_C03_Hull']; OPEN_UE = {gid: (100 * g['opening'][2], 100 * g['opening'][3], 100 * g['opening'][0], 100 * g['opening'][1]) for gid, g in GEAR.items()}; cut_area = 0.0; HULL_OUT = []
for p in HULL:
    if p['name'] != 'hull_shell_dark': HULL_OUT.append({'name': p['name'], 'V': p['V'], 'F': p['F'], 'smooth': p['smooth'], 'loft': p['name'].startswith('hull_shell')}); continue
    V, F = [], []
    for fc in p['F']:
        polys = [[tuple(p['V'][i]) for i in fc]]
        for (x0, x1, y0, y1) in OPEN_UE.values():
            nxt = []
            for q in polys:
                if max(v[0] for v in q) <= x0 or min(v[0] for v in q) >= x1 or max(v[1] for v in q) <= y0 or min(v[1] for v in q) >= y1 or min(v[2] for v in q) > 0: nxt.append(q); continue
                a0 = area(q); parts = minus_rect(q, x0, x1, y0, y1); cut_area += a0 - sum(area(r) for r in parts); nxt += parts
            polys = nxt
        for q in polys:
            if area(q) < 1e-6: continue
            b = len(V); V += [[round(c, 4) for c in v] for v in q]; F.append(list(range(b, b + len(q))))
    HULL_OUT.append({'name': p['name'], 'V': V, 'F': F, 'smooth': [], 'loft': True})
open_area = sum((o[1] - o[0]) * (o[3] - o[2]) for o in OPEN_UE.values())
# ================================================================== 4. backup data: headroom over the flight deck (ceiling = hull roof less the liner allowance)
def roof_z(y, x):
    s = H.section(y)[6:10]; ax = abs(x)
    for (x0, z0), (x1, z1) in zip(s, s[1:]):
        if min(x0, x1) - 1e-9 <= ax <= max(x0, x1) + 1e-9 and abs(x1 - x0) > 1e-9: return z0 + (z1 - z0) * (ax - x0) / (x1 - x0)
    return None
HEAD = []
for xi in range(660, 931, 10):
    row = []
    for yi in range(-250, 251, 10):
        rz = roof_z(xi / 100, yi / 100); row.append(None if rz is None else round(100 * (rz - H.WALL * .6 - FLIGHT), 1))
    HEAD.append({'x': xi, 'headroomCm': row})
def stand_limit(y): xs = [r['x'] for r in HEAD if r['headroomCm'][(y + 250) // 10] is not None and r['headroomCm'][(y + 250) // 10] >= 178]; return max(xs) if xs else None
MK = jl(os.path.join(P0, 'data', 'markers.json'))['markers']; seat = L0['layout']['seat']
SEATNOTE = {'units': 'UE cm', 'flightDeckZ': 100, 'capsuleHeight': 178, 'seat': seat, 'ingress': {'standingPoint': [seat[0], -72.0, 100.0], 'side': 'port side of the seat; the seat back faces aft, so the seat is entered from the side', 'clearanceToSeatCm': 42.5, 'headroomThereCm': HEAD[(seat[0] - 660) // 10 if isinstance(seat[0], int) else int((seat[0] - 660) // 10)]['headroomCm'][(-70 + 250) // 10]},
            'standingZone': {'rule': 'headroom of at least 178 cm', 'forwardLimitAtCentreX': stand_limit(0), 'forwardLimitAtY60': stand_limit(60), 'forwardLimitAtY120': stand_limit(120), 'forwardLimitAtY180': stand_limit(180)},
            'lowZone': {'what': 'in front of the seat, toward the instrument planes at x 902, the roof comes down with the windscreen', 'headroomAtX': {str(x): next(r for r in HEAD if r['x'] == x)['headroomCm'][25] for x in (830, 860, 880, 900, 920)}, 'reading': 'seated use only: reaching the instruments is done from the seat, it is not a standing or walking route'},
            'seatedEye': MK['pilot_camera']['position'], 'markersReused': ['pilot_seat', 'pilot_camera', 'instrument_0', 'instrument_1', 'instrument_2'], 'geometryChanged': False}
# ================================================================== write (UE cm)
def conv(p): return {'file': p['file'], 'name': p['name'], 'V': [UE(v) for v in p['V']], 'F': p['F'], 'smooth': p['smooth']}
U3 = lambda p: [round(100 * p[1], 4), round(100 * p[0], 4), round(100 * p[2], 4)]; uv = lambda v: [round(v[1], 8), round(v[0], 8), round(v[2], 8)]
def mat_of(fn):                                                               # 4 x 4 row-major UE cm matrix of a concept-frame rigid map
    def f(pu): q = fn((pu[1] / 100, pu[0] / 100, pu[2] / 100)); return (100 * q[1], 100 * q[0], 100 * q[2])
    o = f((0, 0, 0)); ax = [sub(f(e), o) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]; return [[round(ax[0][i], 8), round(ax[1][i], 8), round(ax[2][i], 8), round(o[i], 5)] for i in range(3)] + [[0, 0, 0, 1]]
ident = lambda p: p; KEYS = [0.0, TA, 0.5, TB, 1.0]; GOUT = {}
for gid, g in GEAR.items():
    f = g['spec']['file']; s = g['spec']; parts = {}
    def loc_inner(t): st = g['stroke'] * clamp(t / TA); return lambda p: sub(p, mul(g['d'], st))
    def loc_pad(t): ang = g['theta'] * clamp((t - TA) / (TB - TA)); return lambda p: rot(p, g['Jd'], g['n'], -ang)
    parts[f + '_Outer'] = {'parent': 'ship', 'kind': 'rotate', 'localPivotUECm': U3(g['H']), 'axisUE': uv(g['n']), 'travel': {'angleDeg': round(math.degrees(g['theta']), 4), 'during': [TA, TB]}, 'localToParent': {'%.2f' % t: mat_of(gear_xf(gid, 'Outer', t)) for t in KEYS}}
    parts[f + '_Inner'] = {'parent': f + '_Outer', 'kind': 'slide along the leg axis toward the hinge', 'localPivotUECm': U3(g['Jd']), 'axisUE': uv(mul(g['d'], -1)), 'travel': {'strokeCm': round(100 * g['stroke'], 3), 'during': [0, TA]}, 'localToParent': {'%.2f' % t: mat_of(loc_inner(t)) for t in KEYS}}
    parts[f + '_Pad'] = {'parent': f + '_Inner', 'kind': 'swivel about the joint, opposite to the leg, so the pad stays level', 'localPivotUECm': U3(g['Jd']), 'axisUE': uv(g['n']), 'travel': {'angleDeg': round(-math.degrees(g['theta']), 4), 'during': [TA, TB]}, 'localToParent': {'%.2f' % t: mat_of(loc_pad(t)) for t in KEYS}}
    for leaf in 'AB': dd = g['door' + leaf]; parts[f + '_Door' + leaf] = {'parent': 'ship', 'kind': 'hinged belly door, drawn closed; open while the gear is down', 'localPivotUECm': U3(dd['h0']), 'axisUE': uv(dd['axis']), 'travel': {'openAngleDeg': round(math.degrees(dd['open']), 3), 'closesDuring': [TB, TC]}, 'localToParent': {'%.2f' % t: mat_of(door_xf(gid, leaf, t)) for t in KEYS}}
    ship = {p: {'%.2f' % t: mat_of(any_xf(gid, p.split('_')[-1], t)) for t in KEYS} for p in parts}
    bounds = {}
    for p in parts:
        P = part_verts(p); lo = [1e9] * 3; hi = [-1e9] * 3; kb = {}
        for i in range(STEPS + 1):
            xf = any_xf(gid, p.split('_')[-1], i / STEPS); Q = [UE(xf(v)) for v in P]; b = ([min(q[k] for q in Q) for k in range(3)], [max(q[k] for q in Q) for k in range(3)]); lo = [min(lo[k], b[0][k]) for k in range(3)]; hi = [max(hi[k], b[1][k]) for k in range(3)]
            if i in (0, 50, 100): kb[('deployed', 'middle', 'stowed')[i // 50]] = {'min': [round(c, 1) for c in b[0]], 'max': [round(c, 1) for c in b[1]]}
        bounds[p] = {**kb, 'swept': {'min': [round(c, 1) for c in lo], 'max': [round(c, 1) for c in hi]}}
    GOUT[gid] = {'id': gid, 'normalized': 't = 0 deployed (drawn), t = 1 stowed', 'stages': [{'t': [0, TA], 'what': 'the inner section telescopes into the outer tube'}, {'t': [TA, TB], 'what': 'the leg swings up into the bay; the pad swivels to stay level'}, {'t': [TB, TC], 'what': 'the two belly doors close'}],
                 'compose': 'shipSpace(part) = shipSpace(parent) x localToParent(part); for a part whose parent is the ship the two are the same. Matrices are 4 x 4 row-major, UE cm, translation in the last column, applied to ship-space points of the part as drawn (t = 0).',
                 'deployedContact': {'padCentreGroundUECm': G0[gid]['padCentreGround'], 'padRadiusCm': 100 * g['pad'][2], 'unchangedFromP0': True}, 'hingeUECm': U3(g['H']), 'jointDeployedUECm': U3(g['Jd']), 'jointStowedUECm': U3(g['Js']), 'legLengthCm': {'deployed': round(100 * g['Ld'], 2), 'stowed': round(100 * g['Ls'], 2), 'stroke': round(100 * g['stroke'], 2)},
                 'rakeFromVerticalDeg': round(math.degrees(math.acos(-g['d'][2])), 2), 'tubes': {'outerLengthCm': round(100 * g['Lo'], 1), 'outerRadiusCm': 100 * s['r'], 'innerLengthCm': round(100 * g['Li'], 1), 'innerRadiusCm': 100 * s['rr'], 'overlapWhenExtendedCm': 20.0, 'yokeCm': 100 * s['yoke'], 'lugCm': 100 * s['lug']},
                 'bayConceptUECm': {'x': [100 * s['bay'][2], 100 * s['bay'][3]], 'y': [100 * s['bay'][0], 100 * s['bay'][1]]}, 'openingUECm': {'x': [round(100 * g['opening'][2], 1), round(100 * g['opening'][3], 1)], 'y': [round(100 * g['opening'][0], 1), round(100 * g['opening'][1], 1)]}, 'doorLeafWidthCm': round(100 * g['doorA']['width'], 1),
                 'parts': parts, 'shipSpace': ship, 'bounds': bounds, 'sweep': SWEEP[gid]}
ROUT = {}
for name, r in RAMP.items():
    def rxf(t, r=r): return lambda p: rot(p, r['h0'], r['axis'], r['down'] * t)
    P = part_verts(r['file']); parent = 'SM_C03_CargoLift_Platform' if name.endswith('ground') else 'SM_C03_CargoLift_Carriage'
    def bb(t): Q = [UE(rxf(t)(v)) for v in P]; return {'min': [round(min(q[k] for q in Q), 2) for k in range(3)], 'max': [round(max(q[k] for q in Q), 2) for k in range(3)]}
    ROUT[name] = {'file': r['file'], 'parent': parent, 'parentNote': 'rides with its parent; the matrices below are local to the parent, written in ship space with the parent at its drawn position (lift t = 0)', 'kind': 'hinged flap', 'localPivotUECm': U3(r['h0']), 'axisUE': uv(r['axis']), 'travel': {'angleDeg': round(math.degrees(r['down']), 3)},
                  'normalized': 't = 0 stowed upright (drawn), t = 1 down on the floor', 'localToParent': {'%.2f' % t: mat_of(rxf(t)) for t in (0.0, 0.5, 1.0)}, 'bounds': {'stowed': bb(0), 'middle': bb(.5), 'down': bb(1)}, 'downWhen': 'lift t = 1 (platform on the ground)' if name.endswith('ground') else 'lift t = 0 (platform in the aisle)'}
D = {'task': 'ART-SHIP-C03 mechanisms increment candidate-p1 (MAIN452)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-mechanisms-main452.json', 'sha256': sha(CONP)}, 'previous': {'package': 'ART-SHIP-C03-playable-v1/staging-p0', 'sha256': P0SHA},
     'frame': L0['frame'], 'levels': L0['levels'], 'assumptions': {'deckSlabThicknessCm': 10, 'bellyDoorThicknessCm': 100 * DOOR_T, 'note': 'stowed margins are measured to the underside of the 10 cm greybox deck slab and to the inner face of a 3 cm door'},
     'pieces': [conv(p) for p in PIECES], 'hull': {'file': 'SM_C03_Hull', 'pieces': HULL_OUT, 'cutAreaCm2': round(cut_area, 1), 'openingsRectAreaCm2': round(open_area, 1), 'changed': 'only hull_shell_dark, clipped by the three openings; every other piece is the staging-p0 piece'},
     'gear': GOUT, 'liftRamps': {'runCm': 100 * RUN, 'riseCm': 100 * TH, 'tipCm': 100 * TIP, 'slopeDeg': round(slope, 3), 'jointStepCm': 0.0, 'roverWheelRadiusCm': 8.5, 'ramps': ROUT, 'platformClearCm': [LF['stowedMax'][0] - LF['stowedMin'][0], LF['stowedMax'][1] - LF['stowedMin'][1]]},
     'seatAndHeadroom': SEATNOTE, 'headroomMap': {'yFromTo': [-250, 250], 'stepCm': 10, 'rows': HEAD}, 'sampling': {'steps': STEPS, 'pointsPerPart': 'every vertex, every face centre and the midpoints between them', 'keys': KEYS}}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'm1.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('M1_LAYOUT pieces', len(PIECES), 'tris', sum(len(f) - 2 for p in PIECES for f in p['F']), '| hull cut area', round(cut_area), 'of rect', round(open_area), '| ramp slope', round(slope, 2))
for gid, g in GOUT.items(): print(' ', gid, 'leg', g['legLengthCm'], 'rake', g['rakeFromVerticalDeg'], 'opening', g['openingUECm'], '| stowed margins', g['sweep']['stowedMarginsCm'], '| violations', g['sweep']['violationCount'], g['sweep']['violations'][:3], '| lowest', g['sweep']['lowestDuringSweepCm'], 'door', g['sweep']['lowestDoorCm'])
print('  seat', json.dumps(SEATNOTE['standingZone']), json.dumps(SEATNOTE['lowZone']['headroomAtX']), SEATNOTE['ingress']['headroomThereCm'])
