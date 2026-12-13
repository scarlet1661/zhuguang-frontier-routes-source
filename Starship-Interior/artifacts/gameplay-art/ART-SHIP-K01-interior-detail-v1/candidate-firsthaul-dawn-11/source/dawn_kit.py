# ZG-K01-FIRSTHAUL-DAWN-11 kit. Three primitives (bar, cone band, Metal::pad plate), a Python port of
# WFBerth::Metal::pad, and the C++ emitter. A module is a table of primitives written once in its own frame and
# laid on any number of seats (origin + axes, optionally repeated along a step): that is how the truss bays, ribs,
# rail posts and containers repeat without a vertex table.
# Haven port frame, centimetres: +X out of the hangar, +Y ship right, +Z up.
import math
import numpy as np

SLOTS = ['Seal', 'HardSteel', 'Primer', 'Porcelain', 'Edge', 'Mark', 'Glass', 'Lamp', 'Frost']
X, Y, Z = np.eye(3)
I3 = np.eye(3)


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def V(*a):
    return np.array(a, float)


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
    return polys, (c, np.array([side, third, run]), np.array(half, float))


def cone_geo(slot, a, b, ra, rb, n, inward=0):
    a, b = np.asarray(a, float), np.asarray(b, float); ax = nrm(b - a)
    s = nrm(np.cross(ax, Z) if abs(ax[2]) < .9 else np.cross(ax, X)); t = np.cross(ax, s); polys = []
    for i in range(n):
        u0, u1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p, q = s * math.cos(u0) + t * math.sin(u0), s * math.cos(u1) + t * math.sin(u1)
        polys.append((slot, np.array([a + p * ra, a + q * ra, b + q * rb, b + p * rb])))
    r = max(ra, rb)
    return polys, ((a + b) / 2, np.array([s, t, ax]), np.array([r, r, np.linalg.norm(b - a) / 2]))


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


def pad_geo(slot, P, U, Vv, flip, g, rim):
    P, U, Vv = np.asarray(P, float), nrm(U), nrm(Vv); N = np.cross(U, Vv) * flip
    x, y, W, H, z0, top, cut, lip, tilt = g
    polys = pad_polys(slot, P, U, Vv, N, x, y, W, H, z0, top, cut, lip, tilt, rim)
    c, s = math.cos(tilt), math.sin(tilt)
    axes = np.array([U * c + Vv * s, -U * s + Vv * c, N]); centre = P + U * x + Vv * y + N * (z0 + top) / 2
    return polys, (centre, axes, np.array([W / 2, H / 2, abs(top - z0) / 2]))


GEO = {'bar': lambda slot, r: bar_geo(slot, *r), 'pipe': lambda slot, r: cone_geo(slot, *r),
       'pad': lambda slot, r: pad_geo(slot, r[0], r[1], r[2], r[3], r[4], r[5])}


def move(kind, r, O, R):
    """row in a module frame -> row in the port frame; R rows are the frame axes (a proper rotation)"""
    p = lambda q: O + np.asarray(q, float) @ R; d = lambda q: np.asarray(q, float) @ R
    if kind == 'bar':
        return (p(r[0]), d(r[1]), d(r[2]), r[3], r[4])
    if kind == 'pipe':
        return (p(r[0]), p(r[1]), r[2], r[3], r[4], r[5])
    return (p(r[0]), d(r[1]), d(r[2]), r[3], r[4], r[5])


def tris(polys):
    return sum(len(p) - 2 for _, p in polys)


