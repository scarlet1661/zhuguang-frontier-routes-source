# ZG-K01-FIRSTHAUL-LIGHTER-08: measured checks of lighter.inl.  Run:  python -B -X utf8 lighter_check.py
# Writes ../check_results.json and exits 1 on any failure. Author-side geometry only (no engine, no client).
import copy, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lighter_kit as K
import lighter_build as B
import lighter_cxx as CX

EPS = 1.0
LOAD = (np.array([-700., -420., B.TOE_TOP]), np.array([700., 420., 150.]))
CRADLE = ('shoulder beam', 'clamp arm', 'fork toe', 'seat pad (vermilion)', 'side sill', 'twist lock post', 'clamp shoe (vermilion)')
CORE = CRADLE + ('spine girder', 'drive wheel', 'cab body', 'windshield', 'foot pad', 'leg strut', 'ring frame chord', 'propellant tank',
                 'thruster body', 'nozzle flare', 'thrust light ring', 'berth lamp', 'docking lamp', 'wheel hub (vermilion)')


def as_obb(s):
    if s[0] == 'obb':
        return s[1], s[2], s[3]
    a, b, r = s[1], s[2], s[3]; ax = K.nrm(b - a)
    u = K.nrm(np.cross(ax, K.Z) if abs(ax[2]) < .9 else np.cross(ax, K.X))
    return (a + b) / 2, np.array([u, np.cross(ax, u), ax]), np.array([r, r, np.linalg.norm(b - a) / 2])


def aabb(o):
    e = np.abs(o[1]).T @ o[2]; return o[0] - e, o[0] + e


def touch(a, b, eps=EPS):
    t = b[0] - a[0]; axes = list(a[1]) + list(b[1])
    for i in range(3):
        for j in range(3):
            c = np.cross(a[1][i], b[1][j]); n = np.linalg.norm(c)
            if n > 1e-6:
                axes.append(c / n)
    for L in axes:
        if abs(t @ L) > np.abs(a[1] @ L) @ a[2] + np.abs(b[1] @ L) @ b[2] + eps:
            return False
    return True


def inside(p, o, grow=.6):
    return bool(np.all(np.abs(o[1] @ (p - o[0])) <= o[2] + grow))


def name(it):
    return '%s (%s)' % (it['tag'], it['group'].split(':')[0])


def graph(items, root):
    """-> (parts not chained by contact to the root tag, open cone ends that are not closed by anything)"""
    S = [as_obb(it['solid']) for it in items]; n = len(S)
    lo = np.array([aabb(o)[0] for o in S]) - EPS; hi = np.array([aabb(o)[1] for o in S]) + EPS
    near = [np.nonzero(np.all((lo <= hi[i]) & (hi >= lo[i]), axis=1))[0] for i in range(n)]
    adj = [[j for j in near[i] if j != i and touch(S[i], S[j])] for i in range(n)]
    seen = {i for i, it in enumerate(items) if it['tag'] == root}; todo = list(seen)
    while todo:
        for j in adj[todo.pop()]:
            if j not in seen:
                seen.add(j); todo.append(j)
    floating = [name(items[i]) for i in range(n) if i not in seen]
    ends = [(i, e, r) for i, it in enumerate(items) if it['kind'] == 'pipe' for e, r in ((it['row'][0], it['row'][2]), (it['row'][1], it['row'][3]))]
    exposed = []
    for i, e, r in ends:
        if r <= 3.:
            continue
        if any(j != i and np.linalg.norm(e - f) <= 1. and abs(r - q) <= 1. for j, f, q in ends):
            continue
        c, A, h = S[i]
        for p in [e] + [e + A[0] * r * .7 * q + A[1] * r * .7 * w for q in (-1, 1) for w in (-1, 1)]:
            if not any(inside(p, S[j]) for j in near[i] if j != i):
                exposed.append('%s at %s' % (name(items[i]), np.round(p, 1).tolist())); break
    return floating, exposed


