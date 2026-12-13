# ZG-K01-FIRSTHAUL-UPLINK-07: measured checks of relay_work.inl.  Run:  python -B -X utf8 uplink_check.py
# Writes ../check_results.json and exits 1 on any failure. Author-side geometry only (no engine, no client).
import copy, json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import uplink_kit as K
import uplink_build as B
import uplink_cxx as CX

EPS = 1.0                                             # contact tolerance, cm
P1_BOX = (np.array([3795., -2468., 2310.]), np.array([4155., 2468., 5352.]))      # ApproachCrown + supports, staging-p1 OBJ
NAMES = CX.NAMES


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
    S['trunk face (depth 489 of the current skin)'] = ('obb', P + Out * 289., np.array([Span, Top, Out]), np.array([1492.5, 495.5, 200.]))
    S['window wall (depth 0 of the current skin)'] = ('obb', Foot + Run * L / 2 + K.Z * 1495. - Nw * 100., np.array([Run, K.Z, Nw]), np.array([L / 2, 501., 100.]))
    return S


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
    name = lambda it: '%s (%s%s)' % (it['tag'], it['group'].split(':')[0], '' if it.get('blade', -1) < 0 else ', blade %d' % it['blade'])
    floating = [name(fn.items[i]) for i in range(n) if i not in seen]
    exposed = []
    for i, it in enumerate(fn.items):
        if not (it['kind'] == 'pipe' or (it['kind'] == 'bar' and it['row'][4])):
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


# ---------------------------------------------------------------- receivers
def surface(r):
    return np.where(r < 330., 110. * (r / 320.) ** 2, K.depth(r))


def dish_margin(fn):
    """smallest clearance (cm, along the dish axis) between any new part and the back of a receiver or its beam;
    negative = a part stands in the bowl, in the rim or in the light path"""
    worst = (1e9, '')
    for it in fn.items:
        if it['tag'] == 'vertex plate':                # the one part on a reflector face: checked on its own below
            continue
        c, A, h = as_obb(it['solid'])
        for a in K.DISH_Y:
            C = K.dish_centre(a); lim = K.DISH_LIMIT[a] + 6.
            if np.linalg.norm(c - C) > np.linalg.norm(h) + lim + 400.:
                continue
            g = [np.linspace(-q, q, int(min(400, max(2, math.ceil(2 * q / 8.) + 1)))) for q in h]
            pts = (c + (np.stack(np.meshgrid(*g, indexing='ij'), -1).reshape(-1, 3)) @ A) - C
            hh = pts @ K.D_AX; rr = np.linalg.norm(pts - np.outer(hh, K.D_AX), axis=1); m = (rr <= lim) & (hh < 2500.)
            if m.any():
                gap = (surface(rr[m]) - np.where(rr[m] < 330., 15., 37.) - hh[m]).min()      # P1 shell 15 cm; rim skin 24 cm, rim ribs 37 cm
                if gap < worst[0]:
                    worst = (float(gap), '%s (%s)' % (it['tag'], it['group'].split(':')[0]))
    return worst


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
    """the parts of one blade in the blade's own frame (where they are axis-aligned), with its P1 slab, rails and tip"""
    items = []
    for it in R.local:
        if it['par'] in (2, par):
            polys, solid = K.GEO[it['kind']](it['slot'], it['row']); items.append(dict(it, polys=polys, solid=solid))
    base = {'P1 blade': K.obb((3800, 0, 0), (3000, 2400, 25)), 'P1 rail top': K.obb((3800, 2400, 0), (2990, 40, 42)),
            'P1 rail bottom': K.obb((3800, -2400, 0), (2990, 40, 42)), 'P1 tip': K.obb((6780, 0, 0), (40, 2430, 38))}
    return items, base


