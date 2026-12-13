# ZG-K01-FIRSTHAUL-UPLINK-10: measured checks of relay_work.inl.  Run:  python -B -X utf8 uplink_check.py
# Writes ../check_results.json and exits 1 on any failure. Author-side geometry only (no engine, no client).
import copy, glob, json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import uplink_kit as K
import uplink_build as B
import uplink_cxx as CX
import uplink_survey as SV

EPS = 1.0                                             # contact tolerance, cm
NAMES = CX.NAMES
FOCUS = '        const V3 focus=Centre+D*248.;'       # the line receiver_rims.inl used to be inserted before
X_LIMIT = 5000.                                       # nothing by the hangar beyond 50 m (order)
LEAD_IN_Y, LEAD_IN_X = 2770., 4920.                   # turning light bars of the fixture: leadIn BeamY, Start
POD = (K.MAST, 996., 5100., 6900.)                    # P1 MastPods_C0 inside the fan band: axis, largest radius (measured), z range
# P1 pieces a part may run into on purpose, beyond the seats of its own function
ALLOWED = {'MastPods_C0/pod_0': ('root manifold box', 'manifold cover', 'manifold mark', 'circuit valve', 'valve actuator'),
           'ServiceTrusses/truss_to_mast': ('hull plating', 'truss chord socket', 'deck line')}
DOORS = ('house door', 'annex door', 'gallery door', 'penthouse door', 'access door', 'core door', 'lean-to door', 'roof access door', 'end bay door')
OFF_WING = ('ring main', 'ring coupling', 'riser main', 'riser tee block', 'riser clamp', 'pump skid', 'skid service panel')


# ---------------------------------------------------------------- solids
def as_obb(s):
    if s[0] == 'obb':
        return s[1], s[2], s[3]
    a, b, r = s[1], s[2], s[3]; ax = K.nrm(b - a)
    u = K.nrm(np.cross(ax, K.Z) if abs(ax[2]) < .9 else np.cross(ax, K.X))
    return (a + b) / 2, np.array([u, np.cross(ax, u), ax]), np.array([r, r, np.linalg.norm(b - a) / 2])


def aabb(o):
    e = np.abs(o[1]).T @ o[2]; return o[0] - e, o[0] + e


def touch(a, b, eps=EPS):
    """separating-axis test of two boxes grown by eps/2 each"""
    t = b[0] - a[0]; axes = list(a[1]) + list(b[1])
    for i in range(3):
        for j in range(3):
            c = np.cross(a[1][i], b[1][j]); n = np.linalg.norm(c)
            if n > 1e-6:
                axes.append(c / n)
    for L in axes:
        ra = np.abs(a[1] @ L) @ a[2]; rb = np.abs(b[1] @ L) @ b[2]
        if abs(t @ L) > ra + rb + eps:
            return False
    return True


def inside(p, o, grow=.6):
    return bool(np.all(np.abs(o[1] @ (p - o[0])) <= o[2] + grow))


def cabin_seats():
    P = K.V(4470.9473, 8033.0566, 1757.264); Span = K.V(.9180891, .35697466, .17228313)
    Out = K.V(.36239338, -.93202525, 0.); Top = K.V(-.16057222, -.06243426, .98504746)
    Foot, Base = K.V(2800, 5100, 0), K.V(3500, 8800, 0); Run = K.nrm(Base - Foot); Nw = np.cross(Run, K.Z); L = np.linalg.norm(Base - Foot)
    S = dict(K.module_p1())
    S['trunk face (depth 489 of the fixture skin)'] = ('obb', P + Out * 289., np.array([Span, Top, Out]), np.array([1492.5, 495.5, 200.]))
    S['transfer building wall (depth 0 of the fixture skin)'] = ('obb', Foot + Run * L / 2 + K.Z * 1495. - Nw * 100., np.array([Run, K.Z, Nw]), np.array([L / 2, 501., 100.]))
    return S


def name(it):
    return '%s (%s%s)' % (it['tag'], it['group'].split(':')[0], '' if it.get('blade', -1) < 0 else ', wing %d' % it['blade'])


def graph(fn, base):
    """-> (floating tags, exposed open ends) of one function against its base solids"""
    S = [as_obb(it['solid']) for it in fn.items] + [as_obb(s) for s in base.values()]; n = len(fn.items)
    lo = np.array([aabb(o)[0] for o in S]) - EPS; hi = np.array([aabb(o)[1] for o in S]) + EPS
    near = [np.nonzero(np.all((lo <= hi[i]) & (hi >= lo[i]), axis=1))[0] for i in range(len(S))]
    adj = [[j for j in near[i] if j != i and touch(S[i], S[j])] for i in range(len(S))]
    seen = set(range(n, len(S))); todo = list(seen)
    while todo:
        for j in adj[todo.pop()]:
            if j not in seen:
                seen.add(j); todo.append(j)
    floating = [name(fn.items[i]) for i in range(n) if i not in seen]
    exposed = []
    for i, it in enumerate(fn.items):
        if it['tag'] in B.SHELL or not (it['kind'] == 'pipe' or (it['kind'] == 'bar' and it['row'][4])):
            continue
        c, A, h = S[i]                                 # centre and four points near the rim of each open end
        if it['kind'] == 'pipe':
            a, b, ra, rb = it['row'][:4]; ends = ((a, ra), (b, rb))
        else:
            ends = ((c - A[2] * h[2], None), (c + A[2] * h[2], None))
        for e, r in ends:
            q0, q1 = (h[0], h[1]) if r is None else (r, r)
            for p in [e] + [e + A[0] * q0 * .7 * q + A[1] * q1 * .7 * w for q in (-1, 1) for w in (-1, 1)]:
                if not any(inside(p, S[j]) for j in near[i] if j != i):
                    exposed.append('%s at %s' % (name(it), np.round(p, 1).tolist())); break
    return floating, exposed


