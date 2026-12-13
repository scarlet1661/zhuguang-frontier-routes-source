# ZG-K01-FIRSTHAUL-YARD-05: compact test of the delivered yard.inl against the P1 data it dresses.
# Run:  python -B -X utf8 yard_check.py [path to ART-WORLD-02-near-stations-v1]   -> ../check_results.json, exit 1 on any failure
# Reads yard.inl itself (not the generator's memory), so what is tested is what is embedded. Reads P1 data only.
import copy, itertools, json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
W02 = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(OUT, '..', '..', 'ART-WORLD-02-near-stations-v1'))
ALLOWED = ['Seal', 'HardSteel', 'Primer', 'Porcelain', 'Edge']
OPEN = {0: None, 1: '-y', 2: '+y', 3: '-x', 4: '+x', 5: '-z', 6: '+z'}          # UE face code -> site face
EMB, TOL = 0.02, 0.12
CAM = lambda port: np.array([30.0, port + 40.0, 5.0]); FOCAL = 1675.0           # pilot seat estimated from market47 launch46..50


def site(v):
    return np.array([v[1], v[0], v[2]], float) / 100.0


def parse(text):
    prims, group = [], ''
    for line in text.splitlines():
        m = re.match(r'\s*// (\S+)$', line)
        if m and line.startswith('        //'):
            group = m.group(1); continue
        m = re.match(r'\s*\{(\w+),(\d),\{(-?\d+),(-?\d+),(-?\d+)\},\{(-?\d+),(-?\d+),(-?\d+)\}\}, // (.*)$', line)
        if m:
            g = m.groups(); a, b = site([int(x) for x in g[2:5]]), site([int(x) for x in g[5:8]])
            prims.append(dict(kind='slab', mat=g[0], open=OPEN[int(g[1])], c=(a + b) / 2, A=np.eye(3), h=np.abs(b - a) / 2, group=group, name=g[8]))
            continue
        m = re.match(r'\s*\{(\w+),\{([^}]*)\},\{([^}]*)\},\{([^}]*)\},\{([^}]*)\}\}, // (.*)$', line)
        if m:
            f = lambda s: [float(x.rstrip('f')) for x in s.split(',')]
            c = site(f(m.group(2))); ax = site(f(m.group(3))) * 100; sd = site(f(m.group(4))) * 100; h = np.array(f(m.group(5))) / 100
            up = np.cross(ax, sd)
            prims.append(dict(kind='strut', mat=m.group(1), open=None, c=c, A=np.array([sd, up, ax]), h=h, group=group, name=m.group(6)))
    return prims


