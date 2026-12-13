# ZG-K01-FIRSTHAUL-LIGHTER-08 kit (taken from the UPLINK-07 kit): the three primitives lighter.inl uses (bar, cone, plate), a Python port of
# WFBerth::Metal::pad / Batch::quad (same vertex order, same cap rule), the C++ emitter (plain tables, or one table
# repeated on the eight radiator blades) and the P1 solids the dress has to sit on.
# Lighter frame, centimetres: +X forward, +Y right, +Z up, origin at the centre of the envelope.
import math
import numpy as np

SLOTS = ['Seal', 'HardSteel', 'Primer', 'Porcelain', 'Edge', 'Mark', 'Glass', 'Lamp', 'Frost']
X, Y, Z = np.eye(3)


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def V(*a):
    return np.array(a, float)


# ------------------------------------------------------------------ primitives: parameters -> polygons and a solid
def bar_geo(slot, c, run, side, half, op):
    c = np.asarray(c, float); run = nrm(run); side = np.asarray(side, float)
    side = nrm(side - np.dot(side, run) * run); third = np.cross(run, side)
    H = [side * half[0], third * half[1], run * half[2]]; polys = []
    for a in range(3):
        if a == 2 and op:
            continue
        for s in (-1, 1):
            n, p, q = H[a] * s, H[(a + 1) % 3], H[(a + 2) % 3]
            polys.append((slot, np.array([c + n - p - q, c + n + p - q, c + n + p + q, c + n - p + q])))
    return polys, ('obb', c, np.array([side, third, run]), np.array(half, float))


def cone_geo(slot, a, b, ra, rb, n, inward=0):
    a, b = np.asarray(a, float), np.asarray(b, float); ax = nrm(b - a)
    s = nrm(np.cross(ax, Z) if abs(ax[2]) < .9 else np.cross(ax, X)); t = np.cross(ax, s); polys = []
    for i in range(n):
        u0, u1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p, q = s * math.cos(u0) + t * math.sin(u0), s * math.cos(u1) + t * math.sin(u1)
        polys.append((slot, np.array([a + p * ra, a + q * ra, b + q * rb, b + p * rb])))
    return polys, ('seg', a, b, float(max(ra, rb)))


def pad_geo(slot, P, U, Vv, flip, g, rim):
    P, U, Vv = np.asarray(P, float), nrm(U), nrm(Vv); N = np.cross(U, Vv) * flip
    x, y, W, H, z0, top, cut, lip, tilt = g
    polys = pad_polys(slot, P, U, Vv, N, x, y, W, H, z0, top, cut, lip, tilt, rim)
    c, s = math.cos(tilt), math.sin(tilt)
    axes = np.array([U * c + Vv * s, -U * s + Vv * c, N]); centre = P + U * x + Vv * y + N * (z0 + top) / 2
    return polys, ('obb', centre, axes, np.array([W / 2, H / 2, abs(top - z0) / 2]))


GEO = {'bar': lambda slot, r: bar_geo(slot, *r), 'pipe': lambda slot, r: cone_geo(slot, *r),
       'pad': lambda slot, r: pad_geo(slot, r[0], r[1], r[2], r[3], r[4], r[5])}


def move(kind, r, O, R):
    """row in a blade frame -> row in the relay frame; R rows are the frame axes (a proper rotation)"""
    p = lambda q: O + np.asarray(q, float) @ R; d = lambda q: np.asarray(q, float) @ R
    if kind == 'bar':
        return (p(r[0]), d(r[1]), d(r[2]), r[3], r[4])
    if kind == 'pipe':
        return (p(r[0]), p(r[1]), r[2], r[3], r[4], r[5])
    return (p(r[0]), d(r[1]), d(r[2]), r[3], r[4], r[5])


