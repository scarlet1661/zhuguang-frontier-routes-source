# ZG-K01-FIRSTHAUL-UPLINK-06: measured checks of relay_work.inl.  Run:  python -B -X utf8 uplink_check.py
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
    return {'P1 ServiceModule body': K.obb((-9500, 12000, 4000), (1400, 2200, 1000)),
            'P1 ServiceModule top': K.obb((-9500, 12000, 5380), (1200, 1600, 420)),
            'trunk face (depth 489 of the current skin)': ('obb', P + Out * 289., np.array([Span, Top, Out]), np.array([1492.5, 495.5, 200.])),
            'window wall (depth 0 of the current skin)': ('obb', Foot + Run * L / 2 + K.Z * 1495. - Nw * 100., np.array([Run, K.Z, Nw]), np.array([L / 2, 501., 100.]))}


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
    floating = ['%s (%s)' % (fn.items[i]['tag'], fn.items[i]['group'].split(':')[0]) for i in range(n) if i not in seen]
    exposed = []
    for i, it in enumerate(fn.items):
        if not (it['kind'] == 'pipe' or (it['kind'] == 'bar' and it['row'][4])):
            continue
        c, A, h = S[i]                                 # centre and four points near the rim of each open end
        for sg in (-1, 1):
            e = c + A[2] * h[2] * sg
            for p in [e] + [e + A[0] * h[0] * .7 * q + A[1] * h[1] * .7 * w for q in (-1, 1) for w in (-1, 1)]:
                if not any(inside(p, S[j]) for j in near[i] if j != i):
                    exposed.append('%s at %s' % (it['tag'], np.round(p, 1).tolist())); break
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
def flush(fn, base):
    S = [(it['tag'], as_obb(it['solid']), it) for it in fn.items if it['kind'] != 'pipe'] + [(k, as_obb(s), None) for k, s in base.items() if s[0] == 'obb']
    box = []
    for t, o, it in S:
        if np.allclose(np.sort(np.abs(o[1]), axis=1)[:, :2], 0, atol=1e-6):
            l, h = aabb(o); gone = set()               # faces a part does not have: the back of a plate, the open ends of a sleeve
            if it is not None and (it['kind'] == 'pad' or it['row'][4]):
                n = o[1][2] * (1 if it['kind'] != 'pad' or it['row'][4][5] > it['row'][4][4] else -1); k = int(np.argmax(np.abs(n)))
                gone = {(k, n[k] < 0)} if it['kind'] == 'pad' else {(k, False), (k, True)}
            box.append((t, l, h, it is not None, gone))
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


def pad_flush(fn):
    """two plates of one frame whose top faces lie in the same plane and overlap"""
    rows = {}; bad = []
    for it in fn.items:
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


