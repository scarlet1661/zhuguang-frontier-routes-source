# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543): pure-Python static instance of the INSTALLED variable font
# SourceData/RuntimeWorld/NotoSansSC.ttf (TrueType glyf + gvar + avar, axis wght 100..900, default 100) for the sign characters only.
# No outline dilation, no other family: the instance is the font's own design at the requested wght (OpenType 1.9 gvar / avar rules):
#   normalise wght -> avar segment map -> per tuple scalar (peak / intermediate region) -> packed point numbers + packed deltas -> IUP for untouched
#   points of simple glyphs -> composite component offsets get their own deltas. Quadratic segments are flattened with N steps.
# Output JSON: per character: advance (hmtx), contours as closed polylines in font units (y up), plus the axis / avar facts used.
# Usage: python g543_varfont.py <ttf> <wght> <segments per quadratic> <out json>
import sys, struct, json, hashlib

TTF, WGHT, NSEG, OUT = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
B = open(TTF, 'rb').read()
CHARS = sorted(set('三号温室等待泵件配件安装中生产已恢复'))
TAB = {}
for i in range(struct.unpack('>H', B[4:6])[0]):
    tag, _, off, ln = struct.unpack('>4sIII', B[12 + 16 * i:28 + 16 * i]); TAB[tag.decode('latin-1')] = (off, ln)
u16 = lambda o: struct.unpack('>H', B[o:o + 2])[0]; i16 = lambda o: struct.unpack('>h', B[o:o + 2])[0]; u32 = lambda o: struct.unpack('>I', B[o:o + 4])[0]; f2 = lambda o: i16(o) / 16384.0
# ---- fvar / avar / normalisation ----
fo = TAB['fvar'][0]; ao, ac, asz = u16(fo + 4), u16(fo + 8), u16(fo + 10); AXES = []
for k in range(ac):
    o = fo + ao + k * asz; AXES.append((B[o:o + 4].decode(), struct.unpack('>i', B[o + 4:o + 8])[0] / 65536, struct.unpack('>i', B[o + 8:o + 12])[0] / 65536, struct.unpack('>i', B[o + 12:o + 16])[0] / 65536))
assert len(AXES) == 1 and AXES[0][0] == 'wght'
tag, mn, df, mx = AXES[0]; v = 0.0 if WGHT == df else ((WGHT - df) / (mx - df) if WGHT > df else (WGHT - df) / (df - mn))
oa = TAB['avar'][0]; seg = []; o = oa + 8
for k in range(u16(oa + 6)):
    n = u16(o); o += 2; m = [(f2(o + 4 * j), f2(o + 4 * j + 2)) for j in range(n)]; o += 4 * n; seg.append(m)
def avar_map(x, m):
    for (a0, b0), (a1, b1) in zip(m, m[1:]):
        if a0 <= x <= a1: return b0 if a1 == a0 else b0 + (x - a0) / (a1 - a0) * (b1 - b0)
    return x
VN = avar_map(v, seg[0]) if seg and seg[0] else v
# ---- cmap (3,10 format 12 preferred, else 3,1 format 4) ----
oc = TAB['cmap'][0]; sub = {}
for k in range(u16(oc + 2)):
    pid, eid, off = u16(oc + 4 + 8 * k), u16(oc + 6 + 8 * k), u32(oc + 8 + 8 * k); sub[(pid, eid)] = oc + off