class Fn:
    """One C++ function: an ordered list of primitives, each with relay-frame polygons (for counting, bounds,
    preview) and a solid (for contact and clearance tests). With frames, a part is written once in the frame of
    one blade and stands on every blade of its parity (0 even, 1 odd, 2 all)."""

    def __init__(self, name, frames=None):
        self.name, self.items, self.group, self.frames, self.local, self.par = name, [], '', frames, [], 2

    def _add(self, kind, slot, tag, row):
        assert slot in SLOTS, slot
        if self.frames is None:
            polys, solid = GEO[kind](slot, row)
            self.items.append({'kind': kind, 'slot': slot, 'tag': tag, 'group': self.group, 'polys': polys, 'solid': solid, 'row': row, 'blade': -1})
            return
        self.local.append({'kind': kind, 'slot': slot, 'tag': tag, 'group': self.group, 'row': row, 'par': self.par})
        for n, (O, R) in enumerate(self.frames):
            if self.par in (2, n % 2):
                w = move(kind, row, O, R); polys, solid = GEO[kind](slot, w)
                self.items.append({'kind': kind, 'slot': slot, 'tag': tag, 'group': self.group, 'polys': polys, 'solid': solid, 'row': w, 'blade': n})

    # ---- oriented box: half = (side, third, run); ends=False leaves the two run faces out
    def box(self, slot, c, run, side, half, tag, ends=True):
        self._add('bar', slot, tag, (np.asarray(c, float), nrm(run), np.asarray(side, float), tuple(half), 0 if ends else 1))

    def bar(self, slot, a, b, w, tag, h=None, side=None, ends=False):
        """member from a to b, section w (along side) x h; side defaults to horizontal"""
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); ax = d / L
        if side is None:
            side = np.cross(ax, Z) if abs(ax[2]) < .95 else X
        self.box(slot, (a + b) / 2, ax, side, (w / 2, (h or w) / 2, L / 2), tag, ends)

    def tube(self, slot, a, b, r, tag, n=6, rb=None, inward=0):
        self._add('pipe', slot, tag, (np.asarray(a, float), np.asarray(b, float), float(r), float(r if rb is None else rb), n, inward))

    def pad(self, slot, frame, x, y, W, H, z0, top, tag, cut=0., lip=0., tilt=0., rim=None):
        P, U, Vv, N = [np.asarray(q, float) for q in frame]
        assert abs(abs(np.dot(np.cross(U, Vv), N)) - 1) < 1e-4, 'pad frame must be orthonormal'
        flip = 1 if np.dot(np.cross(U, Vv), N) > 0 else -1
        self._add('pad', slot, tag, (P, U, Vv, flip, (x, y, W, H, z0, top, cut, lip, tilt), rim))


def pad_polys(slot, P, U, Vv, N, x, y, W, H, z0, top, cut=0., lip=0., tilt=0., rim=None):
    """WFBerth::Metal::pad: side loop(s) from the base outline, one cap on the Top side, no back."""
    w, h = W * .5, H * .5
    cut = min(cut, min(w, h) * .90); lip = min(lip, min(w, h) * .40)
    c, s = math.cos(tilt), math.sin(tilt)
    pt = lambda m, n, d: P + U * (x + c * m - s * n) + Vv * (y + s * m + c * n) + N * d

    def outline(inset, d):
        a, b = w - inset, h - inset
        if cut > .01:
            k = max(.01, cut - inset * (2. - 1.4142135623730951))
            pts = [(-a + k, -b), (a - k, -b), (a, -b + k), (a, b - k), (a - k, b), (-a + k, b), (-a, b - k), (-a, -b + k)]
        else:
            pts = [(-a, -b), (a, -b), (a, b), (-a, b)]
        return [pt(m, n, d) for m, n in pts]
    em = rim if rim is not None else slot; polys = []

    def connect(lo, hi, mat):
        for i in range(len(lo)):
            j = (i + 1) % len(lo)
            polys.append((mat, np.array([lo[i], lo[j], hi[j], hi[i]])))
    A, B = outline(0, z0), outline(lip, top)
    if lip > 0.:
        corner = top - min(lip, (top - z0) * .67)
        C = outline(0, corner); connect(A, C, slot); connect(C, B, em)
    else:
        connect(A, B, em)
    polys.append((slot, np.array(B)))
    return polys


def tris(polys):
    return sum(len(p) - 2 for _, p in polys)


# ------------------------------------------------------------------ C++ emission
def f(v):
    s = ('%.2f' % v).rstrip('0').rstrip('.')
    return ('0' if s in ('', '-0') else s) + ('.f' if '.' not in s else 'f')


def f3(v, unit=False):
    return '{' + ','.join((('%.6ff' % q) if unit else f(q)) for q in v) + '}'


NOTE = {'bar': '    // Bar: centre, run, side, half sizes (side, run^side, run); Open leaves the two run faces out.\n',
        'pipe': '    // Cone: open band from A (radius Ra) to B (radius Rb); In = the face looks at the axis (inside of a nozzle).\n',
        'pad': '    // Plate: Metal::pad in the frame (P, U, V, (U^V)*Flip); G = x, y, width, height, Z0, Top, Cut, Lip, Tilt.\n'}
FIELDS = {'bar': 'struct Bar{%sint Slot,Open;float C[3],R[3],S[3],H[3];};', 'pipe': 'struct Cone{%sint Slot,Sides,In;float A[3],B[3],Ra,Rb;};',
          'pad': 'struct Plate{%sint Slot,Rim;float Flip,P[3],U[3],V[3],G[9];};'}