class Mod:
    """One reusable part: rows in its own frame, laid on runs = [(origin, axes(rows), step, count)] in the port frame."""

    def __init__(self, name, layer, runs):
        self.name, self.layer, self.runs, self.rows, self.note = name, layer, runs, [], ''
        for O, R, D, n in runs:
            assert abs(np.linalg.det(R) - 1) < 1e-6 and np.allclose(R @ R.T, I3, atol=1e-6), name

    def seats(self):
        for O, R, D, n in self.runs:
            for k in range(n):
                yield O + D * k, R

    def _add(self, kind, slot, tag, row):
        assert slot in SLOTS, slot
        self.rows.append({'kind': kind, 'slot': slot, 'tag': tag, 'row': row})

    def box(self, slot, c, run, side, half, tag, ends=True):
        assert min(half) > 0, tag
        self._add('bar', slot, tag, (np.asarray(c, float), nrm(run), np.asarray(side, float), tuple(float(h) for h in half), 0 if ends else 1))

    def bar(self, slot, a, b, w, tag, h=None, side=None, ends=True):
        """member from a to b, section w (along side) x h; side defaults to horizontal in the module frame"""
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); ax = d / L
        if side is None:
            side = np.cross(ax, Z) if abs(ax[2]) < .95 else X
        self.box(slot, (a + b) / 2, ax, side, (w / 2, (h or w) / 2, L / 2), tag, ends)

    def slab(self, slot, lo, hi, tag):
        """axis-aligned box in the module frame from corner lo to corner hi"""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); h = (hi - lo) / 2
        self.box(slot, (lo + hi) / 2, Z, X, (abs(h[0]), abs(h[1]), abs(h[2])), tag)

    def tube(self, slot, a, b, r, tag, n=8, rb=None, inward=False):
        self._add('pipe', slot, tag, (np.asarray(a, float), np.asarray(b, float), float(r), float(r if rb is None else rb), n, 1 if inward else 0))

    def cyl(self, slot, a, b, r, tag, n=10, cap=.12, capslot=None):
        """closed round member: band plus two shallow dished ends"""
        a, b = np.asarray(a, float), np.asarray(b, float); ax = nrm(b - a); self.tube(slot, a, b, r, tag, n)
        self.tube(capslot or slot, b, b + ax * max(r * cap, 1.), r, tag + ' end', n, rb=.5)
        self.tube(capslot or slot, a, a - ax * max(r * cap, 1.), r, tag + ' end', n, rb=.5)

    def pad(self, slot, frame, x, y, W, H, z0, top, tag, cut=0., lip=0., tilt=0., rim=None):
        P, U, Vv, N = [np.asarray(q, float) for q in frame]
        assert abs(abs(np.dot(np.cross(U, Vv), N)) - 1) < 1e-4, 'pad frame must be orthonormal'
        flip = 1 if np.dot(np.cross(U, Vv), N) > 0 else -1
        self._add('pad', slot, tag, (P, U, Vv, flip, (x, y, W, H, z0, top, cut, lip, tilt), rim))

    def items(self):
        out = []
        for k, (O, R) in enumerate(self.seats()):
            for j, r in enumerate(self.rows):
                w = move(r['kind'], r['row'], O, R); polys, solid = GEO[r['kind']](r['slot'], w)
                out.append({'kind': r['kind'], 'slot': r['slot'], 'tag': r['tag'], 'mod': self.name, 'layer': self.layer, 'seat': k, 'rowid': j,
                            'polys': polys, 'solid': solid})
        return out


class Model:
    def __init__(self):
        self.mods = []

    def mod(self, name, layer, runs=None):
        m = Mod(name, layer, runs or [(np.zeros(3), I3, np.zeros(3), 1)]); self.mods.append(m); return m

    def items(self):
        return [it for m in self.mods for it in m.items()]


# ------------------------------------------------------------------ C++ emission
def f(v, nd=2):
    s = ('%.*f' % (nd, v)).rstrip('0').rstrip('.')
    return ('0' if s in ('', '-0') else s) + ('.f' if '.' not in s else 'f')


def f3(v, unit=False):
    return '{' + ','.join((('%.6ff' % q) if unit else f(q, 3)) for q in v) + '}'


def rowtext(it):
    r, kind = it['row'], it['kind']
    if kind == 'bar':
        c, run, side, half, op = r
        run = nrm(run); side = nrm(np.asarray(side, float) - np.dot(side, run) * run)
        return '{%s,%d,%s,%s,%s,%s}' % (it['slot'], op, f3(c), f3(run, True), f3(side, True), f3(half))
    if kind == 'pipe':
        a, b, ra, rb, n, inw = r
        return '{%s,%d,%d,%s,%s,%s,%s}' % (it['slot'], n, inw, f3(a), f3(b), f(ra), f(rb))
    P, U, Vv, flip, g, rim = r
    return '{%s,%s,%s,%s,%s,%s,{%s}}' % (it['slot'], rim if rim else '-1', f(flip), f3(P), f3(nrm(U), True), f3(nrm(Vv), True),
                                         ','.join(('%.6ff' % q) if i == 8 else f(q) for i, q in enumerate(g)))