# ---------------------------------------------------------------- views
def cover(tris, lat, z, cell=4.):
    """fraction of the front-view rectangle (lateral range, height range) hidden by the triangles"""
    W, H = int((lat[1] - lat[0]) / cell), int((z[1] - z[0]) / cell); im = Image.new('1', (W, H), 0); d = ImageDraw.Draw(im)
    for t in tris:
        d.polygon([((p[1] - lat[0]) / cell, (z[1] - p[2]) / cell) for p in t], fill=1)
    return float(np.asarray(im).mean())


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


# ---------------------------------------------------------------- the checks
def checks(R, G, C, text, cx=None):
    out = []; add = lambda name, ok, detail: out.append({'check': name, 'ok': bool(ok), 'detail': detail})
    crown = K.crown(); every = R.items + G.items + C.items
    # 0 interface
    fns = re.findall(r'^static void (\w+)\(Metal& M\)\{', text, re.M)
    code = re.sub(r'//[^\n]*', '', text)
    banned = [w for w in ('#include', 'namespace', 'NewObject', 'mount(', 'Register', 'Tick', 'UPROPERTY', 'UWidget', 'Owner') if w in code]
    slots = sorted({it['slot'] for it in every})
    add('interface: exactly radiator, receivingBridge and relayCabin, nine existing slots, no namespace / header / component / runtime code, focus line once',
        fns == list(NAMES) and not banned and set(slots) <= set(K.SLOTS) and text.count(K.ANCHOR) == 1,
        {'functions': fns, 'banned_tokens': banned, 'slots': slots, 'focus_anchor_count': text.count(K.ANCHOR)})
    # 1 roof line and envelope of the gantry
    pts = np.concatenate([p for it in G.items for _, p in it['polys']])
    ex = np.maximum(np.maximum(P1_BOX[0] - pts.min(0), pts.max(0) - P1_BOX[1]), 0)
    add('gantry: nothing below the 23.10 m roof, new parts stay within 30 cm of the P1 crown envelope (collision owner unchanged)',
        pts[:, 2].min() >= 2310. - 1e-6 and ex.max() <= 30.,
        {'lowest_z_cm': round(float(pts[:, 2].min()), 2), 'min_xyz': np.round(pts.min(0), 1).tolist(), 'max_xyz': np.round(pts.max(0), 1).tolist(),
         'excursion_beyond_P1_bbox_cm': np.round(ex, 1).tolist(), 'sign_face_x_cm': 4870, 'forward_most_new_part_x_cm': round(float(pts[:, 0].max()), 1),
         'inner_chords_reach_the_roof_at_lateral_cm': K.YI, 'roof_half_width_assumed_cm': 2600})
    # 2 support and open ends
    res = [graph(R, K.radiator_p1()), graph(G, crown), graph(C, cabin_seats())]
    add('support: every part is chained by contact (<= 1 cm) to a P1 solid or its seat; nothing floats', not any(r[0] for r in res),
        {'radiator_parts': len(R.items), 'radiator_rows_written_once': len(R.local), 'gantry_parts': len(G.items), 'cabin_parts': len(C.items),
         'floating': sum((r[0] for r in res), [])[:30]})
    add('edges: every open cone, pipe or sleeve end ends inside another part', not any(r[1] for r in res), {'exposed': sum((r[1] for r in res), [])[:30]})
    # 3 receivers
    gap, who = dish_margin(G)
    vp = [it['row'][4] for it in G.items if it['tag'] == 'vertex plate']
    add('receivers: no new part in a bowl, in a wind rim or in the beam; at least 5 cm behind the back skin; one vertex plate per bowl, 3 m wide, 24 cm proud',
        gap >= 5. and len(vp) == 3 and all(g[2] <= 300 and g[5] <= 24 for g in vp),
        {'smallest_clearance_cm': round(gap, 1), 'closest_part': who, 'vertex_plates': len(vp)})
    # 4 flush faces
    fb = flush(G.items, crown) + pad_flush(G.items) + flush(C.items, {}) + pad_flush(C.items)
    for par in (0, 1):
        it, base = one_blade(R, par); fb += ['blade parity %d: %s' % (par, q) for q in flush(it, base) + pad_flush(it)]
    add('faces: no two overlapping faces in one plane (z-fighting) among axis-aligned parts, P1 solids and plates of one frame; the blades are tested in their own frame',
        not fb, {'pairs': fb[:20], 'count': len(fb)})
    # 5 soap bars and rims
    big = [(it['tag'], it['row'][4][2], it['row'][4][3], it['row'][4][6]) for it in every if it['kind'] == 'pad' and min(it['row'][4][2:4]) >= 250
           and not (it['row'][4][2] == it['row'][4][3] and abs(it['row'][4][6] - it['row'][4][2] / 2 * (2 - math.sqrt(2))) < .5)]       # round bosses are regular octagons
    lips = [it['tag'] for it in every if it['kind'] == 'pad' and it['row'][4][7] > 0]
    add('shape: no rectangular plate of 2.5 m or more keeps a chamfer over 12 cm (round bosses excepted); inset rims only on the five kept bay marks',
        all(b[3] <= 12 for b in big) and sorted(set(lips)) == ['bay mark'] and len(lips) == 5,
        {'large_plates': len(big), 'largest_chamfer_cm': max(b[3] for b in big), 'rimmed': len(lips),
         'old_radiator': '320 tiles 10.9 m square with Cut 57 and a 7 cm inset rim, 640 capillary plates and 160 root plates with rims'})
    # 6 identity
    wm = [(it['slot'], it['row'][4][0], it['row'][4][1], it['row'][4][2], it['row'][4][3]) for it in tag(C, 'window')]
    mod = [w for w in wm if w[2] in (0., B.STOREY)]; runw = [w for w in wm if w[2] == 1631.]
    want_mod = sorted(('Lamp' if (k + n * 3) % 4 == 0 else 'Glass', a + 235. * k, B.STOREY * n, 189., B.WINDOW_H) for a in (-766., 766.) for n in range(2) for k in range(-2, 3))
    Pi = float(np.linalg.norm(K.V(700, 3700, 0))) / 6.
    want_run = sorted(('Frost' if (j == 1 and k != 1) or j == 4 else 'Glass', round((j + .5) * Pi + 155. * k, 4), 1631., 131., B.WINDOW_H) for j in range(6) for k in range(-1, 2))
    marks = sorted((it['slot'], it['row'][4][0], it['row'][4][1], it['row'][4][2], it['row'][4][3]) for it in tag(C, 'bay mark'))
    want_marks = sorted(('Lamp' if j == 2 else 'Mark', 550. * j, -210., 235., 34.) for j in range(-2, 3))
    tiles = {}
    for it in tag(R, 'radiating tile'):
        tiles.setdefault(it['blade'], []).append((it['slot'], it['row'][4][0] - 3800., it['row'][4][1], it['row'][4][2], it['row'][4][3]))
    want_tiles = sorted(('Porcelain' if (c == 0 or (c == 4 and r % 2 == 0)) else 'Edge' if r % 2 else 'Glass', (c - 2) * 1122. + 48., 1200. * r - 1800., 1090., 1092.)
                        for r in range(4) for c in range(5))
    add('identity: module windows (20) and window-run windows (18) keep plan position, width and lit pattern at the unified height; five bay marks and both leg '
        'stripes kept; every blade keeps its twenty radiating tiles (place, size, colour) and five manifold marks on the radiating side',
        sorted(mod) == want_mod and sorted((s, round(x, 4), y, w, h) for s, x, y, w, h in runw) == want_run and marks == want_marks
        and len(tag(G, 'leg stripe (existing mark)')) == 2 and len(tiles) == 8 and all(sorted(v) == want_tiles for v in tiles.values())
        and len(tag(R, 'manifold mark (existing)')) == 40,
        {'module_windows': len(mod), 'run_windows': len(runw), 'lit_module': sum(w[0] == 'Lamp' for w in mod), 'lit_run': sum(w[0] == 'Frost' for w in runw),
         'bay_marks': len(marks), 'leg_stripes': len(tag(G, 'leg stripe (existing mark)')), 'blades': len(tiles), 'tiles_per_blade': sorted({len(v) for v in tiles.values()}),
         'manifold_marks': len(tag(R, 'manifold mark (existing)')),
         'changed_on_purpose': 'module windows 221 -> 150 cm high and rows 467 -> 500 cm apart (rows 23/490 -> 0/500); run windows 284 -> 150 cm high; '
                               'the current skin repeats tiles and marks on both blade faces, here the second face is the structure side'})
    # 7 light only from windows and small lamps
    lamps = [it for it in every if it['slot'] in ('Lamp', 'Frost')]
    small = [it for it in lamps if it['tag'] not in ('window', 'walkway window', 'bay mark')]
    add('light: emissive slots only on window openings, the kept lit bay mark and lamps of at most 40 x 7 cm; none on the radiator',
        all(max(it['row'][4][2:4]) <= 40 and min(it['row'][4][2:4]) <= 7 for it in small) and not any(it['slot'] in ('Lamp', 'Frost') for it in R.items),
        {'lit_windows': len(lamps) - len(small) - 1, 'small_lamps': len(small), 'largest_small_lamp_cm': [max(it['row'][4][2] for it in small), max(it['row'][4][3] for it in small)]})
    # 8 silhouette of the trunk and window run stays inside the current skin
    depth = lambda f: max(it['row'][4][5] for it in C.items if it['kind'] == 'pad' and f in it['group'])
    add('silhouette: trunk and window-run dress no deeper than the current skin (669 / 165 cm), same footprints', depth('trunk') <= 669 and depth('window run') <= 165,
        {'trunk_max_depth_cm': depth('trunk'), 'window_run_max_depth_cm': depth('window run')})
    # 9 the fan: each blade's parts stay with that blade, clear of the mast and of the next blade
    fr = K.blade_frames(); env = {'span': [1e9, -1e9], 'up': [1e9, -1e9], 'across': [1e9, -1e9]}; ang = 0.; zabs = [1e9, -1e9]
    for it in R.items:
        O, Rm = fr[it['blade']]; P = np.concatenate([p for _, p in it['polys']]); L = (P - O) @ Rm.T
        for k, key in enumerate(('span', 'up', 'across')):
            env[key] = [min(env[key][0], float(L[:, k].min())), max(env[key][1], float(L[:, k].max()))]
        ang = max(ang, float(np.degrees(np.abs(np.arctan2(L[:, 2], L[:, 0]))).max())); zabs = [min(zabs[0], float(P[:, 2].min())), max(zabs[1], float(P[:, 2].max()))]
    add('fan: eight blades kept in place; no part nearer the mast axis than 7.88 m (mast chords end at 7.85 m), none more than 1.05 m off the radiating side '
        'or 3.3 m off the structure side, each within 20 degrees of its own blade plane (the next blade is 45 degrees away), all between the two P1 collars',
        env['span'][0] >= 788. and env['across'][1] <= 105. and env['across'][0] >= -330. and ang <= 20. and zabs[0] >= 4650. and zabs[1] <= 10700.,
        {'blade_frame_extent_cm': {k: [round(q, 1) for q in v] for k, v in env.items()}, 'largest_angle_off_own_plane_deg': round(ang, 2),
         'absolute_z_range_cm': [round(q, 1) for q in zabs], 'P1_blade_cm': 'span 800..6800, up -2400..2400, slab 50 thick, rails 84',
         'mast_dishes': 'P1 DishA/B/C sit at z 310 / 175 / -150 m on the mast, outside the 46.5..107 m band of the fan; no part of this file leaves that band'})
    # 10 one human scale
    doors = sorted({(it['row'][4][2], it['row'][4][3]) for it in C.items if it['tag'] in ('access door', 'spandrel door')})
    wh = sorted({it['row'][4][3] for it in C.items if it['tag'] == 'window'}); ww = sorted({it['row'][4][3] for it in C.items if it['tag'] == 'walkway window'})
    rails = {n: round(r - d, 1) for n, r, d in G.rails}
    add('scale: every handrail 110 cm above its walking surface, every personnel door 90 x 200 cm, room windows one height, walkway slots one height',
        all(abs(v - B.RAIL) < .01 for v in rails.values()) and doors == [B.DOOR] and wh == [B.WINDOW_H] and ww == [B.WALK_WINDOW_H],
        {'handrail_above_deck_cm': rails, 'doors_cm': doors, 'room_window_height_cm': wh, 'walkway_window_height_cm': ww, 'module_storey_cm': B.STOREY,
         'tower_collar_pitch_cm': 340, 'ladder_rung_pitch_cm': 30, 'stair_going_rise_cm': [25, 19]})
    if cx is None:
        return out
    # 11 compiled file against this model
    ptri = [python_tris(R), python_tris(G, [q for a in K.DISH_Y for q in K.dish_polys(a)]), python_tris(C)]; cmp_ = {}; same = True
    fn, slot, tri = cx['new']
    for i, name in enumerate(NAMES):
        for s, sn in enumerate(K.SLOTS):
            ct = tri[(fn == i) & (slot == s)]; pt = ptri[i].get(sn, np.zeros((0, 3, 3)))
            if len(ct) or len(pt):
                da = abs(tri_area(ct) - tri_area(pt)) / max(1., tri_area(pt)); db = 9e9
                if len(ct) and len(pt):
                    db = max(np.abs(ct.reshape(-1, 3).min(0) - pt.reshape(-1, 3).min(0)).max(), np.abs(ct.reshape(-1, 3).max(0) - pt.reshape(-1, 3).max(0)).max())
                same &= len(ct) == len(pt) and da <= 2e-4 and db < .05
                cmp_['%s.%s' % (name, sn)] = [int(len(ct)), int(len(pt)), round(tri_area(ct) / 1e4, 2), float('%.1e' % da), round(float(db), 3)]
    add('compiled: relay_work.inl (+ receiver_rims.inl at the focus line) builds with the fixture Batch / Metal::pad under MSVC /W4 with shadow warnings as errors, '
        'and its triangles equal this model per function and slot (count, area, bounds)', same,
        {'slot: [compiled, model, m2, relative area difference, bounds difference cm]': cmp_, 'compiler_log': cx['log'].strip()})
    # 12 open sky
    ofn, oslot, otri = cx['old']; sky = {}
    for label, lat, z in (('portal opening between the towers', (-2120., 2120.), (2964., 4308.)), ('truss web between the chords', (-2120., 2120.), (4392., 4608.))):
        sky[label] = {'old_covered': round(cover(otri[ofn == 1], lat, z), 4), 'new_covered': round(cover(tri[fn == 1], lat, z), 4)}
    add('sky: the portal opening stays open (<= 3 % covered) and the truss web stays see-through (>= 40 % open, head-on)',
        sky['portal opening between the towers']['new_covered'] <= .03 and sky['truss web between the chords']['new_covered'] <= .60, sky)
    # 13 what the towers and legs measure head-on (the 300 m complaint)
    legs = {}
    for label, (f_, t_) in (('old', (ofn, otri)), ('new', (fn, tri))):
        g = t_[f_ == 1]
        legs[label] = {'tower band 21.3..24.5 m, z 30..43 m: covered': round(cover(g, (2130., 2450.), (3000., 4300.)), 3),
                       'tower base 21.0..24.6 m, z 23.5..29.5 m: covered': round(cover(g, (2100., 2460.), (2350., 2950.)), 3),
                       'strut band 16.2..23.7 m, z 23.4..29.1 m: covered': round(cover(g, (1620., 2370.), (2340., 2910.)), 3)}
    add('mass: head-on, the tower band is at least twice as covered as in UPLINK-06 and the tower base is no longer open sky',
        legs['new']['tower band 21.3..24.5 m, z 30..43 m: covered'] >= 2. * legs['old']['tower band 21.3..24.5 m, z 30..43 m: covered']
        and legs['new']['tower base 21.0..24.6 m, z 23.5..29.5 m: covered'] >= .3,
        dict(legs, widths_cm={'UPLINK-06 tower head-on': 100, 'tower head-on now': 320, 'UPLINK-06 strut': 64, 'strut now': 110, 'knee brace': 44},
             pixels_at_300_m='1920 wide, 90 deg: 31 cm per pixel -> tower 3 px before, 10 px now; the client frame crest70-1/range300 measures about 20 cm per pixel'))
    # 14 cost
    cost = {}
    for label, (f_, s_, t_) in (('old', cx['old']), ('new', cx['new'])):
        cost[label] = dict({n: int((f_ == i).sum()) for i, n in enumerate(NAMES)}, total=int(len(f_)),
                           by_slot={K.SLOTS[s]: int((s_ == s).sum()) for s in range(9) if (s_ == s).any()})
    cls = {'coarse >= 60 cm': 0, 'medium 15..60 cm': 0, 'fine < 15 cm': 0}
    for it in every:
        o = as_obb(it['solid']); m = float(np.sort(o[2] * 2)[1]) if it['kind'] != 'pad' else float(min(it['row'][4][2:4]))
        cls['coarse >= 60 cm' if m >= 60 else 'medium 15..60 cm' if m >= 15 else 'fine < 15 cm'] += K.tris(it['polys'])
    cost['new_triangles_by_smaller_face_dimension'] = cls
    cost['retained_receivers_with_rims'] = int(sum(K.tris(K.dish_polys(a)) for a in K.DISH_Y))
    cost['increase'] = cost['new']['total'] - cost['old']['total']
    cost['pixel_size_cm_at_1920_wide_90deg_fov'] = {'300 m': 31.3, '145 m': 15.1, '20 m': 2.1, '5 m': 0.5}
    cost['sections'] = 'same nine slots in the one RelayEquipment component, no new draw call, no collision; the arcade69 fixture lets RelayEquipment cast shadows'
    add('cost: the three functions together grow by no more than 30 000 triangles over the arcade69 fixture', cost['increase'] <= 30000, cost)
    return out