TABLE = {'bar': 'Bar Bars', 'pipe': 'Cone Cones', 'pad': 'Plate Plates'}
# {skip} drops a row that belongs to the other blade parity; {p} places a point, {d} turns a direction
LOOP = {'bar': '''{i}for(const auto& r:Bars){{{skip}
{i}    const V3 Run={d}(r.R),Side={d}(r.S),C={p}(r.C);
{i}    const V3 Half[3]={{Side*r.H[0],(Run^Side)*r.H[1],Run*r.H[2]}};
{i}    for(int a=0;a<3;a++){{
{i}        if(a==2&&r.Open)continue;
{i}        for(int s:{{-1,1}}){{
{i}            const V3 N=Half[a]*s,P=Half[(a+1)%3],Q=Half[(a+2)%3];
{i}            M.Sections[r.Slot].quad(C+N-P-Q,C+N+P-Q,C+N+P+Q,C+N-P+Q,N);
{i}        }}
{i}    }}
{i}}}
''', 'pipe': '''{i}for(const auto& r:Cones){{{skip}
{i}    const V3 A={p}(r.A),B={p}(r.B),Axis=(B-A).GetSafeNormal();
{i}    const V3 S=(FMath::Abs(Axis.Z)<.9?Axis^V3::UpVector:Axis^V3::XAxisVector).GetSafeNormal(),T=Axis^S;
{i}    for(int k=0;k<r.Sides;k++){{
{i}        const double a=2.*UE_PI*k/r.Sides,b=2.*UE_PI*(k+1)/r.Sides;
{i}        const V3 P=S*FMath::Cos(a)+T*FMath::Sin(a),Q=S*FMath::Cos(b)+T*FMath::Sin(b);
{i}        M.Sections[r.Slot].quad(A+P*r.Ra,A+Q*r.Ra,B+Q*r.Rb,B+P*r.Rb,r.In?-(P+Q):P+Q);
{i}    }}
{i}}}
''', 'pad': '''{i}for(const auto& r:Plates){{{skip}
{i}    const V3 U={d}(r.U),W={d}(r.V);
{i}    M.place({p}(r.P),U,W,(U^W)*r.Flip);
{i}    M.pad(r.Slot,r.G[0],r.G[1],r.G[2],r.G[3],r.G[4],r.G[5],r.G[6],r.G[7],r.G[8],r.Rim);
{i}}}
'''}


def rowtext(it, par):
    r, kind = it['row'], it['kind']; head = ('%d,' % it['par']) if par else ''
    if kind == 'bar':
        c, run, side, half, op = r
        run = nrm(run); side = nrm(np.asarray(side, float) - np.dot(side, run) * run)
        return '{%s%s,%d,%s,%s,%s,%s}' % (head, it['slot'], op, f3(c), f3(run, True), f3(side, True), f3(half))
    if kind == 'pipe':
        a, b, ra, rb, n, inward = r
        return '{%s%s,%d,%d,%s,%s,%s,%s}' % (head, it['slot'], n, inward, f3(a), f3(b), f(ra), f(rb))
    P, U, Vv, flip, g, rim = r
    return '{%s%s,%s,%s,%s,%s,%s,{%s}}' % (head, it['slot'], rim if rim else '-1', f(flip), f3(P), f3(nrm(U), True), f3(nrm(Vv), True),
                                           ','.join(('%.6ff' % q) if i == 8 else f(q) for i, q in enumerate(g)))


def tables(rows, par):
    out = []
    for kind in ('bar', 'pipe', 'pad'):
        mine = [it for it in rows if it['kind'] == kind]
        if not mine:
            continue
        out.append(NOTE[kind] + '    ' + FIELDS[kind] % ('int Par;' if par else '') + '\n    static const %s[]={' % TABLE[kind]); group = None
        for it in mine:
            if it['group'] != group:
                group = it['group']; out.append('        // ' + group)
            out.append('        %s, // %s' % (rowtext(it, par), it['tag']))
        out.append('    };')
    return out


def emit(fn, verbatim=''):
    """C++ body of one function: a constant table and one loop per primitive kind in use, then any code kept verbatim."""
    out = ['static void %s(Metal& M){' % fn.name]
    if fn.frames is None:
        out += tables(fn.items, False)
        out.append('    auto At=[](const float* q){return V3(q[0],q[1],q[2]);};')
        for kind in ('bar', 'pipe', 'pad'):
            if any(it['kind'] == kind for it in fn.items):
                out.append(LOOP[kind].format(i='    ', skip='', p='At', d='At').rstrip('\n'))
    else:
        out += tables(fn.local, True)
        out.append(BLADES.rstrip('\n'))
        for kind in ('bar', 'pipe', 'pad'):
            if any(it['kind'] == kind for it in fn.local):
                out.append(LOOP[kind].format(i='        ', skip='\n            if(r.Par!=2&&r.Par!=n%2)continue;', p='At', d='Dir').rstrip('\n'))
        out.append('    }')
    if verbatim:
        out.append(verbatim.rstrip('\n'))
    out.append('}')
    return '\n'.join(out) + '\n'
