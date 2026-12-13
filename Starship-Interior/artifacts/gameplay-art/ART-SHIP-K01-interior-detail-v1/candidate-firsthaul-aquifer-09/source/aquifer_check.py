# ZG-K01-FIRSTHAUL-AQUIFER-09: measured checks of glasshouse.inl.  Run:  python -B -X utf8 aquifer_check.py
# Writes ../check_results.json and exits 1 on any failure. Author-side geometry only (no engine, no client).
# Parts are in UE cm (the drum() frame); the P1 station they stand on is aquifer_site.solids() in site metres.
import copy, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import aquifer_kit as K
import aquifer_site as S
import aquifer_build as B
import aquifer_cxx as CX

EPS = 1.0
SITE = lambda p: np.asarray(p, float)[..., [1, 0, 2]] / 100.
PROTECTED = ('StorageYard', 'Habitation', 'SolarWing', 'HangarLink', 'mirror')
# parts that are meant to bite into P1 (their seat) and how deep at most, metres; everything else <= 0.3
SEATS = {'girdle hoop': 1.1, 'cradle arc': 1.1, 'spoke socket': 3.6, 'kingpost clamp on the spoke': 3.6, 'hub lug': 2.2, 'bridge end plate': 2.7, 'riser bracket': 1.2,
         'head collar': 12.1, 'rim hatch box': .5, 'gallery deck': .2, 'fin shoe': 1.2, 'loop saddle': 1.0, 'ring tie': .5, 'tank drop': 1.4, 'tank valve': .4,
         'pump house': 2.3, 'pump house knee brace': 2.4, 'fill boom chord': .8, 'fill boom tie': .8, 'fill boom lacing': .8, 'riser gate stub': 2.4,
         'branch into the cradle': .4, 'kingpost': 1.8, 'pump house roof': 1.3, 'gangway arm chord': .9, 'gangway arm tie': .55, 'gangway arm lacing': .4, 'cradle leg': .3, 'step to the gallery': .5, 'fin boom': .5, 'thermal loop fitting': .35}
APPROACH = [(114., 1382., 47.), (102., 1072., 40.), (58., 507., 29.), (20., 319., 12.)]      # fitted camera positions, wheat75 range1250..range340
GAP = ((222., 300.), (-22., 53.))                                                         # open space between the two barrels, front view (x, z)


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
    return '%s (%s)' % (it['tag'], it['group'])


def samples(it):
    """site-metre points of one part: every vertex, every face centre, the middle of the solid"""
    P = [p for _, p in it['polys']] + [np.array([p.mean(0)]) for _, p in it['polys']] + [np.array([as_obb(it['solid'])[0]])]
    return SITE(np.concatenate(P))


def ue_obb(s):
    return np.asarray(s[1])[[1, 0, 2]] * 100., np.asarray(s[2])[:, [1, 0, 2]], np.asarray(s[3]) * 100.


def seating(items):
    """-> (per part: deepest bite into any P1 solid in metres and that solid's name)"""
    sol = S.solids(); out = []
    for it in items:
        P = samples(it); best = (-1e9, '')
        for nm, s in sol:
            d = float(S.depth(s, P).max())
            if d > best[0]:
                best = (d, nm)
        out.append(best)
    return out