def mutants(R, G, C, text):
    """each planted defect must turn its check red"""
    def one(name, idx, mutate):
        r, g, c, t = copy.deepcopy(R), copy.deepcopy(G), copy.deepcopy(C), text; g.rails = list(G.rails); t = mutate(r, g, c, t) or t
        res = checks(r, g, c, t); return {'mutant': name, 'caught': not res[idx]['ok']}
    def shift(it, v):
        s = it['solid']; it['solid'] = (s[0], s[1] + v, s[2] + v, s[3]) if s[0] == 'seg' else ('obb', s[1] + v, s[2], s[3])
    def sink(r, g, c, t):
        it = g.items[0]; it['polys'] = [(s, p - K.Z * 5.) for s, p in it['polys']]
    def lift(r, g, c, t):
        shift(next(i for i in g.items if i['tag'] == 'spine saddle'), K.X * 100.)
    def latch(r, g, c, t):
        shift(next(i for i in r.items if i['tag'] == 'return bend' and i['blade'] == 3), K.blade_frames()[3][1][2] * -300.)
    def cutp(r, g, c, t):
        it = next(i for i in g.items if i['tag'] == 'riser conduit'); a, b, ra, rb, n = it['row']; it['row'] = (a, b + K.Z * 300., ra, rb, n)
        it['solid'] = ('seg', a, b + K.Z * 300., ra)
    def poke(r, g, c, t):
        g.group = 'mutant'; B.blk(g, 'Primer', K.dish_centre(0.) + K.D_AX * 150., (20, 20, 20), 'block in the bowl')
    def twin(r, g, c, t):
        g.items.append(copy.deepcopy(next(i for i in g.items if i['tag'] == 'drive seat')))
    def pump(r, g, c, t):
        it = next(i for i in r.local if i['tag'] == 'root seat block'); cc, run, side, half, op = it['row']; it['row'] = (cc, run, side, (half[0], half[1], 62.), op)
    def soap(r, g, c, t):
        it = next(i for i in c.items if i['tag'] == 'wall'); P, U, Vv, fl, g9, rim = it['row']; it['row'] = (P, U, Vv, fl, g9[:6] + (97.,) + g9[7:], rim)
    def dark(r, g, c, t):
        next(i for i in c.items if i['tag'] == 'window' and i['slot'] == 'Lamp')['slot'] = 'Glass'
    def tile(r, g, c, t):
        next(i for i in r.items if i['tag'] == 'radiating tile' and i['blade'] == 5)['slot'] = 'Seal'
    def glow(r, g, c, t):
        next(i for i in c.items if i['tag'] == 'pressure walkway tube')['slot'] = 'Lamp'
    def deep(r, g, c, t):
        it = next(i for i in c.items if i['tag'] == 'ring frame'); P, U, Vv, fl, g9, rim = it['row']; it['row'] = (P, U, Vv, fl, g9[:5] + (700.,) + g9[6:], rim)
    def stray(r, g, c, t):
        it = next(i for i in r.items if i['tag'] == 'boom chord' and i['blade'] == 2); it['polys'] = [(s, p + fr2 * 400.) for s, p in it['polys']]
    fr2 = -K.blade_frames()[2][1][2]
    def rail(r, g, c, t):
        g.rails[0] = (g.rails[0][0], g.rails[0][1] - 12., g.rails[0][2])
    def door(r, g, c, t):
        it = next(i for i in c.items if i['tag'] == 'access door'); P, U, Vv, fl, g9, rim = it['row']; it['row'] = (P, U, Vv, fl, g9[:2] + (150., 180.) + g9[4:], rim)
    return [one('second focus line', 0, lambda r, g, c, t: t + K.ANCHOR + '\n'), one('a fourth function', 0, lambda r, g, c, t: t + 'static void extra(Metal& M){\n}\n'),
            one('shoe 5 cm into the roof', 1, sink), one('a spine saddle moved 1 m off the chord', 2, lift), one('a return bend 3 m off its blade', 2, latch),
            one('riser cut short of the cabinet', 3, cutp), one('block inside the centre bowl', 4, poke), one('a drive seat duplicated in place', 5, twin),
            one('root seat block as thick as the manifold box (faces in one plane)', 5, pump), one('wall chamfer back to 97 cm', 6, soap), one('one lit window turned dark', 7, dark),
            one('one radiating tile recoloured', 7, tile), one('walkway tube made emissive', 8, glow), one('a ring frame deeper than the current skin', 9, deep),
            one('a boom chord 4 m off its blade', 10, stray), one('stair handrail 12 cm low', 11, rail), one('an access door back to 150 x 180', 11, door)]


def main():
    text = B.text(); disk = open(os.path.join(OUT, 'relay_work.inl'), encoding='utf-8', newline='').read()
    R, G, C = B.radiator(), B.bridge(), B.cabin(); cx = CX.run()
    res = [{'check': 'regenerated: uplink_build.py reproduces relay_work.inl byte for byte', 'ok': text == disk, 'detail': {'bytes': len(disk.encode('utf-8'))}}]
    res += checks(R, G, C, text, cx); M = mutants(R, G, C, text)
    ok = all(r['ok'] for r in res) and all(m['caught'] for m in M)
    with open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'ticket': 'ZG-K01-FIRSTHAUL-UPLINK-07', 'scope': 'author-side geometry and a non-engine MSVC build; not compiled in the engine, not seen in the client',
                   'passed': ok, 'checks': res, 'mutation_self_tests': M}, fh, ensure_ascii=False, indent=1)
    for r in res:
        print('PASS' if r['ok'] else 'FAIL', r['check'])
        if not r['ok']:
            print('     ', json.dumps(r['detail'], ensure_ascii=False)[:1800])
    for m in M:
        print('caught' if m['caught'] else 'MISSED', m['mutant'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