# ---------------------------------------------------------------- flush faces (z-fighting)
def flush(items, base):
    S = [(it['tag'], as_obb(it['solid']), it) for it in items if it['kind'] != 'pipe'] + [(k, as_obb(s), None) for k, s in base.items() if s[0] == 'obb']
    box = []
    for t, o, it in S:
        if np.allclose(np.sort(np.abs(o[1]), axis=1)[:, :2], 0, atol=1e-6):
            l, h = aabb(o); gone = set()               # faces a part does not have: the back of a plate, the open ends of a sleeve
            if it is not None and (it['kind'] == 'pad' or it['row'][4]):
                n = o[1][2] * (1 if it['kind'] != 'pad' or it['row'][4][5] > it['row'][4][4] else -1); k = int(np.argmax(np.abs(n)))
                gone = {(k, n[k] < 0)} if it['kind'] == 'pad' else {(k, False), (k, True)}
            box.append((t, l, h, it is not None, gone))
    if not box:
        return []
    lo = np.array([b[1] for b in box]); hi = np.array([b[2] for b in box]); bad = []
    for i in range(len(box)):
        for j in np.nonzero(np.all((lo <= hi[i] + .05) & (hi >= lo[i] - .05), axis=1))[0]:
            if j <= i or not (box[i][3] or box[j][3]):
                continue
            for k in range(3):
                o1, o2 = (k + 1) % 3, (k + 2) % 3
                w = (min(hi[i][o1], hi[j][o1]) - max(lo[i][o1], lo[j][o1])) * (min(hi[i][o2], hi[j][o2]) - max(lo[i][o2], lo[j][o2]))
                if min(hi[i][o1], hi[j][o1]) - max(lo[i][o1], lo[j][o1]) <= .5 or min(hi[i][o2], hi[j][o2]) - max(lo[i][o2], lo[j][o2]) <= .5 or w < 4.:
                    continue
                for top, face in ((False, lo), (True, hi)):
                    if abs(face[i][k] - face[j][k]) < .05 and (k, top) not in box[i][4] and (k, top) not in box[j][4]:
                        bad.append('%s | %s on %s=%.1f' % (box[i][0], box[j][0], 'xyz'[k], face[i][k]))
    return bad


def pad_flush(items):
    """two plates of one frame whose top faces lie in the same plane and overlap"""
    rows = {}; bad = []
    for it in items:
        if it['kind'] == 'pad' and abs(it['row'][4][8]) < 1e-9:
            P, U, Vv, flip, g, _ = it['row']
            rows.setdefault(tuple(np.round(np.concatenate([P, U, Vv]), 3)) + (flip,), []).append((it['tag'], g))
    for group in rows.values():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i][1], group[j][1]
                ox = min(a[0] + a[2] / 2, b[0] + b[2] / 2) - max(a[0] - a[2] / 2, b[0] - b[2] / 2)
                oy = min(a[1] + a[3] / 2, b[1] + b[3] / 2) - max(a[1] - a[3] / 2, b[1] - b[3] / 2)
                if ox > .5 and oy > .5 and abs(a[5] - b[5]) < .05:
                    bad.append('%s | %s top %.1f' % (group[i][0], group[j][0], a[5]))
    return bad


def one_blade(R, par):
    """the parts of one wing in the wing's own frame (where they are axis-aligned), with its P1 plate, rails and tip"""
    items = []
    for it in R.local:
        if it['par'] in (2, par):
            polys, solid = K.GEO[it['kind']](it['slot'], it['row']); items.append(dict(it, polys=polys, solid=solid))
    base = {'P1 blade': K.obb((3800, 0, 0), (3000, 2400, 25)), 'P1 rail top': K.obb((3800, 2400, 0), (2990, 40, 42)),
            'P1 rail bottom': K.obb((3800, -2400, 0), (2990, 40, 42)), 'P1 tip': K.obb((6780, 0, 0), (40, 2430, 38))}
    return items, base