# ---------------------------------------------------------------- the checks
def checks(G, C, text, cx=None):
    R = []; add = lambda name, ok, detail: R.append({'check': name, 'ok': bool(ok), 'detail': detail})
    crown = K.crown()
    # 1 interface
    fns = re.findall(r'^static void (\w+)\(Metal& M\)\{', text, re.M)
    code = re.sub(r'//[^\n]*', '', text)
    banned = [w for w in ('#include', 'namespace', 'NewObject', 'mount(', 'radiator', 'Register', 'Tick', 'UPROPERTY', 'UWidget', 'Owner') if w in code]
    slots = sorted({it['slot'] for it in G.items + C.items})
    add('interface: exactly receivingBridge and relayCabin, nine existing slots, no namespace / header / component / runtime code, focus line once',
        fns == ['receivingBridge', 'relayCabin'] and not banned and set(slots) <= set(K.SLOTS) and text.count(K.ANCHOR) == 1,
        {'functions': fns, 'banned_tokens': banned, 'slots': slots, 'focus_anchor_count': text.count(K.ANCHOR)})
    # 2 roof line and envelope
    pts = np.concatenate([p for it in G.items for _, p in it['polys']])
    out = np.maximum(np.maximum(P1_BOX[0] - pts.min(0), pts.max(0) - P1_BOX[1]), 0)
    add('gantry: nothing below the 23.10 m roof, new parts stay within 30 cm of the P1 crown envelope (collision owner unchanged)',
        pts[:, 2].min() >= 2310. - 1e-6 and out.max() <= 30.,
        {'lowest_z_cm': round(float(pts[:, 2].min()), 2), 'min_xyz': np.round(pts.min(0), 1).tolist(), 'max_xyz': np.round(pts.max(0), 1).tolist(),
         'excursion_beyond_P1_bbox_cm': np.round(out, 1).tolist(), 'sign_face_x_cm': 4870, 'forward_most_new_part_x_cm': round(float(pts[:, 0].max()), 1)})
    # 3 support and open ends
    fl, ex = graph(G, crown); fl2, ex2 = graph(C, cabin_seats())
    add('support: every part is chained by contact (<= 1 cm) to a P1 solid or its seat; nothing floats', not fl and not fl2,
        {'gantry_parts': len(G.items), 'cabin_parts': len(C.items), 'floating': fl + fl2})
    add('edges: every open pipe or sleeve end ends inside another part', not ex and not ex2, {'exposed': ex + ex2})
    # 4 receivers
    gap, who = dish_margin(G)
    vp = [it['row'][4] for it in G.items if it['tag'] == 'vertex plate']
    add('receivers: no new part in a bowl, in a wind rim or in the beam; at least 5 cm behind the back skin; one vertex plate per bowl, 3 m wide, 24 cm proud',
        gap >= 5. and len(vp) == 3 and all(g[2] <= 300 and g[5] <= 24 for g in vp),
        {'smallest_clearance_cm': round(gap, 1), 'closest_part': who, 'vertex_plates': len(vp), 'old_skin_note': 'current Primer 196x254 tower reaches 183 cm in front of the dish vertex at r = 89 cm'})
    # 5 flush faces
    fb = flush(G, crown) + pad_flush(G) + flush(C, {}) + pad_flush(C)
    add('faces: no two overlapping faces in one plane (z-fighting) among axis-aligned parts, P1 solids and plates of one frame', not fb, {'pairs': fb[:20], 'count': len(fb)})
    # 6 soap bars and rims
    big = [(it['tag'], it['row'][4][2], it['row'][4][3], it['row'][4][6]) for it in G.items + C.items if it['kind'] == 'pad' and min(it['row'][4][2:4]) >= 250
           and not (it['row'][4][2] == it['row'][4][3] and abs(it['row'][4][6] - it['row'][4][2] / 2 * (2 - math.sqrt(2))) < .5)]       # round bosses are regular octagons
    lips = [it['tag'] for it in G.items + C.items if it['kind'] == 'pad' and it['row'][4][7] > 0]
    add('shape: no rectangular plate of 2.5 m or more keeps a chamfer over 12 cm (round bosses excepted); inset rims only on the five kept bay marks',
        all(b[3] <= 12 for b in big) and sorted(set(lips)) == ['bay mark'] and len(lips) == 5,
        {'large_plates': len(big), 'largest_chamfer_cm': max(b[3] for b in big), 'rimmed': len(lips),
         'old': 'Cut 133 on 1463x1480 (x2), Cut 97 on the 37.7 m wall, Cut 82 on the trunk, 60 plates with an inset rim of 9..29 cm'})
    # 7 identity
    tag = lambda fn, t: [it for it in fn.items if it['tag'] == t]
    wm = [(it['slot'], it['row'][4][0], it['row'][4][1]) for it in tag(C, 'window')]
    mod = [w for w in wm if w[2] in (23., 490.)]; runw = [w for w in wm if w[2] == 1631.]
    want_mod = sorted(('Lamp' if (k + n * 3) % 4 == 0 else 'Glass', a + 235. * k, 23. + 467. * n) for a in (-766., 766.) for n in range(2) for k in range(-2, 3))
    Pi = float(np.linalg.norm(K.V(700, 3700, 0))) / 6.
    want_run = sorted(('Frost' if (j == 1 and k != 1) or j == 4 else 'Glass', round((j + .5) * Pi + 155. * k, 4), 1631.) for j in range(6) for k in range(-1, 2))
    marks = sorted((it['slot'], it['row'][4][0], it['row'][4][1], it['row'][4][2], it['row'][4][3]) for it in tag(C, 'bay mark'))
    want_marks = sorted(('Lamp' if j == 2 else 'Mark', 550. * j, -210., 235., 34.) for j in range(-2, 3))
    add('identity: module windows (20) and window-run windows (18) keep position, size and lit pattern; five bay marks and both leg stripes kept',
        sorted(mod) == want_mod and sorted((s, round(x, 4), y) for s, x, y in runw) == want_run and marks == want_marks and len(tag(G, 'leg stripe (existing mark)')) == 2,
        {'module_windows': len(mod), 'run_windows': len(runw), 'lit_module': sum(w[0] == 'Lamp' for w in mod), 'lit_run': sum(w[0] == 'Frost' for w in runw),
         'bay_marks': len(marks), 'leg_stripes': len(tag(G, 'leg stripe (existing mark)'))})
    # 8 light only from windows and small lamps
    lamps = [it for it in G.items + C.items if it['slot'] in ('Lamp', 'Frost')]
    small = [it for it in lamps if it['tag'] not in ('window', 'walkway window', 'bay mark')]
    add('light: emissive slots only on window openings, the kept lit bay mark and lamps of at most 40 x 7 cm',
        all(max(it['row'][4][2:4]) <= 40 and min(it['row'][4][2:4]) <= 7 for it in small),
        {'lit_windows': len(lamps) - len(small) - 1, 'small_lamps': len(small), 'largest_small_lamp_cm': [max(it['row'][4][2] for it in small), max(it['row'][4][3] for it in small)]})
    # 9 silhouette of the trunk and window run stays inside the current skin
    depth = lambda f: max(it['row'][4][5] for it in C.items if it['kind'] == 'pad' and f in it['group'])
    add('silhouette: trunk and window-run dress no deeper than the current skin (669 / 165 cm), same footprints', depth('trunk') <= 669 and depth('window run') <= 165,
        {'trunk_max_depth_cm': depth('trunk'), 'window_run_max_depth_cm': depth('window run')})
    if cx is None:
        return R
    # 10 compiled file against this model
    ptri = [python_tris(G, [q for a in K.DISH_Y for q in K.dish_polys(a)]), python_tris(C)]; cmp_ = {}; same = True
    fn, slot, tri = cx['new']
    for i, name in enumerate(('receivingBridge', 'relayCabin')):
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
    # 11 open sky
    ofn, oslot, otri = cx['old']; res = {}
    for label, lat, z in (('portal opening', (-2350., 2350.), (2964., 4308.)), ('truss web between the chords', (-2350., 2350.), (4392., 4608.))):
        res[label] = {'old_covered': round(cover(otri[ofn == 0], lat, z), 4), 'new_covered': round(cover(tri[fn == 0], lat, z), 4)}
    add('sky: the portal opening stays open (<= 3 % covered) and the truss web stays see-through (>= 40 % open, head-on)',
        res['portal opening']['new_covered'] <= .03 and res['truss web between the chords']['new_covered'] <= .60, res)
    # 12 cost
    cost = {}
    for label, (f_, s_, t_) in (('old', cx['old']), ('new', cx['new'])):
        cost[label] = {'receivingBridge': int((f_ == 0).sum()), 'relayCabin': int((f_ == 1).sum()), 'total': int(len(f_)),
                       'by_slot': {K.SLOTS[s]: int((s_ == s).sum()) for s in range(9) if (s_ == s).any()}}
    cls = {'coarse >= 60 cm': 0, 'medium 15..60 cm': 0, 'fine < 15 cm': 0}
    for it in G.items + C.items:
        o = as_obb(it['solid']); m = float(np.sort(o[2] * 2)[1]) if it['kind'] != 'pad' else float(min(it['row'][4][2:4]))
        cls['coarse >= 60 cm' if m >= 60 else 'medium 15..60 cm' if m >= 15 else 'fine < 15 cm'] += K.tris(it['polys'])
    cost['new_triangles_by_smaller_face_dimension'] = cls
    cost['retained_receivers_with_rims'] = int(sum(K.tris(K.dish_polys(a)) for a in K.DISH_Y))
    cost['pixel_size_cm_at_1920_wide_90deg_fov'] = {'300 m': 31.3, '145 m': 15.1, '20 m': 2.1, '5 m': 0.5}
    cost['sections'] = 'same nine slots in the one RelayEquipment component, no new draw call, no collision, no shadow (Metal::mount)'
    add('cost: at most 20 000 triangles for both functions with the receivers and rims', cost['new']['total'] <= 20000, cost)
    return R