def flush(items):
    """two axis-aligned parts with overlapping faces in one plane (z-fighting); a plate has no back face"""
    box = []
    for it in items:
        if it['kind'] == 'pipe':
            continue
        o = as_obb(it['solid'])
        if np.allclose(np.sort(np.abs(o[1]), axis=1)[:, :2], 0, atol=1e-6):
            l, h = aabb(o); gone = set()
            if it['kind'] == 'pad':
                n = o[1][2] * (1 if it['row'][4][5] > it['row'][4][4] else -1); k = int(np.argmax(np.abs(n))); gone = {(k, n[k] < 0)}
            box.append((name(it), l, h, gone))
    lo = np.array([b[1] for b in box]); hi = np.array([b[2] for b in box]); bad = []
    for i in range(len(box)):
        for j in np.nonzero(np.all((lo <= hi[i] + .05) & (hi >= lo[i] - .05), axis=1))[0]:
            if j <= i:
                continue
            for k in range(3):
                o1, o2 = (k + 1) % 3, (k + 2) % 3
                d1 = min(hi[i][o1], hi[j][o1]) - max(lo[i][o1], lo[j][o1]); d2 = min(hi[i][o2], hi[j][o2]) - max(lo[i][o2], lo[j][o2])
                if d1 <= .5 or d2 <= .5 or d1 * d2 < 4.:
                    continue
                for top, face in ((False, lo), (True, hi)):
                    if abs(face[i][k] - face[j][k]) < .05 and (k, top) not in box[i][3] and (k, top) not in box[j][3]:
                        bad.append('%s | %s on %s=%.1f' % (box[i][0], box[j][0], 'xyz'[k], face[i][k]))
    return bad


def points(items):
    return np.concatenate([p for it in items for _, p in it['polys']])


def python_tris(items):
    out = {}
    for it in items:
        for slot, p in it['polys']:
            for k in range(1, len(p) - 1):
                if np.linalg.norm(np.cross(p[k] - p[0], p[k + 1] - p[0])) > 1e-7:
                    out.setdefault(slot, []).append(np.array([p[0], p[k], p[k + 1]]))
    return {k: np.array(v) for k, v in out.items()}


def tri_area(t):
    return float(.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum()) if len(t) else 0.


VIEWS = {'side': (np.array([1., 0, 0]), np.array([0, 0, 1.])), 'tail': (np.array([0, 1., 0]), np.array([0, 0, 1.])),
         'top': (np.array([1., 0, 0]), np.array([0, 1., 0])),
         'quarter': (K.nrm(np.array([.5, -.866, 0])), K.nrm(np.array([-.15, -.09, .98])))}


def mask(items, view, cell=8.):
    """orthographic silhouette (boolean image) of the parts along one of VIEWS, 8 cm cells, on a fixed 40 m canvas"""
    u, v = VIEWS[view]; im = Image.new('1', (500, 500), 0); d = ImageDraw.Draw(im)
    for it in items:
        for _, p in it['polys']:
            d.polygon([(250 + (q @ u) / cell, 250 - (q @ v) / cell) for q in p], fill=1)
    return np.asarray(im)