def graph(items, seat):
    """-> (parts not chained by contact to a part that sits on P1, open cone ends that nothing closes)"""
    Sx = [as_obb(it['solid']) for it in items]; n = len(Sx)
    lo = np.array([aabb(o)[0] for o in Sx]) - EPS; hi = np.array([aabb(o)[1] for o in Sx]) + EPS
    near = [np.nonzero(np.all((lo <= hi[i]) & (hi >= lo[i]), axis=1))[0] for i in range(n)]
    adj = [[j for j in near[i] if j != i and touch(Sx[i], Sx[j])] for i in range(n)]
    seen = {i for i in range(n) if seat[i][0] > -.02}; todo = list(seen)
    while todo:
        for j in adj[todo.pop()]:
            if j not in seen:
                seen.add(j); todo.append(j)
    floating = [name(items[i]) for i in range(n) if i not in seen]
    ends = [(i, e, r) for i, it in enumerate(items) if it['kind'] == 'pipe' for e, r in ((it['row'][0], it['row'][2]), (it['row'][1], it['row'][3]))]
    sol = S.solids(); exposed = []
    for i, e, r in ends:
        if r <= 3.:
            continue
        if any(j != i and np.linalg.norm(e - f) <= 1. and abs(r - q) <= 1. for j, f, q in ends):
            continue
        c, A, h = Sx[i]
        for p in [e] + [e + A[0] * r * .7 * q + A[1] * r * .7 * w for q in (-1, 1) for w in (-1, 1)]:
            if not any(inside(p, Sx[j]) for j in near[i] if j != i) and max(float(S.depth(s, SITE(p)[None])[0]) for _, s in sol) < -.01:
                exposed.append('%s at site %s' % (name(items[i]), np.round(SITE(p), 1).tolist())); break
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
                        bad.append('%s | %s on ue %s=%.1f' % (box[i][0], box[j][0], 'xyz'[k], face[i][k]))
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


VIEWS = {'front (along the drum axes, what arriving traffic sees)': (np.array([-1., 0, 0]), np.array([0, 0, 1.])), 'side (from the hangar)': (np.array([0, 1., 0]), np.array([0, 0, 1.])),
         'top': (np.array([1., 0, 0]), np.array([0, 1., 0]))}
CTR = np.array([215., 15., 25.])


def mask(polys, view, cell=.5, size=900):
    """orthographic silhouette of site-metre polygons, half-metre cells, 450 m canvas centred on the works"""
    u, v = VIEWS[view]; im = Image.new('1', (size, size), 0); d = ImageDraw.Draw(im)
    for p in polys:
        q = p - CTR; d.polygon([(size / 2 + (a @ u) / cell, size / 2 - (a @ v) / cell) for a in q], fill=1)
    return np.asarray(im)