def cmap(ch):
    cp = ord(ch)
    if (3, 10) in sub:
        o = sub[(3, 10)]; assert u16(o) == 12; n = u32(o + 12)
        for g in range(n):
            s, e, gid = u32(o + 16 + 12 * g), u32(o + 20 + 12 * g), u32(o + 24 + 12 * g)
            if s <= cp <= e: return gid + cp - s
    o = sub[(3, 1)]; assert u16(o) == 4; segx2 = u16(o + 6); ends = o + 14; starts = ends + segx2 + 2; deltas = starts + segx2; ro = deltas + segx2
    for k in range(segx2 // 2):
        e, s = u16(ends + 2 * k), u16(starts + 2 * k)
        if s <= cp <= e:
            d, r = i16(deltas + 2 * k), u16(ro + 2 * k)
            if r == 0: return (cp + d) & 0xFFFF
            g = u16(ro + 2 * k + r + 2 * (cp - s)); return (g + d) & 0xFFFF if g else 0
    return 0
# ---- loca / glyf / hmtx ----
NG = u16(TAB['maxp'][0] + 4); LONG = i16(TAB['head'][0] + 50) == 1; ol = TAB['loca'][0]
loca = lambda g: u32(ol + 4 * g) if LONG else 2 * u16(ol + 2 * g)
NH = u16(TAB['hhea'][0] + 34); oh = TAB['hmtx'][0]; adv = lambda g: u16(oh + 4 * min(g, NH - 1)); UPEM = u16(TAB['head'][0] + 18)
def parse_glyph(g):
    o = TAB['glyf'][0] + loca(g); end = TAB['glyf'][0] + loca(g + 1)
    if o == end: return {'kind': 'empty', 'pts': [], 'on': [], 'ends': []}
    nc = i16(o)
    if nc >= 0:
        ends = [u16(o + 10 + 2 * k) for k in range(nc)]; npt = ends[-1] + 1 if ends else 0; p = o + 10 + 2 * nc; il = u16(p); p += 2 + il; flags = []
        while len(flags) < npt:
            f = B[p]; p += 1; flags.append(f)
            if f & 8: r = B[p]; p += 1; flags += [f] * r
        xs, ys, x, y = [], [], 0, 0
        for f in flags:
            if f & 2: d = B[p]; p += 1; x += d if f & 16 else -d
            elif not f & 16: x += i16(p); p += 2
            xs.append(x)
        for f in flags:
            if f & 4: d = B[p]; p += 1; y += d if f & 32 else -d
            elif not f & 32: y += i16(p); p += 2
            ys.append(y)
        return {'kind': 'simple', 'pts': [[float(a), float(b)] for a, b in zip(xs, ys)], 'on': [bool(f & 1) for f in flags], 'ends': ends}
    comps, p = [], o + 10
    while True:
        fl, gi = u16(p), u16(p + 2); p += 4
        if fl & 1: a1, a2 = i16(p), i16(p + 2); p += 4
        else: a1, a2 = struct.unpack('>bb', B[p:p + 2]); p += 2
        assert fl & 2, 'point-matched components not handled'
        m = [1.0, 0.0, 0.0, 1.0]
        if fl & 8: s = f2(p); p += 2; m = [s, 0, 0, s]
        elif fl & 0x40: m = [f2(p), 0, 0, f2(p + 2)]; p += 4
        elif fl & 0x80: m = [f2(p), f2(p + 2), f2(p + 4), f2(p + 6)]; p += 8
        comps.append({'glyph': gi, 'dx': float(a1), 'dy': float(a2), 'm': m})
        if not fl & 0x20: break
    return {'kind': 'composite', 'comps': comps}
# ---- gvar ----
og = TAB['gvar'][0]; AXC = u16(og + 4); SHC = u16(og + 6); SHO = og + u32(og + 8); GC = u16(og + 12); GFL = u16(og + 14); DAO = og + u32(og + 16)
goff = lambda g: (u32(og + 20 + 4 * g) if GFL & 1 else 2 * u16(og + 20 + 2 * g))
SHARED = [[f2(SHO + 2 * (t * AXC + a)) for a in range(AXC)] for t in range(SHC)]
def points(p):
    n = B[p]; p += 1
    if n == 0: return None, p
    if n & 0x80: n = ((n & 0x7F) << 8) | B[p]; p += 1
    out, cur = [], 0
    while len(out) < n:
        c = B[p]; p += 1; cnt = (c & 0x7F) + 1
        for _ in range(cnt):
            if c & 0x80: cur += u16(p); p += 2
            else: cur += B[p]; p += 1
            out.append(cur)
    return out, p
def deltas(p, n):
    out = []
    while len(out) < n:
        c = B[p]; p += 1; cnt = (c & 0x3F) + 1
        if c & 0x80: out += [0] * cnt
        elif c & 0x40: out += [i16(p + 2 * k) for k in range(cnt)]; p += 2 * cnt
        else: out += list(struct.unpack('>%db' % cnt, B[p:p + cnt])); p += cnt
    return out, p
def scalar(peak, start, end, x):
    s = 1.0
    for a in range(AXC):
        pk, st, en, vv = peak[a], start[a], end[a], x
        if pk == 0: continue
        if vv == 0 or vv < st or vv > en: return 0.0
        if vv == pk: continue
        s *= (vv - st) / (pk - st) if vv < pk else (en - vv) / (en - pk)
    return s
def glyph_deltas(g, npts):
    if goff(g) == goff(g + 1): return [[0.0, 0.0] for _ in range(npts)], []
    base = DAO + goff(g); tc = u16(base); doff = base + u16(base + 2); hp = base + 4; heads = []
    for _ in range(tc & 0x0FFF):
        size, ti = u16(hp), u16(hp + 2); hp += 4
        if ti & 0x8000: peak = [f2(hp + 2 * a) for a in range(AXC)]; hp += 2 * AXC
        else: peak = SHARED[ti & 0x0FFF]
        if ti & 0x4000: st = [f2(hp + 2 * a) for a in range(AXC)]; en = [f2(hp + 2 * AXC + 2 * a) for a in range(AXC)]; hp += 4 * AXC
        else: st = [min(0, q) for q in peak]; en = [max(0, q) for q in peak]
        heads.append((size, ti, peak, st, en))
    p = doff; shared_pts = None
    if tc & 0x8000: shared_pts, p = points(p)
    out = [[0.0, 0.0] for _ in range(npts)]; used = []
    for size, ti, peak, st, en in heads:
        q = p; p += size; sc = scalar(peak, st, en, VN)
        pts = shared_pts
        if ti & 0x2000: pts, q = points(q)
        n = npts if pts is None else len(pts); dx, q = deltas(q, n); dy, q = deltas(q, n)
        if sc == 0: continue
        used.append({'peak': peak, 'scalar': round(sc, 6), 'explicitPoints': None if pts is None else len(pts)})
        yield_d = [None] * npts
        if pts is None:
            for k in range(npts): yield_d[k] = (dx[k], dy[k])
        else:
            for k, pi in enumerate(pts):
                if pi < npts: yield_d[pi] = (dx[k], dy[k])
        TUPLES.append((yield_d, sc))                                                 # collected per glyph by instance()
    return out, used
def iup(contour_idx, orig, dset):
    """OpenType IUP: fill untouched points of each contour from the touched neighbours (x and y separately)."""
    res = list(dset)
    for (a, b) in contour_idx:
        idx = list(range(a, b + 1)); touched = [i for i in idx if dset[i] is not None]
        if not touched:
            for i in idx: res[i] = (0, 0)
            continue
        if len(touched) == 1:
            for i in idx: res[i] = dset[touched[0]]
            continue
        for i in idx:
            if dset[i] is not None: continue
            pos = idx.index(i); prev = next_ = None
            for s in range(1, len(idx)):
                j = idx[(pos - s) % len(idx)]
                if dset[j] is not None: prev = j; break
            for s in range(1, len(idx)):
                j = idx[(pos + s) % len(idx)]
                if dset[j] is not None: next_ = j; break
            d = []
            for ax in (0, 1):
                c, c1, c2 = orig[i][ax], orig[prev][ax], orig[next_][ax]; d1, d2 = dset[prev][ax], dset[next_][ax]
                if c1 == c2: d.append(d1 if d1 == d2 else 0)
                else:
                    lo, hi, dlo, dhi = (c1, c2, d1, d2) if c1 < c2 else (c2, c1, d2, d1)
                    d.append(dlo if c <= lo else dhi if c >= hi else dlo + (c - lo) / (hi - lo) * (dhi - dlo))
            res[i] = tuple(d)
    return res
STATS = {'glyphsWithDeltas': 0, 'tuplesApplied': 0}
def instance(g):
    global TUPLES
    G = parse_glyph(g)
    if G['kind'] == 'empty': return [], []
    if G['kind'] == 'simple':
        n = len(G['pts']); TUPLES = []; _, used = glyph_deltas(g, n + 4); pts = [list(p) for p in G['pts']]
        cont = []; s = 0
        for e in G['ends']: cont.append((s, e)); s = e + 1
        for dset, sc in TUPLES:
            full = dset[:n]
            if any(d is None for d in full): full = iup(cont, G['pts'], full)
            for k in range(n): pts[k][0] += sc * full[k][0]; pts[k][1] += sc * full[k][1]
        if TUPLES: STATS['glyphsWithDeltas'] += 1; STATS['tuplesApplied'] += len(TUPLES)
        return [[pts[k] for k in range(a, b + 1)] for a, b in cont], [[G['on'][k] for k in range(a, b + 1)] for a, b in cont]
    nc = len(G['comps']); TUPLES = []; _, used = glyph_deltas(g, nc + 4); off = [[c['dx'], c['dy']] for c in G['comps']]
    for dset, sc in TUPLES:
        for k in range(nc):
            if dset[k] is not None: off[k][0] += sc * dset[k][0]; off[k][1] += sc * dset[k][1]
    C, O = [], []
    for c, (ox, oy) in zip(G['comps'], off):
        cc, oo = instance(c['glyph']); a, b, cq, d = c['m']
        C += [[[a * x + cq * y + ox, b * x + d * y + oy] for x, y in con] for con in cc]; O += oo
    return C, O
def flatten(con, on):
    n = len(con); P = [tuple(p) for p in con]; seq = []
    for k in range(n):                                                          # insert implied on-curve midpoints between two off-curve points
        seq.append((P[k], on[k]))
        if not on[k] and not on[(k + 1) % n]: seq.append((((P[k][0] + P[(k + 1) % n][0]) / 2, (P[k][1] + P[(k + 1) % n][1]) / 2), True))
    st = next(i for i, (_, o) in enumerate(seq) if o); seq = seq[st:] + seq[:st]; out = []; m = len(seq); i = 0
    while i < m:
        p0 = seq[i][0]; nx = seq[(i + 1) % m]
        if nx[1]: out.append(p0); i += 1; continue
        p1 = nx[0]; p2 = seq[(i + 2) % m][0]
        for s in range(NSEG): t = s / NSEG; out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
        i += 2
    return [[round(x, 4), round(y, 4)] for x, y in out]
TUPLES = []
res = {'font': {'path': TTF.replace('\\', '/'), 'sha256': hashlib.sha256(B).hexdigest(), 'upem': UPEM, 'axes': AXES, 'avarSegments': seg},
       'wght': WGHT, 'normalised': round(v, 6), 'afterAvar': round(VN, 6), 'segmentsPerQuadratic': NSEG, 'glyphs': {}}
for ch in CHARS:
    g = cmap(ch); assert g, ch; cons, ons = instance(g)
    res['glyphs'][ch] = {'gid': g, 'advance': adv(g), 'contours': [flatten(c, o) for c, o in zip(cons, ons) if len(c) >= 2]}
res['stats'] = STATS
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print('VAR', WGHT, 'norm', round(v, 4), 'avar', round(VN, 4), STATS, {ch: (d['gid'], d['advance'], len(d['contours'])) for ch, d in res['glyphs'].items()})