# ---------------------------------------------------------------- the P1 originals (staging-p1 OBJ, read only)
def p1_points(step=45.):
    """piece/group -> points spread over its triangles (vertices and a grid no coarser than step), relay cm"""
    out = {}
    for path in sorted(glob.glob(os.path.join(SV.OBJ, 'SM_W02_Relay_*_LOD0.obj'))):
        piece = os.path.basename(path)[13:-9]; Vv = []; cur = None; F = {}
        for line in open(path, encoding='utf-8'):
            if line.startswith('v '):
                Vv.append([float(q) for q in line.split()[1:4]])
            elif line.startswith('g '):
                cur = line.split(None, 1)[1].strip()
            elif line.startswith('f ') and cur is not None:
                idx = [int(t.split('/')[0]) - 1 for t in line.split()[1:]]
                F.setdefault(cur, []).extend((idx[0], idx[k], idx[k + 1]) for k in range(1, len(idx) - 1))
        Vv = SV.ue(np.array(Vv))
        for g, f in F.items():
            T = Vv[np.array(f)]; pts = [T.reshape(-1, 3)]
            for t in T:
                n = int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])) // step) + 1
                if n > 1:
                    n = min(n, 160); i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); m = i + j <= n
                    a, b = i[m] / n, j[m] / n; pts.append(t[0] + np.outer(a, t[1] - t[0]) + np.outer(b, t[2] - t[0]))
            out['%s/%s' % (piece, g)] = np.concatenate(pts)
    return out


def solid_hits(it, P):
    """which of the points P lie inside the part (boxes exactly, cones and pipes as cylinders), 2 cm inside the surface"""
    s = it['solid']; c, A, h = as_obb(s); q = (P - c) @ A.T
    if s[0] == 'obb':
        return np.all(np.abs(q) <= h - 2., axis=1)
    return (np.hypot(q[:, 0], q[:, 1]) <= h[0] - 2.) & (np.abs(q[:, 2]) <= h[2] - 2.)