def checks(P, text, cx=None):
    out = []; add = lambda nm, ok, detail: out.append({'check': nm, 'ok': bool(ok), 'detail': detail})
    V4 = {nm: B.variant(P, loaded, near) for nm, loaded, near in B.VARIANTS}
    # 0 interface
    fns = re.findall(r'^static void (\w+)\(Metal& M(?:,bool Loaded,bool Near)?\)\{', text, re.M); code = re.sub(r'//[^\n]*', '', text)
    banned = [w for w in ('#include', 'namespace', 'NewObject', 'mount(', 'Register', 'Tick', 'UPROPERTY', 'UWidget', 'Owner', 'OrbitPier', 'TEXT(') if w in code]
    slots = sorted({it['slot'] for g in P.values() for it in g.items})
    add('interface: static void portLighter(Metal& M,bool Loaded,bool Near) and its four part functions only; nine existing slots; '
        'no header, namespace, component, text or runtime code',
        fns == ['lighterFrameNear', 'lighterFrameFar', 'lighterFreightNear', 'lighterFreightFar', 'portLighter'] and not banned and set(slots) <= set(K.SLOTS)
        and 'static void portLighter(Metal& M,bool Loaded,bool Near){' in text, {'functions': fns, 'banned_tokens': banned, 'slots': slots})
    # 1 envelope and feet
    bounds = {}; ok = True
    for nm, items in V4.items():
        p = points(items); bounds[nm] = {'min': np.round(p.min(0), 1).tolist(), 'max': np.round(p.max(0), 1).tolist()}
        ok &= bool(np.all(p.min(0) >= B.ENVELOPE[0] - 1e-6) and np.all(p.max(0) <= B.ENVELOPE[1] + 1e-6))
    low = sorted({it['tag'] for it in V4['loaded near'] if points([it])[:, 2].min() < -574.99})
    feet = sorted([round(float(q), 1) for q in it['solid'][1][:2]] for it in V4['empty far'] if it['tag'] == 'foot pad')
    add('envelope: every variant inside x -1650..1650, y -775..775, z -575..575; only the four foot pads reach z = -575', ok and low == ['foot pad'] and len(feet) == 4 and sum(it['tag'] == 'foot pad' and points([it])[:, 2].min() < -574.99 for it in V4['empty far']) == 4,
        {'geometry_bounds_cm': bounds, 'size_m': [round(float(q) / 100, 2) for q in (points(V4['loaded near']).max(0) - points(V4['loaded near']).min(0))],
         'parts_on_z_-575': low, 'foot_centres_xy': feet})
    # 2 support, 3 open ends
    res = {nm: graph(items, 'spine girder') for nm, items in V4.items()}
    alone = {k: graph(P[k].items, 'skid rail')[0] for k in ('freight_near', 'freight_far')}
    add('support: in every variant each part is chained by contact (<= 1 cm) to the spine girder; the freight rack is also one piece on its own',
        not any(r[0] for r in res.values()) and not any(alone.values()),
        {'parts': {nm: len(items) for nm, items in V4.items()}, 'floating': {nm: r[0][:20] for nm, r in res.items() if r[0]}, 'rack_alone': alone})
    add('edges: every open cone end is closed by a head, meets another cone at the same radius, or ends inside a part (no see-through tubes)',
        not any(r[1] for r in res.values()), {'exposed': {nm: r[1][:20] for nm, r in res.items() if r[1]}})
    # 4 flush
    fb = {nm: flush(items) for nm, items in V4.items()}
    add('faces: no two overlapping faces in one plane among axis-aligned parts (z-fighting)', not any(fb.values()), {nm: v[:20] for nm, v in fb.items() if v})
    # 5 load space
    lb = (np.array((LOAD[0] + LOAD[1]) / 2), np.eye(3), (LOAD[1] - LOAD[0]) / 2); intr = []; fr = {}
    for k in ('frame_near', 'frame_far'):
        intr += [name(it) for it in P[k].items if touch(as_obb(it['solid']), lb, eps=-1.)]
    for k in ('freight_near', 'freight_far'):
        p = points(P[k].items); fr[k] = [np.round(p.min(0), 1).tolist(), np.round(p.max(0), 1).tolist()]
    fits = all(np.all(np.array(v[0]) >= LOAD[0] - .01) and np.all(np.array(v[1]) <= LOAD[1] + .01) and abs(v[0][2] - B.TOE_TOP) < .01 and abs(v[1][2] - 150.) < .01 for v in fr.values())
    add('load: the freight rack stands on the seat pads (z = -376), ends under the twist locks (z = 150) and stays inside the load space '
        '14.0 x 8.4 x 5.26 m; no part of the lighter enters that space, so the load can be taken out or replaced', fits and not intr,
        {'freight_bounds_cm': fr, 'lighter_parts_inside_the_load_space': intr[:20], 'load_space_cm': [LOAD[0].tolist(), LOAD[1].tolist()]})
    # 6 variants
    tags = {nm: {it['tag'] for it in items} for nm, items in V4.items()}
    same = all([id(a) for a in V4[e]] == [id(a) for a in V4[l][:len(V4[e])]] for l, e in (('loaded near', 'empty near'), ('loaded far', 'empty far')))
    miss = {nm: sorted(set(CORE) - t) for nm, t in tags.items() if set(CORE) - t}
    add('variants: empty = loaded without the freight rack and nothing else; the whole cradle (shoulder beams, arms, toes, seat pads, sills, locks, shoes) '
        'and every main form and lamp are in all four', same and not miss and all('freight unit' not in tags[n] and 'skid rail' not in tags[n] for n in ('empty near', 'empty far')),
        {'missing': miss, 'near_only_part_kinds': sorted(tags['loaded near'] - tags['loaded far'])})
    # 7 far silhouette
    iou = {}
    for l, f in (('loaded near', 'loaded far'), ('empty near', 'empty far')):
        for v in VIEWS:
            a, b = mask(V4[l], v), mask(V4[f], v); iou['%s vs far, %s' % (l, v)] = round(float((a & b).sum() / (a | b).sum()), 4)
    add('far version: its silhouette matches the near one from the side, tail, top and a stern quarter (overlap >= 0.96), so it is not a cut-down block',
        min(iou.values()) >= .96, iou)
    # 8 open tail and visible load
    rear = {}
    for nm in ('loaded near', 'empty near'):
        m_ = mask(V4[nm], 'tail'); ys_, xs_ = np.nonzero(m_); rear[nm + ': share of its own tail-view rectangle that is covered'] = round(float(m_.sum() / ((np.ptp(ys_) + 1) * (np.ptp(xs_) + 1))), 3)
    cage = [it for it in V4['empty near'] if it['solid'][1][0] < -1050 or it['kind'] == 'pipe' and it['row'][0][0] < -1050]
    m_ = mask(cage, 'tail'); ys_, xs_ = np.nonzero(m_); rear['power cage alone (x < -10.5 m)'] = round(float(m_.sum() / ((np.ptp(ys_) + 1) * (np.ptp(xs_) + 1))), 3)
    side = {nm: int(mask(V4[nm], 'side')[250 - 12:250 + 47, 250 - 80:250 + 80].sum()) for nm in V4}          # window x -6.4..6.4 m, z -3.76..0.96 m
    seen = {'side-view cells covered inside the load window (of %d)' % (59 * 160): side}
    add('read: from dead astern the power cage leaves at least 25 % of its own outline open (the two nozzles and two tanks are most of what covers it); from the side the load window is at least 85 % covered when loaded '
        'and at most 30 % when empty, near and far alike',
        rear['power cage alone (x < -10.5 m)'] <= .75 and all(side[n] >= .85 * 59 * 160 for n in ('loaded near', 'loaded far')) and all(side[n] <= .30 * 59 * 160 for n in ('empty near', 'empty far')),
        dict(rear, **seen))
    # 9 human scale
    near = V4['loaded near']; z_of = lambda tag, k: sorted({round(float(points([it])[:, 2].max() if k else points([it])[:, 2].min()), 1) for it in near if it['tag'] == tag})
    door = [it['row'][4][2:4] for it in near if it['tag'] == 'cab door']; rungs = z_of('ladder rung', 0)
    pitch = sorted({round(b - a, 1) for a, b in zip(rungs, rungs[1:])})
    rails = {'gangway': max(z_of('gangway rail', 1)) - 2.5 - max(z_of('gangway deck', 1)), 'walkway': max(z_of('walkway rail', 1)) - 2.5 - max(z_of('walkway deck', 1))}
    units = sorted({tuple(np.round(points([it]).max(0) - points([it]).min(0), 1).tolist()) for it in near if it['tag'] == 'freight unit'})
    add('scale: cab door 90 x 200 cm, handrails 110 cm above their decks, ladder rungs 30 cm apart, one freight unit size',
        door == [B.DOOR] and all(abs(v - B.RAIL_H) < .01 for v in rails.values()) and pitch == [B.RUNG] and units == [B.CRATE],
        {'door_cm': door, 'handrail_centre_above_deck_cm': rails, 'rung_pitch_cm': pitch, 'rungs': len(rungs), 'freight_unit_cm': units,
         'freight_units': sum(it['tag'] == 'freight unit' for it in near), 'cab_cm': [490, 450, 310], 'drive_wheel_diameter_cm': 160})
    # 10 lights
    lamps = [(it['tag'], it['slot'], [round(float(q), 1) for q in np.sort(points([it]).max(0) - points([it]).min(0))[1:]]) for it in near if it['slot'] in ('Lamp', 'Frost')]
    add('light: emissive slots only on lamps, sills and the two thrust rings; nothing emissive larger than the 3.4 m windshield sill, no lit panels',
        all(l[2][0] <= 40. or l[0] == 'thrust light ring' for l in lamps) and {l[0] for l in lamps} <= {'docking lamp', 'work lamp over the load', 'berth lamp',
        'warm sill slope', 'warm sill under the windshield', 'eave light', 'beacon', 'thrust light ring'}, {'emissive_parts': len(lamps), 'kinds': sorted({'%s (%s)' % l[:2] for l in lamps})})
    if cx is None:
        return out
    # 11 compiled
    fn, slot, tri = cx['tris']; cmp_ = {}; same = True
    for i, (nm, _, _) in enumerate(B.VARIANTS):
        pt_ = python_tris(V4[nm])
        for s, sn in enumerate(K.SLOTS):
            ct = tri[(fn == i) & (slot == s)]; pt = pt_.get(sn, np.zeros((0, 3, 3)))
            if len(ct) or len(pt):
                da = abs(tri_area(ct) - tri_area(pt)) / max(1., tri_area(pt)); db = 9e9
                if len(ct) and len(pt):
                    db = max(np.abs(ct.reshape(-1, 3).min(0) - pt.reshape(-1, 3).min(0)).max(), np.abs(ct.reshape(-1, 3).max(0) - pt.reshape(-1, 3).max(0)).max())
                same &= len(ct) == len(pt) and da <= 2e-4 and db < .05
                cmp_['%s.%s' % (nm, sn)] = [int(len(ct)), int(len(pt)), round(tri_area(ct) / 1e4, 2), float('%.1e' % da), round(float(db), 3)]
    add('compiled: lighter.inl builds with the crossing73 Batch / Metal::pad under MSVC /W4 with shadow warnings as errors; portLighter run for the four '
        'variants gives the triangles of this model per slot (count, area, bounds)', same,
        {'slot: [compiled, model, m2, relative area difference, bounds difference cm]': cmp_, 'compiler_log': cx['log'].strip()})
    # 12 cost
    cost = {nm: int((fn == i).sum()) for i, (nm, _, _) in enumerate(B.VARIANTS)}
    add('cost: far versions at most 6 500 triangles; near versions at most 30 000', cost['loaded far'] <= 6500 and cost['loaded near'] <= 30000,
        {'triangles': cost, 'order_suggested': 'near 18 000..30 000, far about 6 000',
         'note': 'the near version is below the suggested band on purpose: at 55 m one pixel is 5.7 cm, and every part smaller than that was left out '
                 'rather than added to reach a number',
         'sections': 'nine existing slots, one Metal per lighter; no collision, no new material'})
    return out