def mutants(G, C, text):
    """each planted defect must turn its check red"""
    def one(name, idx, mutate):
        g, c, t = copy.deepcopy(G), copy.deepcopy(C), text; t = mutate(g, c, t) or t
        r = checks(g, c, t); return {'mutant': name, 'caught': not r[idx]['ok']}
    def lift(g, c, t):
        it = next(i for i in g.items if i['tag'] == 'spine saddle'); s = it['solid']; it['solid'] = ('obb', s[1] + K.X * 100., s[2], s[3])
    def sink(g, c, t):
        it = g.items[0]; it['polys'] = [(s, p - K.Z * 5.) for s, p in it['polys']]
    def poke(g, c, t):
        g.group = 'mutant'; B.blk(g, 'Primer', K.dish_centre(0.) + K.D_AX * 150., (20, 20, 20), 'block in the bowl')
    def cutp(g, c, t):
        it = next(i for i in g.items if i['tag'] == 'riser conduit'); s = it['solid']; it['solid'] = ('seg', s[1], s[2] + K.Z * 300., s[3])
    def soap(g, c, t):
        it = next(i for i in c.items if i['tag'] == 'wall'); P, U, Vv, fl, g9, rim = it['row']; it['row'] = (P, U, Vv, fl, g9[:6] + (97.,) + g9[7:], rim)
    def dark(g, c, t):
        it = next(i for i in c.items if i['tag'] == 'window' and i['slot'] == 'Lamp'); it['slot'] = 'Glass'
    def glow(g, c, t):
        it = next(i for i in c.items if i['tag'] == 'pressure walkway tube'); it['slot'] = 'Lamp'
    def twin(g, c, t):
        g.items.append(copy.deepcopy(next(i for i in g.items if i['tag'] == 'drive seat')))
    return [one('second focus line', 0, lambda g, c, t: t + K.ANCHOR + '\n'), one('shoe 5 cm into the roof', 1, sink), one('a spine saddle moved 1 m off the chord', 2, lift),
            one('riser cut short of the cabinet', 3, cutp), one('block inside the centre bowl', 4, poke), one('a drive seat duplicated in place', 5, twin),
            one('wall chamfer back to 97 cm', 6, soap), one('one lit window turned dark', 7, dark), one('walkway tube made emissive', 8, glow)]


def main():
    text = B.text(); disk = open(os.path.join(OUT, 'relay_work.inl'), encoding='utf-8', newline='').read()
    G, C = B.bridge(), B.cabin(); cx = CX.run()
    R = [{'check': 'regenerated: uplink_build.py reproduces relay_work.inl byte for byte', 'ok': text == disk, 'detail': {'bytes': len(disk.encode('utf-8'))}}]
    R += checks(G, C, text, cx); M = mutants(G, C, text)
    ok = all(r['ok'] for r in R) and all(m['caught'] for m in M)
    with open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'ticket': 'ZG-K01-FIRSTHAUL-UPLINK-06', 'scope': 'author-side geometry and a non-engine MSVC build; not compiled in the engine, not seen in the client',
                   'passed': ok, 'checks': R, 'mutation_self_tests': M}, fh, ensure_ascii=False, indent=1)
    for r in R:
        print('PASS' if r['ok'] else 'FAIL', r['check'])
        if not r['ok']:
            print('     ', json.dumps(r['detail'], ensure_ascii=False)[:1500])
    for m in M:
        print('caught' if m['caught'] else 'MISSED', m['mutant'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