def seg_dist(P, a, b):
    ab = b - a; t = np.clip((P - a) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(P - a - np.outer(t, ab), axis=1)


def checks(fn, text, cx=None):
    out = []; add = lambda nm, ok, detail: out.append({'check': nm, 'ok': bool(ok), 'detail': detail})
    items = fn.items; P = SITE(points(items))
    # 0 interface
    fns = re.findall(r'^static \w+ (\w+)\(', text, re.M); code = re.sub(r'//[^\n]*', '', text)
    banned = [w for w in ('#include', 'namespace', 'NewObject', 'mount(', 'Register', 'Tick', 'UPROPERTY', 'UWidget', 'Owner', 'OrbitPier', 'TEXT(', 'drum(', 'plant(') if w in code] + (['struct at file level'] if re.search(r'^struct ', code, re.M) else [])
    slots = sorted({s for it in items for s, _ in it['polys']})
    add('interface: one function, static void aquifer(Metal& M); nine existing slots; no header, namespace, struct, component, text or runtime code; '
        'OrbitPier, drum and plant are neither redefined nor called', fns == ['aquifer'] and not banned and set(slots) <= set(K.SLOTS) and 'static void aquifer(Metal& M){' in text,
        {'functions': fns, 'banned_tokens': banned, 'slots': slots})
    # 1 scope
    lo, hi = S.YARD_KEEP; yard = ('obb', (lo + hi) / 2, np.eye(3), (hi - lo) / 2); near = {}
    prot = [(nm, ue_obb(s)) for nm, s in S.solids() if s[0] == 'obb' and any(k in nm for k in PROTECTED)]
    for it in items:
        o = as_obb(it['solid'])
        for nm, q in prot:
            if touch(o, q, eps=100.):
                near.setdefault(nm, set()).add(it['tag'])
    add('scope: nothing below site x 95 m (hangar side); every part at least 1 m clear of the yard block (deck, stacks, YARD-05 dress), its crane and link truss, '
        'the habitation link, the solar boom, the hangar link and the four mirrors with their struts', float(P[:, 0].min()) >= S.HANGAR_SIDE_X and not near,
        {'bounds_site_m': [np.round(P.min(0), 2).tolist(), np.round(P.max(0), 2).tolist()], 'size_m': np.round(P.max(0) - P.min(0), 1).tolist(),
         'closer_than_1_m': {k: sorted(v) for k, v in near.items()}})
    # 2 seats
    seat = seating(items); deep = {}; table = {}
    for it, (d, nm) in zip(items, seat):
        if d > -.02:
            k = '%s -> %s' % (it['tag'], nm.split(' (')[0]); table[k] = max(table.get(k, 0.), round(d, 2))
        if d > SEATS.get(it['tag'], .3):
            deep[name(it) + ' -> ' + nm] = round(d, 2)
    add('seats: a part enters P1 geometry only where it is declared to sit on it, and no deeper than declared (hoops and saddles 1.1 m into the barrel skin zone, '
        'lugs and plates into the hub, collars into the end plugs); every other part stays out (<= 0.3 m)', not deep,
        {'too_deep': dict(list(deep.items())[:30]), 'deepest_bite_m_by_part_and_host': dict(sorted(table.items()))})
    # 3 support, 4 open ends
    fl, ex = graph(items, seat)
    add('support: every part is chained by contact (<= 1 cm) to a part seated on the hub, a drum or a tank', not fl,
        {'parts': len(items), 'seated_on_P1': sum(d > -.02 for d, _ in seat), 'floating': sorted(set(fl))[:30]})
    add('edges: every open cone end is closed by a head, meets another cone at the same radius, or ends inside a part or inside P1 (no see-through tubes)', not ex, {'exposed': ex[:30]})
    # 5 flush
    fb = flush(items); add('faces: no two overlapping faces in one plane among axis-aligned parts (z-fighting)', not fb, {'coplanar': fb[:30]})
    # 6 light path and open spacing
    shade = {}
    for k, d in S.DRUMS.items():
        up, lat = (S.Z, S.X) if k == 'A' else (S.X, S.Z); R, hl = d['R'], d['hl']
        for e in (-1, 1):
            box = ue_obb(('obb', d['c'] + S.Y * e * (hl + 24.) + up * (14. + (R - 2.) / 2), np.array([lat, S.Y, up]), np.array([R, 21., (R - 2.) / 2])))
            hit = sorted({it['tag'] for it in items if touch(as_obb(it['solid']), box, eps=-1.)})
            if hit:
                shade['%s %s' % (k, 'front' if e > 0 else 'rear')] = hit
    polys = [SITE(p) for it in items for _, p in it['polys']]; fv = next(iter(VIEWS)); m_new = mask(polys, fv)
    x0, x1 = sorted(450 - (np.array(GAP[0]) - CTR[0]) / .5); z0, z1 = sorted(450 - (np.array(GAP[1]) - CTR[2]) / .5)
    win = m_new[int(z0):int(z1), int(x0):int(x1)]; gap = round(float(win.mean()), 3)
    add('light and spacing: nothing stands in the four light boxes between a mirror and its drum end (42 m deep, from 14 m off the axis to the rim, mirror side); '
        'seen from the front, the open space between the two barrels stays at least 85 % open', not shade and gap <= .15,
        {'parts_in_a_light_box': shade, 'share_of_the_gap_covered_from_the_front': gap, 'gap_window_site_xz_m': GAP})
    # 7 manoeuvring space
    path = np.array(APPROACH); dist = min(float(seg_dist(P, a, b).min()) for a, b in zip(path, path[1:]))
    add('manoeuvring: the fitted approach line (range1250 to range340) passes at least 150 m from every part; nothing was added on the hangar side of site x 140 m',
        dist >= 150. and float(P[:, 0].min()) >= 140., {'closest_part_to_the_approach_line_m': round(dist, 1), 'lowest_site_x_m': round(float(P[:, 0].min()), 2),
                                                       'note': 'approach line fitted by eye to four wheat75 frames, not read from the client'})
    # 8 human scale
    doors = sorted({tuple(round(float(q), 1) for q in it['row'][4][2:4]) for it in items if it['kind'] == 'pad' and it['tag'].endswith(('door', 'module hatch'))})
    posts = sorted({round(float(2 * as_obb(it['solid'])[2].max()), 0) for it in items if it['tag'].endswith('rail post')})
    rz = sorted(round(float(it['solid'][1][2]), 1) for it in items if it['tag'] == 'silo ladder rung'); pitch = sorted({round(b - a, 1) for a, b in zip(rz, rz[1:])})
    add('scale: doors and hatches 90 x 200 cm, handrail posts 110..112 cm, ladder rungs 30 cm apart', {tuple(sorted(d)) for d in doors} == {(90., 200.)} and all(110 <= p <= 112 for p in posts) and pitch == [30.],
        {'doors_cm': doors, 'doors': sum(it['tag'].endswith(('door', 'module hatch')) for it in items), 'rail_post_cm': posts, 'rail_posts': sum(it['tag'].endswith('rail post') for it in items),
         'rung_pitch_cm': pitch, 'rungs': len(rz)})
    # 9 lights
    lamps = [(it['tag'], round(float(np.ptp(np.concatenate([p for _, p in it['polys']]), axis=0).max()), 1)) for it in items if any(s in ('Lamp', 'Frost', 'Mark') for s, _ in it['polys'])]
    add('light: emissive slots only on small lamps, one pump-house window and docking lights; nothing emissive longer than 1.7 m, no lit strips or panels',
        all(l[1] <= 170. for l in lamps) and len(lamps) <= 60, {'emissive_parts': len(lamps), 'longest_cm': max(l[1] for l in lamps), 'kinds': sorted({l[0] for l in lamps})})
    # 10 silhouette
    ctx = S.context()[0]; sil = {}
    for v in VIEWS:
        a, b = mask(list(ctx), v), mask(polys, v); sil[v] = {'station_today_m2': int(a.sum() * .25), 'added_outside_it_m2': int((b & ~a).sum() * .25), 'new_parts_m2': int(b.sum() * .25)}
    add('silhouette: against the stand-in of today\'s station the works add at least 400 m2 of new outline from the front and 2 500 m2 from the side '
        '(orthographic, half-metre cells; a measure of how much there is to see, not of how it looks)',
        sil[fv]['added_outside_it_m2'] >= 400 and sil['side (from the hangar)']['added_outside_it_m2'] >= 2500, sil)
    if cx is None:
        return out
    # 11 compiled
    slot, tri = cx['tris']; cmp_ = {}; same = True; pt_ = python_tris(items)
    for s, sn in enumerate(K.SLOTS):
        ct = tri[slot == s]; pt = pt_.get(sn, np.zeros((0, 3, 3)))
        if len(ct) or len(pt):
            da = abs(tri_area(ct) - tri_area(pt)) / max(1., tri_area(pt)); db = 9e9
            if len(ct) and len(pt):
                db = max(np.abs(ct.reshape(-1, 3).min(0) - pt.reshape(-1, 3).min(0)).max(), np.abs(ct.reshape(-1, 3).max(0) - pt.reshape(-1, 3).max(0)).max())
            same &= len(ct) == len(pt) and da <= 2e-4 and db < .05
            cmp_[sn] = [int(len(ct)), int(len(pt)), round(tri_area(ct) / 1e4, 1), float('%.1e' % da), round(float(db), 3)]
    add('compiled: glasshouse.inl builds with the crossing75 Batch / Metal::pad under MSVC /W4 with shadow warnings as errors; aquifer() gives the triangles of this model '
        'per slot (count, area, bounds)', same, {'slot: [compiled, model, m2, relative area difference, bounds difference cm]': cmp_, 'compiler_log': cx['log'].strip()})
    # 12 cost
    n = int(len(tri)); used = sorted({K.SLOTS[s] for s in set(slot.tolist())})
    add('cost: at most 30 000 triangles in one Metal (at most nine sections), no collision, no new material', n <= 30000 and len(used) <= 9,
        {'triangles': n, 'sections': used, 'parts': len(items), 'by_group': B.manifest(fn)['groups']})
    return out


def mutants(fn, text):
    def one(nm, idx, mutate):
        Q = copy.deepcopy(fn); t = mutate(Q, text) or text; res = checks(Q, t); return {'mutant': nm, 'caught': not res[idx]['ok']}
    def shift(tag, v, k=0, group=None):
        def f(Q, t):
            it = [i for i in Q.items if i['tag'] == tag and (group is None or i['group'] == group)][k]; d = np.asarray(v, float)[[1, 0, 2]] * 100.
            it['polys'] = [(s, p + d) for s, p in it['polys']]; s = it['solid']
            it['solid'] = (s[0], s[1] + d, s[2] + d, s[3]) if s[0] == 'seg' else ('obb', s[1] + d, s[2], s[3])
            if it['kind'] == 'pipe':
                r = list(it['row']); r[0] = r[0] + d; r[1] = r[1] + d; it['row'] = tuple(r)
        return f
    def glow(Q, t):
        it = next(i for i in Q.items if i['tag'] == 'fin panel'); it['polys'] = [('Lamp', p) for _, p in it['polys']]
    return [one('a second function', 0, lambda Q, t: t + 'static void extra(Metal& M){\n}\n'), one('fill head moved 40 m into the yard', 1, shift('fill head', (40, 30, 60))),
            one('a buffer silo sunk 6 m into the hub side', 2, shift('buffer silo', (-22, 0, 0))), one('a stay moved 200 m off its lugs', 3, shift('stay', (0, 0, 200.), group='A: pylons')),
            one('a tank drop pulled 3 m off its ring', 4, shift('tank drop', (0, 0, -3.))), one('a rim hatch box lifted into the mirror light', 6, shift('rim hatch box', (0, 0, 60.), group='A: front end works')),
            one('a fin panel made emissive', 9, glow)]


def main():
    fn = B.build(); text = B.text(fn); disk = open(os.path.join(OUT, 'glasshouse.inl'), encoding='utf-8', newline='').read()
    mf = json.load(open(os.path.join(OUT, 'manifest.json'), encoding='utf-8')); cx = CX.run()
    res = [{'check': 'regenerated: aquifer_build.py reproduces glasshouse.inl byte for byte and manifest.json value for value',
            'ok': text == disk and mf == json.loads(json.dumps(B.manifest(fn))), 'detail': {'bytes': len(disk.encode('utf-8'))}}]
    res += checks(fn, text, cx); M = mutants(fn, text)
    ok = all(r['ok'] for r in res) and all(m['caught'] for m in M)
    with open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'ticket': 'ZG-K01-FIRSTHAUL-AQUIFER-09', 'scope': 'author-side geometry against a hand-copied stand-in of the P1 station, and a non-engine MSVC build; '
                   'not compiled in the engine, not seen in the client', 'passed': ok, 'checks': res, 'mutation_self_tests': M}, fh, ensure_ascii=False, indent=1)
    for r in res:
        print('PASS' if r['ok'] else 'FAIL', r['check'][:110])
        if not r['ok']:
            print('     ', json.dumps(r['detail'], ensure_ascii=False)[:2600])
    for m in M:
        print('caught' if m['caught'] else 'MISSED', m['mutant'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