def mutants(P, text):
    def one(nm, idx, mutate):
        Q = copy.deepcopy(P); t = mutate(Q, text) or text; res = checks(Q, t); return {'mutant': nm, 'caught': not res[idx]['ok']}
    def shift(g, tag, v, k=0):
        it = [i for i in g.items if i['tag'] == tag][k]; it['polys'] = [(s, p + v) for s, p in it['polys']]; s = it['solid']
        it['solid'] = (s[0], s[1] + v, s[2] + v, s[3]) if s[0] == 'seg' else ('obb', s[1] + v, s[2], s[3])
    def both(tag, v, kinds=('frame_near', 'frame_far')):
        def f(Q, t):
            for k in kinds:
                shift(Q[k], tag, np.asarray(v, float))
        return f
    def glow(Q, t):
        next(i for i in Q['frame_near'].items if i['tag'] == 'arm fairing')['slot'] = 'Lamp'
    def drop(Q, t):
        Q['frame_far'].items = [i for i in Q['frame_far'].items if i['tag'] != 'side sill']
    def blunt(Q, t):
        Q['frame_far'].items = [i for i in Q['frame_far'].items if not i['group'].startswith('cab')]
    return [one('a fifth function', 0, lambda Q, t: t + 'static void extra(Metal& M){\n}\n'), one('sensor head 5 m out to port', 1, both('sensor head', (0, -500, 0))),
            one('one foot pad lifted 10 cm', 1, both('foot pad', (0, 0, 10))), one('a drive wheel 2 m off its trolley', 2, both('drive wheel', (0, 0, -200))),
            one('thrust tie cut loose from the front frame', 3, both('thrust tie', (-60, 0, 0))),
            one('keel flange raised into the spine face', 4, both('spine girder', (0, 0, -12))),
            one('twist lock posts 20 cm too low', 5, lambda Q, t: [shift(Q[k], 'twist lock post', np.array([0, 0, -20.]), n) for k in ('frame_near', 'frame_far') for n in range(4)] and None),
            one('far version without the side sills', 6, drop), one('far version without the cab', 7, blunt), one('an arm fairing made emissive', 10, glow)]