def corners(p):
    return np.array([p['c'] + sx * p['h'][0] * p['A'][0] + sy * p['h'][1] * p['A'][1] + sz * p['h'][2] * p['A'][2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])


def gap(pa, pb, extra=()):
    """largest separation over the SAT axes (> 0: apart by at least that much; <= 0: overlapping / touching)"""
    ax = list(pa.get('A', [])) + list(pb.get('A', [])) + list(extra)
    if 'A' in pa and 'A' in pb:
        ax += [np.cross(i, j) for i in pa['A'] for j in pb['A']]
    ca, cb = pa.get('pts', None), pb.get('pts', None)
    ca = corners(pa) if ca is None else ca; cb = corners(pb) if cb is None else cb
    best = -1e9
    for a in ax:
        n = np.linalg.norm(a)
        if n < 1e-9:
            continue
        a = a / n; u, v = ca @ a, cb @ a
        best = max(best, u.min() - v.max(), v.min() - u.max())
    return best


def inside(pt, p, tol=TOL):
    if 'cyl' in p:
        x, y, r, z0, z1 = p['cyl']; return math.hypot(pt[0] - x, pt[1] - y) <= r + tol and z0 - tol <= pt[2] <= z1 + tol
    l = (pt - p['c']) @ p['A'].T
    return bool(np.all(np.abs(l) <= p['h'] + tol))


# ---------------------------------------------------------------- P1 facts
def p1():
    col = json.load(open(os.path.join(W02, 'staging-p1', 'data', 'collision_meadow.json'), encoding='utf-8'))['proposals']
    asm = json.load(open(os.path.join(W02, 'staging-p1', 'data', 'assembly.json'), encoding='utf-8'))
    bounds = np.array(next(u for u in asm['units'] if u['unit'] == 'SM_W02_Meadow_StorageYard')['lods'][0]['boundsSiteM'])
    tris = next(u for u in asm['units'] if u['unit'] == 'SM_W02_Meadow_StorageYard')['lods'][0]['triangles']
    yard, foreign = {}, []
    for q in col:
        if q['shape'] == 'box':
            x = np.array(q['axisX']); z = np.array(q['axisZ']); o = dict(c=np.array(q['centre']), A=np.array([x, np.cross(z, x), z]), h=np.array(q['half']))
        else:
            pts = np.array(q['pointsSiteM']); nm = [np.cross(pts[b] - pts[a], pts[c] - pts[a]) for a, b, c in q.get('hullFaces', [])]
            o = dict(pts=pts, normals=nm)
        o['id'] = q['piece'] + '/' + q['elementId']
        if q['piece'] == 'GreenhouseB_Mirrors':                          # apron52: lower mirror frame and stays turned 90 deg about the drum axis
            turn = lambda v: np.array([v[2], v[1], -v[0]])               # x' = 245 + (z + 55) + 2.6, y' = y, z' = -55 - (x - 245)
            o['c'] = turn(o['c'] - (245.0, 0, -55.0)) + (247.6, 0, -55.0); o['A'] = np.array([turn(a) for a in o['A']])
        (yard.setdefault(q['elementId'], o) if q['piece'] == 'StorageYard' else foreign.append(o))
    return yard, foreign, bounds, tris


SX = [181.0 + 12 * i for i in range(5)]; SY = [97.0, 113.0]; HX, HY = 5.6, 6.5; ZB = [-24.82 + 7.18 * l for l in range(3)]
TOP, FLOOR = ZB[2] + 7.15, -24.8


def substrate(yard, fail):
    """P1 solids of the yard as boxes; the constants used by yard_build are asserted against the collision data here"""
    S = []
    d = yard['deck']
    if not (np.allclose(d['c'], (205, 105, -26)) and np.allclose(d['h'], (30, 18, 1.2))):
        fail('deck constants differ from collision_meadow.json')
    S.append(dict(id='deck', c=d['c'], A=np.eye(3), h=d['h']))
    for k in ('post_175_87', 'post_175_123', 'post_235_87', 'post_235_123', 'rail_87', 'rail_123', 'crane_boom', 'crane_hook', 'greenhouse_bracket'):
        S.append(dict(id=k, c=yard[k]['c'], A=yard[k]['A'], h=yard[k]['h']))
    for i, sx in enumerate(SX):
        for j, sy in enumerate(SY):
            q = yard['stack_%d_%d' % (i, j)]
            if np.abs(q['c'] - (sx, sy, (ZB[0] + 0.05 + TOP) / 2)).max() > 0.03 or np.abs(q['h'] - (HX, HY, (TOP - ZB[0] - 0.05) / 2)).max() > 0.08:
                fail('stack %d %d constants differ from collision_meadow.json' % (i, j))
            for l in range(3):
                S.append(dict(id='box_%d_%d_%d' % (i, j, l), c=np.array([sx, sy, ZB[l] + 3.6]), A=np.eye(3), h=np.array([HX, HY, 3.55])))
    cb = yard['crane_base']['pts']; S.append(dict(id='crane_base', cyl=(235.0, 123.0, 2.0, cb[:, 2].min(), cb[:, 2].max())))
    a, b = np.array([175.0, 87.0, -10.0]), np.array([173.6, 21.0, -10.0]); dd = b - a; ax = dd / np.linalg.norm(dd)
    u = np.array([ax[1], -ax[0] - ax[2], ax[1]]); u /= np.linalg.norm(u); v = np.cross(ax, u); tp = yard['link_truss']['pts']
    for k in (u + v, -u + v, -u - v, u - v):
        S.append(dict(id='chord', c=(a + b) / 2 + k * 2.5, A=np.array([u, v, ax]), h=np.array([0.3, 0.3, np.linalg.norm(dd) / 2])))
        if gap(S[-1], dict(pts=tp)) > 0 or np.abs(corners(S[-1]) @ u).max() > np.abs(tp @ u).max() + 0.01:
            fail('truss chord differs from collision_meadow.json')
    S.append(dict(id='hub', cyl=(165.0, 15.0, 11.5, -26.0, 6.0)))
    return S


# ---------------------------------------------------------------- tests
def run(prims, yard, foreign, bounds, quiet=False):
    F, R = [], {}
    fail = lambda s: F.append(s)
    S = substrate(yard, fail)
    for p in prims:
        if p['mat'] not in ALLOWED:
            fail('slot %s on %s' % (p['mat'], p['name']))
    # skins: on a P1 face, inside one face where it claims to be, layered apart
    planes = {('+y', 123.0): 'deck', ('-y', 87.0): 'deck', ('+x', 235.0): 'deck', ('-x', 175.0): 'deck', ('+y', SY[1] + HY): 'row', ('-y', SY[0] - HY): 'row', ('+y', SY[0] + HY): 'row', ('-y', SY[1] - HY): 'row',
              ('-x', SX[0] - HX): 'end', ('+x', SX[4] + HX): 'end', ('+z', TOP): 'roof'}
    skins = []
    for p in prims:
        if p['open'] is None:
            continue
        ax = 'xyz'.index(p['open'][1]); s = -1 if p['open'][0] == '-' else 1                 # open face looks back at the solid
        back = p['c'][ax] + s * p['h'][ax]; front = p['c'][ax] - s * p['h'][ax]; face = ('-' if s > 0 else '+') + 'xyz'[ax]
        key = next((k for k in planes if k[0] == face and abs(back - s * EMB - k[1]) < 0.011), None)   # seated 2 cm inside the solid
        if key is None:
            fail('skin %s (%s) is not seated on a P1 face' % (p['name'], p['group'])); continue
        proud = abs(front - key[1]); o = [i for i in range(3) if i != ax]
        lo, hi = p['c'] - p['h'], p['c'] + p['h']; kind = planes[key]; p['proud'] = proud
        frame = p['name'] in ('cell guide', 'corner guide', 'tier beam', 'top beam')        # the rack frame has real depth
        if not 0.06 <= proud <= (1.05 if frame and kind == 'row' else 0.36):
            fail('skin %s stands %.3f m off its face' % (p['name'], proud))
        if kind in ('row', 'end', 'roof'):
            n = p['name']; single = n.startswith(('door panel', 'lock bar', 'latch box', 'side panel', 'side rib', 'roof sheet', 'door seam'))
            boxes =[q for q in S if q['id'].startswith('box_') and abs((q['c'][ax] + (1 if face[0] == '+' else -1) * q['h'][ax]) - key[1]) < 1e-6]
            hit = [q for q in boxes if all(min(hi[i], q['c'][i] + q['h'][i]) - max(lo[i], q['c'][i] - q['h'][i]) > 0.05 for i in o)]
            within = [q for q in hit if all(lo[i] >= q['c'][i] - q['h'][i] - 1e-6 and hi[i] <= q['c'][i] + q['h'][i] + 1e-6 for i in o)]
            if single and len(within) != 1:
                fail('%s (%s) does not lie inside one container face' % (n, p['group']))
            if not hit:
                fail('%s (%s) covers no container face' % (n, p['group']))
            if n == 'cell guide' and len({q['id'].split('_')[1] for q in hit}) != 2:
                fail('cell guide does not lap two stacks')
            if n == 'tier beam' and min(abs(p['c'][2] - (ZB[l] + 0.01)) for l in (1, 2)) > 0.05:
                fail('tier beam is off the tier joint')
            env = [(min(q['c'][i] - q['h'][i] for q in boxes), max(q['c'][i] + q['h'][i] for q in boxes)) for i in o]
            for k, i in enumerate(o):
                if lo[i] < env[k][0] - 0.36 or hi[i] > env[k][1] + 0.36:
                    fail('%s (%s) overhangs the stacks' % (n, p['group']))
        else:
            d = yard['deck']
            for i in o:
                if lo[i] < d['c'][i] - d['h'][i] - 0.06 or hi[i] > d['c'][i] + d['h'][i] + 0.06:
                    fail('%s overhangs the deck edge' % p['name'])
        skins.append((key, o, lo, hi, proud, p))
    for a, b in itertools.combinations(skins, 2):
        if a[0] == b[0] and all(min(a[3][i], b[3][i]) - max(a[2][i], b[2][i]) > 1e-6 for i in a[1]) and abs(a[4] - b[4]) < 0.055:
            fail('skins %s / %s share a plane (%s)' % (a[5]['name'], b[5]['name'], a[5]['group']))
    R['skins'] = len(skins)
    # cargo: every container face on the two rack sides reads as a box. Either dressed (one door panel) or left
    # bare so the P1 paint shows, and then it carries its own door hardware and nothing covers it. Never an empty cell.
    bare = {}
    for face, yf, j in (('+y', SY[1] + HY, 1), ('-y', SY[0] - HY, 0)):
        on = [(k, lo, hi, p) for k, o, lo, hi, pr, p in skins if k == (face, yf)]
        for i, sx in enumerate(SX):
            for l in range(3):
                inb = [p['name'].split(' ')[0] + ' ' + p['name'].split(' ')[1] for k, lo, hi, p in on
                       if lo[0] >= sx - HX - 1e-6 and hi[0] <= sx + HX + 1e-6 and lo[2] >= ZB[l] and hi[2] <= ZB[l] + 7.2]
                panel, bars, latch = inb.count('door panel'), inb.count('lock bar'), inb.count('latch box')
                colour = ('amber', 'green', 'rust')[(i + j + l) % 3]
                if panel == 1 and bars <= 2:
                    continue
                if panel:
                    fail('cell %s %d.%d is dressed twice or carries bare-cell hardware' % (face, i, l))
                elif bars < 4 or latch != 1:
                    fail('bare cell %s %d.%d has no door hardware: it would read as a hole' % (face, i, l))
                elif colour == 'green' or i in (0, 4):
                    fail('bare cell %s %d.%d shows %s / an end stack' % (face, i, l, colour))
                else:
                    bare.setdefault(face, []).append('%d.%d %s' % (i, l, colour))
        if not 3 <= len(bare.get(face, [])) <= 5:
            fail('rack %s shows %d bare containers, wanted 3 to 5 of 15' % (face, len(bare.get(face, []))))
    R['bareP1Containers'] = bare
    # boom: the P1 amber must stay open beyond the root. Covered share of the run from 20 m to the head block.
    piv, tip = np.array([235.0, 123.0, 13.6]), np.array([195.0, 165.0, 24.0]); bl = float(np.linalg.norm(tip - piv)); bax = (tip - piv) / bl
    cov = 0.0
    for p in prims:
        if p['group'] == 'crane' and p['kind'] == 'strut' and abs(float(p['A'][2] @ bax)) > 0.999 and np.linalg.norm(np.cross(p['c'] - piv, bax)) < 0.2:
            s = float((p['c'] - piv) @ bax); cov += max(0.0, min(s + p['h'][2], 57.0) - max(s - p['h'][2], 20.0))
    R['outerBoomCoveredShare'] = round(cov / 37.0, 3)
    if cov / 37.0 > 0.08:
        fail('%.0f %% of the outer boom is cased: the amber no longer separates from the background' % (cov / 0.37))
    # closed members: every one reaches P1 structure, both ends of every strut bear on something
    closed = [p for p in prims if p['open'] is None]
    solid = lambda p, q: ('cyl' in q and any(inside(c, q, 0.0) for c in list(corners(p)) + [p['c']])) or ('cyl' not in q and gap(p, q) <= 0.0)
    rooted = [any(solid(p, q) for q in S) for p in closed]; grew = True
    while grew:
        grew = False
        for i, p in enumerate(closed):
            if not rooted[i] and any(rooted[k] and gap(p, closed[k]) <= 0.0 for k in range(len(closed)) if k != i):
                rooted[i] = grew = True
    for p, ok in zip(closed, rooted):
        if not ok:
            fail('%s (%s) is not connected to the P1 structure' % (p['name'], p['group']))
    ends = 0
    for p in closed:
        if p['kind'] != 'strut' or p['h'][2] < 2 * max(p['h'][0], p['h'][1]):
            continue
        for s in (-1, 1):
            e = p['c'] + s * p['h'][2] * p['A'][2]; ends += 1
            if not any(inside(e, q) for q in S + [r for r in prims if r is not p]):
                fail('%s (%s) end at %s bears on nothing' % (p['name'], p['group'], np.round(e, 2).tolist()))
    R['closedMembers'] = len(closed); R['strutEndsChecked'] = ends
    # neighbours: greenhouse, mirrors, hub, habitation ... (everything that is not StorageYard)
    # A piece that hugs a P1 solid (skin, kerb, post sleeve or shoe) may share an overlap that solid already has with a
    # neighbour's proxy; it is listed, not hidden. Free members may touch nothing but the hub root.
    own = lambda p: [q for q in S if 'cyl' not in q and q['id'].startswith(('box_', 'deck', 'post_')) and gap(p, q) <= 0.0]
    hugs = lambda p: p['open'] is not None or p['name'].split()[0] in ('kerb', 'sleeve', 'shoe')
    inherited, root, least = set(), set(), {}
    box = lambda o: (lambda c: (c.min(0), c.max(0)))(o['pts'] if 'pts' in o else corners(o))
    fb = [box(q) for q in foreign]
    for p in prims:
        plo, phi = box(p)
        for q, (qlo, qhi) in zip(foreign, fb):
            if np.maximum(plo - qhi, qlo - phi).max() > 25.0:
                continue
            g = gap(p, q, q.get('normals', ()))
            piece = q['id'].split('/')[0]
            if not hugs(p):
                least[piece] = min(least.get(piece, 1e9), g)
            if g > 0:
                continue
            if piece == 'Hub' and p['name'] in ('chord casing', 'hub shoe', 'root kicker'):
                root.add(p['name'])
            elif hugs(p) and any(gap(b, q, q.get('normals', ())) <= 0 for b in own(p)):
                inherited.add('%s %s <- %s' % (p['group'], p['name'], q['id']))
            else:
                fail('%s (%s) runs into %s' % (p['name'], p['group'], q['id']))
    R['hubRootContacts'] = sorted(root); R['inheritedFromP1'] = sorted(inherited)
    R['freeMemberClearanceM'] = {k: round(v, 2) for k, v in sorted(least.items()) if k != 'Hub'}
    # silhouette, lane, visible size
    allc = np.vstack([corners(p) for p in prims]); over = np.maximum(bounds[0] - allc.min(0), allc.max(0) - bounds[1])
    R['beyondP1BoundsM'] = [round(float(v), 3) for v in over]
    if over.max() > 0.5:
        fail('dress leaves the P1 yard bounds by %.2f m' % over.max())
    lane = [q for q in foreign if q['id'].split('/')[0] in ('ApproachCrown', 'ApproachCrownSupport', 'HangarLink')]
    lx = max((q['pts'] if 'pts' in q else corners(q))[:, 0].max() for q in lane); R['hangarSideMaxX'] = round(float(lx), 2); R['dressMinX'] = round(float(allc[:, 0].min()), 2)
    if allc[:, 0].min() < lx + 10:
        fail('dress approaches the hangar side')
    seen = lambda p: 2 * sorted(p['h'])[1 if p['open'] else 0]          # a skin shows its face, a free member its thinnest side
    thin = min(prims, key=seen)
    for p in prims:
        if seen(p) < 0.38:
            fail('%s is %.2f m across: below seat scale' % (p['name'], seen(p)))
    R['thinnestVisibleM'] = round(seen(thin), 2); R['thinnest'] = thin['name']
    R['pxPerMetreAtYardFace'] = {str(d): round(FOCAL / (CAM(d)[1] - 119.5), 2) for d in (807, 533, 399, 337)}
    quads = sum(5 if p['open'] else 6 for p in prims)
    R['cost'] = dict(primitives=len(prims), quads=quads, triangles=quads * 2, vertices=quads * 4,
                     bySlot={m: sum(5 if p['open'] else 6 for p in prims if p['mat'] == m) * 2 for m in ALLOWED}, components=0, collision=0, lights=0, textures=0)
    R['failures'] = F
    return R


def mutate(prims, yard, foreign, bounds):
    def case(label, edit):
        q = copy.deepcopy(prims); edit(q); return label, bool(run(q, yard, foreign, bounds)['failures'])
    pick = lambda q, n, g=None: next(p for p in q if p['name'].startswith(n) and (g is None or p['group'] == g))
    def mv(p, d): p['c'] = p['c'] + np.array(d, float)
    def set_(p, k, v): p[k] = v
    return dict([
        case('door panel lifted 0.3 m off its face', lambda q: mv(pick(q, 'door panel', 'rack+y'), (0, 0.3, 0))),
        case('door panel slid across a tier joint', lambda q: mv(pick(q, 'door panel', 'rack+y'), (0, 0, 1.2))),
        case('lock bar sunk to the door panel plane', lambda q: (set_(pick(q, 'lock bar'), 'h', pick(q, 'lock bar')['h'] - (0, 0.055, 0)), mv(pick(q, 'lock bar'), (0, -0.055, 0)))),
        case('girder knee cut short of the post', lambda q: set_(pick(q, 'knee', 'girders'), 'h', pick(q, 'knee', 'girders')['h'] * (1, 1, 0.6))),
        case('portal knee pushed through the greenhouse mirror', lambda q: mv([p for p in q if p['name'] == 'knee' and p['group'] == 'portals'][3], (0, -4.0, -9.0))),
        case('lamp slot used', lambda q: set_(q[0], 'mat', 'Lamp')),
        case('slewing ring widened past the P1 bounds', lambda q: set_(pick(q, 'slewing ring turned'), 'h', np.array([2.4, 2.4, 0.285]))),
        case('0.2 m stay', lambda q: set_(pick(q, 'pendant stay'), 'h', pick(q, 'pendant stay')['h'] * (0.5, 0.5, 1))),
        case('pendant stay detached from the mast head', lambda q: mv(pick(q, 'pendant stay'), (0, 0, 3.0))),
        case('roof sheet shifted over the aisle', lambda q: mv(pick(q, 'roof sheet'), (0, 2.0, 0))),
        case('door panel laid over a bare warm container', lambda q: mv(pick(q, 'door panel 0.0', 'rack+y'), (12.0, 0, 0))),
        case('bare container stripped of its lock bars', lambda q: q.__setitem__(slice(None), [p for p in q if not (p['name'] == 'lock bar' and p['group'] == 'rack+y' and abs(p['c'][0] - 193.0) < 5 and p['c'][2] < -17.7)])),
        case('door panel removed from a dressed cell', lambda q: q.__setitem__(slice(None), [p for p in q if not (p['name'] == 'door panel 0.1' and p['group'] == 'rack+y')])),
        case('boom cased out to the head again', lambda q: (set_(pick(q, 'boom root casing'), 'h', np.array([1.18, 1.18, 24.05])), mv(pick(q, 'boom root casing'), (np.array([195.0, 165.0, 24.0]) - (235.0, 123.0, 13.6)) / 58.93 * 16.25))),
    ])


if __name__ == '__main__':
    text = open(os.path.join(OUT, 'yard.inl'), encoding='utf-8').read()
    prims = parse(text); yard, foreign, bounds, tris = p1()
    R = run(prims, yard, foreign, bounds)
    sys.path.insert(0, HERE); import yard_build as B                     # the delivered tables must be the generator's current output
    if len(B.P) != len(prims):
        R['failures'].append('yard.inl has %d rows, the generator %d' % (len(prims), len(B.P)))
    for a, b in zip(sorted(B.P, key=lambda p: p['kind'] != 'slab'), prims):
        ca = (a['a'] + a['b']) / 2 if a['kind'] == 'slab' else a['c']
        ha = (a['b'] - a['a']) / 2 if a['kind'] == 'slab' else np.array(a['h'])
        if np.abs(ca - b['c']).max() > 0.006 or np.abs(ha - b['h']).max() > 0.006 or a['mat'] != b['mat'] or a.get('open') != b['open']:
            R['failures'].append('yard.inl row %s differs from the generator' % a['name']); break
    if not re.search(r'^static void storageYard\(Metal& M\)\{$', text, re.M) or re.search(r'\b(Mark|Glass|Lamp|Frost)\b', text.split('static void')[1]):
        R['failures'].append('signature or slot use')
    R['selfTest'] = mutate(prims, yard, foreign, bounds)
    for k, v in R['selfTest'].items():
        if not v:
            R['failures'].append('self-test not caught: ' + k)
    R['p1YardLod0Triangles'] = tris
    R['rows'] = dict(slabs=sum(p['kind'] == 'slab' for p in prims), struts=sum(p['kind'] == 'strut' for p in prims))
    R['groups'] = {g: sum(p['group'] == g for p in prims) for g in dict.fromkeys(p['group'] for p in prims)}
    json.dump(R, open(os.path.join(OUT, 'check_results.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print(json.dumps({k: R[k] for k in R if k != 'selfTest'}, ensure_ascii=False, indent=1))
    print('self-test caught %d / %d' % (sum(R['selfTest'].values()), len(R['selfTest'])))
    sys.exit(1 if R['failures'] else 0)