HEAD = '''    // Bar: centre, run, side, half sizes (side, run^side, run); Open leaves the two run faces out.
    struct Bar{int Slot,Open;float C[3],R[3],S[3],H[3];};
    // Cone: open band from A (radius Ra) to B (radius Rb); In = the visible side faces the axis.
    struct Cone{int Slot,Sides,In;float A[3],B[3],Ra,Rb;};
    // Plate: Metal::pad in the frame (P, U, V, (U^V)*Flip); G = x, y, width, height, Z0, Top, Cut, Lip, Tilt.
    struct Plate{int Slot,Rim;float Flip,P[3],U[3],V[3],G[9];};
    // Run: Count seats, seat k at O + Step*k with axes X, Y, Z (port frame, centimetres, a proper rotation).
    struct Run{int Count;float O[3],X[3],Y[3],Z[3],Step[3];};
    struct Seat{
        V3 O,X,Y,Z;
        V3 dir(const float* q)const{return X*q[0]+Y*q[1]+Z*q[2];}
        V3 at(const float* q)const{return O+dir(q);}
    };
    auto seat=[](const Run& r,int k){
        auto v=[](const float* q){return V3(q[0],q[1],q[2]);};
        return Seat{v(r.O)+v(r.Step)*double(k),v(r.X),v(r.Y),v(r.Z)};
    };
    auto layBars=[&M](const Bar* Table,int Num,const Seat& F){
        for(int i=0;i<Num;i++){
            const Bar& r=Table[i];
            const V3 Along=F.dir(r.R),Side=F.dir(r.S),C=F.at(r.C);
            const V3 Half[3]={Side*r.H[0],(Along^Side)*r.H[1],Along*r.H[2]};
            for(int a=0;a<3;a++){
                if(a==2&&r.Open)continue;
                for(int s:{-1,1}){
                    const V3 N=Half[a]*s,P=Half[(a+1)%3],Q=Half[(a+2)%3];
                    M.Sections[r.Slot].quad(C+N-P-Q,C+N+P-Q,C+N+P+Q,C+N-P+Q,N);
                }
            }
        }
    };
    auto layCones=[&M](const Cone* Table,int Num,const Seat& F){
        for(int i=0;i<Num;i++){
            const Cone& r=Table[i];
            const V3 A=F.at(r.A),B=F.at(r.B),Axis=(B-A).GetSafeNormal();
            const V3 S=(FMath::Abs(Axis.Z)<.9?Axis^V3::UpVector:Axis^V3::XAxisVector).GetSafeNormal(),T=Axis^S;
            for(int k=0;k<r.Sides;k++){
                const double a=2.*UE_PI*k/r.Sides,b=2.*UE_PI*(k+1)/r.Sides;
                const V3 P=S*FMath::Cos(a)+T*FMath::Sin(a),Q=S*FMath::Cos(b)+T*FMath::Sin(b);
                M.Sections[r.Slot].quad(A+P*r.Ra,A+Q*r.Ra,B+Q*r.Rb,B+P*r.Rb,(P+Q)*(r.In?-1.:1.));
            }
        }
    };
    auto layPlates=[&M](const Plate* Table,int Num,const Seat& F){
        for(int i=0;i<Num;i++){
            const Plate& r=Table[i];
            const V3 U=F.dir(r.U),W=F.dir(r.V);
            M.place(F.at(r.P),U,W,(U^W)*r.Flip);
            M.pad(r.Slot,r.G[0],r.G[1],r.G[2],r.G[3],r.G[4],r.G[5],r.G[6],r.G[7],r.G[8],r.Rim);
        }
    };
'''
KINDS = (('bar', 'Bar', 'Bars', 'layBars'), ('pipe', 'Cone', 'Cones', 'layCones'), ('pad', 'Plate', 'Plates', 'layPlates'))


def emit(model, name, comment):
    out = [comment.rstrip('\n'), 'static void %s(Metal& M){' % name, HEAD.rstrip('\n')]
    assert all(any(r['kind'] == k for m in model.mods for r in m.rows) for k, *_ in KINDS), 'every laying lambda must be used'
    for m in model.mods:
        seats = sum(n for *_, n in m.runs)
        out.append('    {   // %s [%s]: %d primitives on %d seat%s%s' % (m.name, m.layer, len(m.rows), seats, '' if seats == 1 else 's', ('. ' + m.note) if m.note else ''))
        calls = []
        for kind, typ, tab, fn in KINDS:
            mine = [r for r in m.rows if r['kind'] == kind]
            if not mine:
                continue
            out.append('        static const %s %s[]={' % (typ, tab))
            out += ['            %s, // %s' % (rowtext(r), r['tag']) for r in mine]
            out.append('        };')
            calls.append('%s(%s,int(sizeof(%s)/sizeof(%s[0])),F);' % (fn, tab, tab, tab))
        out.append('        static const Run Runs[]={')
        out += ['            {%d,%s,%s,%s,%s,%s},' % (n, f3(O), f3(R[0], True), f3(R[1], True), f3(R[2], True), f3(D)) for O, R, D, n in m.runs]
        out.append('        };')
        out.append('        for(const Run& r:Runs)for(int k=0;k<r.Count;k++){const Seat F=seat(r,k);%s}' % ''.join(calls))
        out.append('    }')
    out.append('}')
    return '\n'.join(out) + '\n'