def foreign(fn, P1, seats):
    """-> ({piece/group: points inside a part}, {piece/group: [nearest distance cm, tag]} for pieces within 15 m)"""
    V_ = np.concatenate([p for it in fn.items for _, p in it['polys']]); lo, hi = V_.min(0), V_.max(0); hit = {}; near = {}
    tagv = [(it['tag'], np.concatenate([p for _, p in it['polys']])) for it in fn.items]
    for k, P in P1.items():
        if any(k.startswith(s) for s in seats):
            continue
        m = np.all((P >= lo - 1500.) & (P <= hi + 1500.), axis=1)
        if not m.any():
            continue
        Q = P[m]; n = 0; best = (1e9, ''); who = set()
        for it, (tag, pv) in zip(fn.items, tagv):
            l, h_ = pv.min(0), pv.max(0); mm = np.all((Q >= l - 1500.) & (Q <= h_ + 1500.), axis=1)
            if not mm.any():
                continue
            mi = np.all((Q >= l) & (Q <= h_), axis=1)
            if mi.any() and tag not in ALLOWED.get(k, ()):
                c = int(solid_hits(it, Q[mi]).sum()); n += c
                if c:
                    who.add(tag)
            Qs = Q[mm][::max(1, int(mm.sum()) // 600)]; d = float(np.sqrt(((Qs[:, None, :] - pv[None, ::max(1, len(pv) // 200), :]) ** 2).sum(-1)).min())
            if d < best[0]:
                best = (d, tag)
        if n:
            hit[k] = [n, sorted(who)]
        if best[0] < 1500.:
            near[k] = [round(best[0], 1), best[1]]
    return hit, near


def enclosed(P1):
    """smallest depth (cm) of the vertices of each P1 receiver inside the new shell that hides it"""
    out = {}
    Hc, Hh = B.HOUSE; P = P1['ApproachCrown/dish_2']; out['dish_2 in the alidade house'] = float((Hh - np.abs(P - Hc)).min())
    Dc, Dr, Dh = B.DRUM; P = P1['ApproachCrown/dish_1']; r = np.hypot(P[:, 0] - Dc[0], P[:, 1] - Dc[1])
    out['dish_1 in the transponder drum'] = float(min((Dr * math.cos(math.pi / 16) - r).min(), (P[:, 2] - Dc[2]).min(), (Dc[2] + Dh - P[:, 2]).min()))
    Rc, Rr, Rk = B.RADOME; P = P1['ApproachCrown/dish_0']; r = np.hypot(P[:, 0] - Rc[0], P[:, 1] - Rc[1]); zk = Rc[2] - math.sqrt(Rr * Rr - Rk * Rk)
    lim = np.where(P[:, 2] < zk, Rk, np.sqrt(np.maximum(Rr * Rr - (P[:, 2] - Rc[2]) ** 2, 0.))) * math.cos(math.pi / 16) * math.cos(math.radians(10.))
    out['dish_0 in the radome'] = float(min((lim - r).min(), (P[:, 2] - 4672.).min()))
    return {k: round(v, 1) for k, v in out.items()}


# ---------------------------------------------------------------- views
def raster(tris, lat, z, cell=10.):
    W, H = int((lat[1] - lat[0]) / cell), int((z[1] - z[0]) / cell); im = Image.new('1', (W, H), 0); d = ImageDraw.Draw(im)
    for t in tris:
        d.polygon([((p[1] - lat[0]) / cell, (z[1] - p[2]) / cell) for p in t], fill=1)
    return np.asarray(im)


def cover(tris, lat, z, cell=4.):
    return float(raster(tris, lat, z, cell).mean())


def skyline(tris):
    """head-on (from +X) outline of the gantry above the beam top: areas either side, the top edge every 2 m"""
    lat, z, cell = (-2700., 2700.), (4690., 7300.), 10.; m = raster(tris, lat, z, cell); H = m.shape[0]
    top = np.where(m.any(0), z[1] - m.argmax(0) * cell, z[0]); ys = lat[0] + (np.arange(m.shape[1]) + .5) * cell
    area = lambda sel: float(m[:, sel].sum() * cell * cell / 1e4)
    prof = {('%+d m' % (y / 100)): round(float(top[(ys >= y - 100) & (ys < y + 100)].max()) / 100., 1) for y in range(-2400, 2401, 400)}
    return {'area_m2_mast_side(+Y, screen left)': round(area(ys > 0), 1), 'area_m2_other_side': round(area(ys < 0), 1),
            'highest_m': round(float(top.max()) / 100., 1), 'top_edge_m_by_lateral': prof}


def python_tris(fn, extra=()):
    out = {}
    for slot, p in [q for it in fn.items for q in it['polys']] + list(extra):
        for k in range(1, len(p) - 1):
            if np.linalg.norm(np.cross(p[k] - p[0], p[k + 1] - p[0])) > 1e-7:
                out.setdefault(slot, []).append(np.array([p[0], p[k], p[k + 1]]))
    return {k: np.array(v) for k, v in out.items()}


def tri_area(t):
    return float(.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum()) if len(t) else 0.


def tag(fn, t):
    return [it for it in fn.items if it['tag'] == t]


def verts(items):
    return np.concatenate([p for it in items for _, p in it['polys']])


def pitches(fn, word):
    """rung spacing of every ladder: rungs grouped by their plan position"""
    g = {}
    for it in fn.items:
        if word in it['tag']:
            c = as_obb(it['solid'])[0]; g.setdefault((it['tag'], round(c[0] / 30.), round(c[1] / 30.)), []).append(c[2])
    return sorted({round(float(d), 2) for v in g.values() for d in np.diff(sorted(v))})


# ---------------------------------------------------------------- the checks
def checks(R, G, C, text, cx=None, P1=None):
    out = []; add = lambda nm, ok, detail: out.append({'check': nm, 'ok': bool(ok), 'detail': detail})
    crown = K.crown(); every = R.items + G.items + C.items
    # 0 interface
    fns = re.findall(r'^static void (\w+)\(Metal& M\)\{', text, re.M)
    code = re.sub(r'//[^\n]*', '', text)
    banned = [w for w in ('#include', 'namespace', 'NewObject', 'mount(', 'Register', 'Tick', 'UPROPERTY', 'UWidget', 'Owner', 'OrbitPier') if w in code]
    slots = sorted({it['slot'] for it in every})
    add('interface: exactly radiator, receivingBridge and relayCabin in that order (Metal&), nine existing slots, no namespace / header / component / runtime code, '
        'OrbitPier neither used nor redefined, no receiver focus line left for receiver_rims.inl',
        fns == list(NAMES) and not banned and set(slots) <= set(K.SLOTS) and text.count(FOCUS) == 0 and text.startswith('// ZG-K01-FIRSTHAUL-UPLINK-10'),
        {'functions': fns, 'banned_tokens': banned, 'slots': slots, 'focus_line_count': text.count(FOCUS)})
    # 1 gantry envelope: roof, the 50 m line, the turning light bars, the portal
    gp = verts(G.items); far = max(G.items, key=lambda it: float(np.concatenate([p for _, p in it['polys']])[:, 0].max()))
    fwd = gp[gp[:, 0] >= LEAD_IN_X - 200.]
    new_field = [it for it in G.items if ('antenna' in it['group'] or 'drum' in it['group'] or 'radome' in it['group'] or 'mast' in it['group'])
                 and not it['tag'].startswith('deck ladder') and it['tag'] not in ('lamp hood', 'catwalk work lamp')]
    add('gantry envelope: nothing below the 23.10 m roof, nothing beyond x = 50 m, at least 3 m inside the turning light bars (|y| 27.7 m from x 49.2 m), '
        'the antenna field starts at the top chord of the beam (z >= 46.5 m; only its access ladders reach down to the catwalk inside the beam) so the portal and the door below keep their opening',
        gp[:, 2].min() >= 2310. - 1e-6 and gp[:, 0].max() <= X_LIMIT and (len(fwd) == 0 or np.abs(fwd[:, 1]).max() <= LEAD_IN_Y - 300.)
        and verts(new_field)[:, 2].min() >= 4650.,
        {'lowest_z_cm': round(float(gp[:, 2].min()), 1), 'forward_most_x_cm': round(float(gp[:, 0].max()), 1), 'forward_most_part': name(far),
         'margin_to_the_50_m_line_cm': round(X_LIMIT - float(gp[:, 0].max()), 1), 'widest_abs_y_cm': round(float(np.abs(gp[:, 1]).max()), 1),
         'widest_abs_y_of_parts_within_2_m_of_the_light_bar_start_cm': round(float(np.abs(fwd[:, 1]).max()), 1) if len(fwd) else None,
         'clear_of_the_light_bars_cm': round(LEAD_IN_Y - float(np.abs(fwd[:, 1]).max()), 1) if len(fwd) else None,
         'lowest_part_of_the_antenna_field_cm': round(float(verts(new_field)[:, 2].min()), 1), 'sign_face_x_cm': 4870, 'door_sign_top_z_cm': 2088})
    # 2 support and open ends
    res = [graph(R, K.radiator_p1()), graph(G, crown), graph(C, cabin_seats())]
    add('support: every part is chained by contact (<= 1 cm) to a P1 solid or its seat; nothing floats', not any(r[0] for r in res),
        {'wing_parts': len(R.items), 'wing_rows_written_once': len(R.local), 'gantry_parts': len(G.items), 'building_parts': len(C.items),
         'floating': sum((r[0] for r in res), [])[:30], 'floating_count': sum(len(r[0]) for r in res)})
    add('edges: every open pipe, rod or sleeve end ends inside another part (shells of revolution meet edge to edge and are exempt)', not any(r[1] for r in res),
        {'exposed': sum((r[1] for r in res), [])[:30], 'exposed_count': sum(len(r[1]) for r in res), 'shell_tags': sorted(B.SHELL)})
    # 3 flush faces
    fb = flush(G.items, crown) + pad_flush(G.items) + flush(C.items, K.module_p1()) + pad_flush(C.items)
    for par in (0, 1):
        it, base = one_blade(R, par); fb += ['wing parity %d: %s' % (par, q) for q in flush(it, base) + pad_flush(it)]
    add('faces: no two overlapping faces in one plane (z-fighting) among axis-aligned parts, P1 solids and plates of one frame; the wings are tested in their own frame',
        not fb, {'pairs': fb[:20], 'count': len(fb)})
    # 4 one human scale
    doors = sorted({(it['row'][4][2], it['row'][4][3]) for it in every if it['tag'] in DOORS}); nd = sum(it['tag'] in DOORS for it in every)
    win = sorted({(it['row'][4][2], it['row'][4][3]) for it in every if it['tag'] == 'window'}); port = sorted({(it['row'][4][2], it['row'][4][3]) for it in every if it['tag'] == 'porthole'})
    rails = {n: round(r - d, 1) for n, r, d in G.rails + C.rails}
    rung = sorted(set(pitches(G, 'rung') + pitches(C, 'rung')))
    add('scale: every handrail 110 cm above its walking surface, every personnel door 90 x 200 cm, every room window 60 x 80 cm, every porthole 45 cm, every ladder rung 30 cm apart',
        all(abs(v - B.RAIL) < .01 for v in rails.values()) and doors == [B.DOOR] and win == [B.WINDOW] and port == [(B.PORT, B.PORT)] and rung == [B.RUNG],
        {'handrail_above_deck_cm': rails, 'doors_cm': doors, 'door_count': nd, 'windows_cm': win, 'window_count': len(tag(C, 'window')), 'portholes_cm': port,
         'porthole_count': len(tag(C, 'porthole')), 'rung_pitch_cm': rung, 'building_storey_cm': 330, 'module_deck_pitch_cm': 500,
         'fixture_before': 'module windows 189 x 150 (20), building windows 131 x 150 (18), trunk windows 302 x 90 (5)'})
    # 5 light
    lamps = [it for it in every if it['slot'] in ('Lamp', 'Frost')]
    size = lambda it: (max(it['row'][4][2:4]), min(it['row'][4][2:4]))
    kinds = {}
    for it in lamps:
        kinds[it['tag']] = kinds.get(it['tag'], 0) + 1
    add('light: emissive slots only on lit windows (60 x 80), lit portholes (45) and small lamps (at most 34 x 7 cm); none on the wings; no strip longer than 80 cm',
        all(it['kind'] == 'pad' for it in lamps) and all(size(it)[0] <= 80. for it in lamps) and not any(it['slot'] in ('Lamp', 'Frost') for it in R.items)
        and all(size(it)[0] <= 34. and size(it)[1] <= 18. for it in lamps if it['tag'] not in ('window', 'porthole')),
        {'emissive_parts': kinds, 'count': len(lamps), 'longest_cm': max(size(it)[0] for it in lamps)})
    # 6 the wings: each wing's parts stay with that wing, clear of the mast, between the collars; pleat depth; riser clear of the P1 pod
    fr = K.blade_frames(); env = {'span': [1e9, -1e9], 'up': [1e9, -1e9], 'across': [1e9, -1e9]}; ang = 0.; zabs = [1e9, -1e9]; rmin = (1e9, '')
    for it in R.items:
        O, Rm = fr[it['blade']]; P = np.concatenate([p for _, p in it['polys']]); L = (P - O) @ Rm.T
        zabs = [min(zabs[0], float(P[:, 2].min())), max(zabs[1], float(P[:, 2].max()))]
        r = float(np.hypot(P[:, 0] - K.MAST[0], P[:, 1] - K.MAST[1]).min())
        if r < rmin[0]:
            rmin = (r, name(it))
        if it['tag'] in OFF_WING:
            continue
        for k, key in enumerate(('span', 'up', 'across')):
            env[key] = [min(env[key][0], float(L[:, k].min())), max(env[key][1], float(L[:, k].max()))]
        ang = max(ang, float(np.degrees(np.abs(np.arctan2(L[:, 2], L[:, 0]))).max()))
    rz = verts([it for it in R.items if it['tag'].startswith('riser') or it['tag'] == 'pump skid']); m = (rz[:, 2] >= POD[2]) & (rz[:, 2] <= POD[3])
    pod_gap = float((np.hypot(rz[m, 0] - K.MAST[0], rz[m, 1] - K.MAST[1]) - POD[1]).min())
    pan = {p: sorted({round(float(np.linalg.norm(as_obb(it['solid'])[2] * 2 * [0, 0, 1])), 1) for it in R.items if it['tag'] == 'pleat panel' and it['blade'] == p}) for p in (0, 1)}
    add('wings: eight wings on the P1 plates; no part nearer the mast axis than 7.88 m (mast chords end at 7.85 m), each wing within 20 degrees of its own plane '
        '(the next is 45 degrees away), nothing below the lower P1 collar, the flaps of the odd wings no more than 8 m over the upper one, riser at least 20 cm off the P1 mast pod',
        rmin[0] >= 788. and ang <= 20. and zabs[0] >= 4650. and zabs[1] <= 11500. and pod_gap >= 20.,
        {'wing_frame_extent_cm': {k: [round(q, 1) for q in v] for k, v in env.items()}, 'largest_angle_off_own_plane_deg': round(ang, 2),
         'absolute_z_range_cm': [round(q, 1) for q in zabs], 'nearest_to_mast_axis_cm': [round(rmin[0], 1), rmin[1]], 'riser_clear_of_P1_pod_cm': round(pod_gap, 1),
         'wing_thickness_cm': {'P1 plate': 50, 'even wings (fold to fold)': 2 * B.ZF[0], 'odd wings (fold to fold)': 2 * B.ZF[1]},
         'pleat_panel_length_cm': {'even': pan[0], 'odd': pan[1]},
         'pleat_angle_deg': {'even': round(math.degrees(math.atan2(B.ZF[0] - B.ZN, (B.S1 - B.S0) / B.NP)), 1), 'odd': round(math.degrees(math.atan2(B.ZF[1] - B.ZN, (B.S1 - B.S0) / B.NP)), 1)},
         'forward_most_x_cm (wing 2 points at the approach, P1 plate itself reaches x 8192)': round(float(verts(R.items)[:, 0].max()), 1),
         'nearest_y_to_the_approach_line_cm (approach runs along y = 0)': round(float(verts(R.items)[:, 1].min()), 1)})
    # 7 the brief: an asymmetric field, one dominant aimed reflector, nothing in threes
    dish = verts(tag(G, 'reflector panel')); units = {}
    for key in ('main antenna', 'transponder drum', 'radome', 'lattice mast'):
        v = verts([it for it in G.items if it['group'].startswith(key) and 'stays' not in it['group'] and it['tag'] != 'outrigger strut' and 'deck' not in it['tag']])
        units[key] = {'top_m': round(float(v[:, 2].max()) / 100., 1), 'lateral_m': [round(float(v[:, 1].min()) / 100., 1), round(float(v[:, 1].max()) / 100., 1)]}
    px = lambda cm, rng: round(cm / rng * 960., 1)
    off = math.degrees(math.acos(float(B.A_AX[0])))
    tops = sorted(u['top_m'] for u in units.values())
    add('field: one dominant reflector at least 16 m across and at least 45 degrees off the approach line, four units of four different kinds whose tops differ by at least 2.5 m, '
        'rising at least 20 m above the beam on the mast side',
        2 * B.DISH_R >= 1600. and off >= 45. and min(np.diff(tops)) >= 2.5 and units['main antenna']['top_m'] >= 66.9 and units['main antenna']['lateral_m'][0] > 0,
        {'units': units, 'reflector_diameter_cm': 2 * B.DISH_R, 'boresight_off_the_approach_line_deg': round(off, 1), 'azimuth_deg_towards_the_mast_side': round(math.degrees(B.AZ), 1),
         'elevation_deg': round(math.degrees(B.EL), 1), 'reflector_head_on_extent_cm': {'lateral': round(float(np.ptp(dish[:, 1])), 1), 'height': round(float(np.ptp(dish[:, 2])), 1)},
         'pixels_1920_wide_90_deg': {'reflector width at 500 m': px(float(np.ptp(dish[:, 1])), 50000.), 'reflector height at 500 m': px(float(np.ptp(dish[:, 2])), 50000.),
                                     'reflector width at 245 m': px(float(np.ptp(dish[:, 1])), 24500.), 'field height above the beam at 500 m': px(units['main antenna']['top_m'] * 100. - 4686., 50000.),
                                     'P1 receiver (6.4 m) at 500 m': px(640., 50000.), 'fixture receiver with rim (8.9 m) at 500 m': px(890., 50000.)},
         'fixture_before': 'three receivers 6.4 m (rims to 8.9 / 11 / 8.9 m) at y -14, 0, +14 m, all on the axis (1, 0, 0.35): 19 degrees off the approach line'})
    if cx is None:
        return out
    fn, slot, tri = cx['new']; ofn, oslot, otri = cx['old']
    # 8 compiled file against this model
    ptri = [python_tris(R), python_tris(G), python_tris(C)]; cmp_ = {}; same = True
    for i, nm in enumerate(NAMES):
        for s, sn in enumerate(K.SLOTS):
            ct = tri[(fn == i) & (slot == s)]; pt = ptri[i].get(sn, np.zeros((0, 3, 3)))
            if len(ct) or len(pt):
                da = abs(tri_area(ct) - tri_area(pt)) / max(1., tri_area(pt)); db = 9e9
                if len(ct) and len(pt):
                    db = max(np.abs(ct.reshape(-1, 3).min(0) - pt.reshape(-1, 3).min(0)).max(), np.abs(ct.reshape(-1, 3).max(0) - pt.reshape(-1, 3).max(0)).max())
                same &= len(ct) == len(pt) and da <= 2e-4 and db < .05
                cmp_['%s.%s' % (nm, sn)] = [int(len(ct)), int(len(pt)), round(tri_area(ct) / 1e4, 2), float('%.1e' % da), round(float(db), 3)]
    add('compiled: relay_work.inl builds with the crossing77 fixture Batch / Metal::pad under MSVC /W4 with shadow warnings as errors (no engine), '
        'and its triangles equal this model per function and slot (count, area, bounds)', same,
        {'slot: [compiled, model, m2, relative area difference, bounds difference cm]': cmp_, 'compiler_log': cx['log'].strip()})
    # 9 open sky and skyline
    sky = {}
    for label, lat, z in (('portal opening between the towers', (-2120., 2120.), (2964., 4308.)), ('truss web between the chords', (-2120., 2120.), (4392., 4608.))):
        sky[label] = {'fixture_covered': round(cover(otri[ofn == 1], lat, z), 4), 'new_covered': round(cover(tri[fn == 1], lat, z), 4)}
    so, sn_ = skyline(otri[ofn == 1]), skyline(tri[fn == 1])
    add('silhouette: the portal stays open (<= 3 % covered), the truss web stays see-through (<= 60 % covered head-on); above the beam the outline is one-sided '
        '(mast side at least 1.8 times the other side) and at least 12 m higher than the fixture',
        sky['portal opening between the towers']['new_covered'] <= .03 and sky['truss web between the chords']['new_covered'] <= .60
        and sn_['area_m2_mast_side(+Y, screen left)'] >= 1.8 * sn_['area_m2_other_side'] and sn_['highest_m'] >= so['highest_m'] + 12.,
        {'head_on': sky, 'above_the_beam_fixture': so, 'above_the_beam_new': sn_})
    # 10 emissive area against the fixture
    ea = lambda f_, s_, t_: {NAMES[i]: round(tri_area(t_[(f_ == i) & (s_ >= 7)]) / 1e4, 2) for i in range(3)}
    eo, en = ea(ofn, oslot, otri), ea(fn, slot, tri)
    add('light area: the emissive surface of the buildings and trunk is at most a quarter of the fixture', en['relayCabin'] <= .25 * eo['relayCabin'],
        {'emissive_m2_fixture': eo, 'emissive_m2_new': en})
    # 11 the P1 originals: receivers hidden, nothing foreign run through
    if P1 is not None:
        enc = enclosed(P1)
        add('receivers: every vertex of the three P1 receivers lies at least 3 cm inside the shell that hides it (house, drum, radome)', min(enc.values()) >= 3., enc)
        hits = {}; near = {}
        for f, seats in ((R, ('RadiatorFan/',)), (G, ('ApproachCrown/', 'ApproachCrownSupport/')), (C, ('ServiceModule/', 'ServiceTrusses/supply_boom'))):
            h, n = foreign(f, P1, seats); hits[f.name] = h; near[f.name] = dict(sorted(n.items(), key=lambda kv: kv[1][0])[:6])
        add('old parts: no surface point of any other P1 piece (21 staging-p1 meshes, sampled every 45 cm) lies inside a new part; only the declared seats are touched',
            not any(hits.values()), {'points_inside_new_parts': hits, 'nearest_other_P1_pieces_cm': near, 'declared_seats': {
                'radiator': 'RadiatorFan (plates, rails, tips, root pipes, collars)', 'receivingBridge': 'ApproachCrown, ApproachCrownSupport',
                'relayCabin': 'ServiceModule, supply_boom root; trunk and transfer building wall are hull faces outside staging-p1 and are not sampled'},
                'declared_crossings': {'MastPods_C0/pod_0': 'the P1 plates themselves run through the pod (plate root at 7.9 m, pod 9.4 to 9.96 m); the root manifold box follows them, as in UPLINK-07',
                                       'ServiceTrusses/truss_to_mast': 'one chord of the P1 mast truss leaves the module through this face at y 140.4..141.6 m; it now has a socket'}})
    # 12 cost
    cost = {}
    for label, (f_, s_, t_) in (('fixture', cx['old']), ('new', cx['new'])):
        cost[label] = dict({n: int((f_ == i).sum()) for i, n in enumerate(NAMES)}, total=int(len(f_)),
                           by_slot={K.SLOTS[s]: int((s_ == s).sum()) for s in range(9) if (s_ == s).any()})
    cost['change'] = cost['new']['total'] - cost['fixture']['total']
    cost['sections'] = 'same nine slots in the one RelayEquipment component, no new draw call, no collision'
    add('cost: the three functions together stay within 10 000 triangles of the crossing77 fixture', cost['change'] <= 10000, cost)
    return out


def mutants(R, G, C, text):
    """each planted defect must turn its check red"""
    base = checks(R, G, C, text); idx = {r['check'].split(':')[0]: i for i, r in enumerate(base)}

    def one(nm, key, mutate):
        r, g, c, t = copy.deepcopy(R), copy.deepcopy(G), copy.deepcopy(C), text; g.rails = list(G.rails); c.rails = list(C.rails); t = mutate(r, g, c, t) or t
        res = checks(r, g, c, t); return {'mutant': nm, 'check': key, 'caught': not res[idx[key]]['ok']}

    def shift(it, v):
        s = it['solid']; it['solid'] = (s[0], s[1] + v, s[2] + v, s[3]) if s[0] == 'seg' else ('obb', s[1] + v, s[2], s[3])
        it['polys'] = [(sl, p + v) for sl, p in it['polys']]
    first = lambda f, t: next(i for i in f.items if i['tag'] == t)

    def regrid(it, w, h):
        P, U, Vv, fl, g9, rim = it['row']; it['row'] = (P, U, Vv, fl, g9[:2] + (w, h) + g9[4:], rim)

    def forward(r, g, c, t):
        for it in g.items:
            if it['tag'] in ('reflector panel', 'rim band'):
                shift(it, K.X * 60.)

    def stay(r, g, c, t):
        shift(first(g, 'stay rod'), K.Z * 400.)

    def cut(r, g, c, t):
        it = first(g, 'riser conduit'); a, b, ra, rb, n, inw = it['row']; it['row'] = (a, b + K.Z * 300., ra, rb, n, inw); it['solid'] = ('seg', a, b + K.Z * 300., ra)

    def twin(r, g, c, t):
        g.items.append(copy.deepcopy(first(g, 'elevation drive')))

    def swing(r, g, c, t):
        it = next(i for i in r.items if i['tag'] == 'pleat panel' and i['blade'] == 2); shift(it, -K.blade_frames()[2][1][2] * 2600.)

    def sink(r, g, c, t):
        shift(first(g, 'service deck'), -K.Z * 60.)
    return [one('a fourth function', 'interface', lambda r, g, c, t: t + 'static void extra(Metal& M){\n}\n'),
            one('the receiver focus line back in the file', 'interface', lambda r, g, c, t: t + FOCUS + '\n'),
            one('reflector 60 cm further towards the approach', 'gantry envelope', forward),
            one('a service deck dropped 60 cm into the beam (antenna field below the beam top)', 'gantry envelope', sink),
            one('a mast stay lifted 4 m off its anchors', 'support', stay),
            one('riser conduit cut short of the cabinet', 'edges', cut),
            one('the elevation drive duplicated in place', 'faces', twin),
            one('a module window back to 189 x 150', 'scale', lambda r, g, c, t: regrid(first(c, 'window'), 189., 150.)),
            one('a gallery door at 150 x 180', 'scale', lambda r, g, c, t: regrid(first(c, 'gallery door'), 150., 180.)),
            one('gallery rail 12 cm low', 'scale', lambda r, g, c, t: c.rails.__setitem__(0, (c.rails[0][0], c.rails[0][1] - 12., c.rails[0][2]))),
            one('a door lamp stretched to a 2.35 m strip', 'light', lambda r, g, c, t: regrid(first(c, 'door work lamp'), 235., 5.)),
            one('a wing pleat panel swung 26 m off its wing', 'wings', swing)]


def main():
    text = B.text(); disk = open(os.path.join(OUT, 'relay_work.inl'), encoding='utf-8', newline='').read()
    R, G, C = B.radiator(), B.bridge(), B.cabin(); cx = CX.run(); P1 = p1_points()
    res = [{'check': 'regenerated: uplink_build.py reproduces relay_work.inl byte for byte', 'ok': text == disk, 'detail': {'bytes': len(disk.encode('utf-8'))}}]
    res += checks(R, G, C, text, cx, P1); M = mutants(R, G, C, text)
    ok = all(r['ok'] for r in res) and all(m['caught'] for m in M)
    with open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'ticket': 'ZG-K01-FIRSTHAUL-UPLINK-10', 'scope': 'author-side geometry and a non-engine MSVC build; not compiled in the engine, not seen in the client',
                   'passed': ok, 'checks': res, 'mutation_self_tests': M}, fh, ensure_ascii=False, indent=1)
    for r in res:
        print('PASS' if r['ok'] else 'FAIL', r['check'])
        if not r['ok']:
            print('     ', json.dumps(r['detail'], ensure_ascii=False)[:2600])
    for m in M:
        print('caught' if m['caught'] else 'MISSED', m['mutant'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