def main():
    P = B.parts(); text = B.text(P); disk = open(os.path.join(OUT, 'lighter.inl'), encoding='utf-8', newline='').read()
    hp = json.load(open(os.path.join(OUT, 'hardpoints.json'), encoding='utf-8')); cx = CX.run()
    res = [{'check': 'regenerated: lighter_build.py reproduces lighter.inl byte for byte and hardpoints.json value for value',
            'ok': text == disk and hp == json.loads(json.dumps(B.hardpoints())), 'detail': {'bytes': len(disk.encode('utf-8'))}}]
    res += checks(P, text, cx); M = mutants(P, text)
    ok = all(r['ok'] for r in res) and all(m['caught'] for m in M)
    with open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'ticket': 'ZG-K01-FIRSTHAUL-LIGHTER-08', 'scope': 'author-side geometry and a non-engine MSVC build; not compiled in the engine, not seen in the client',
                   'passed': ok, 'checks': res, 'mutation_self_tests': M}, fh, ensure_ascii=False, indent=1)
    for r in res:
        print('PASS' if r['ok'] else 'FAIL', r['check'][:110])
        if not r['ok']:
            print('     ', json.dumps(r['detail'], ensure_ascii=False)[:2200])
    for m in M:
        print('caught' if m['caught'] else 'MISSED', m['mutant'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
