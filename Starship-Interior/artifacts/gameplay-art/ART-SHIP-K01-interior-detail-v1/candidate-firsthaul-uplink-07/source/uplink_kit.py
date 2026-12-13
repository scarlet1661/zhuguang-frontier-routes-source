# ZG-K01-FIRSTHAUL-UPLINK-07 kit: the three primitives relay_work.inl uses (bar, cone, plate), a Python port of
# WFBerth::Metal::pad / Batch::quad (same vertex order, same cap rule), the C++ emitter (plain tables, or one table
# repeated on the eight radiator blades) and the P1 solids the dress has to sit on.
# Relay frame, centimetres, UE(x,y,z) = site(y,x,z) * 100.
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


def cone_geo(slot, a, b, ra, rb, n):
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
        return (p(r[0]), p(r[1]), r[2], r[3], r[4])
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

    def tube(self, slot, a, b, r, tag, n=6, rb=None):
        self._add('pipe', slot, tag, (np.asarray(a, float), np.asarray(b, float), float(r), float(r if rb is None else rb), n))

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
        'pipe': '    // Cone: open band from A (radius Ra) to B (radius Rb); both ends end inside or on another part.\n',
        'pad': '    // Plate: Metal::pad in the frame (P, U, V, (U^V)*Flip); G = x, y, width, height, Z0, Top, Cut, Lip, Tilt.\n'}
FIELDS = {'bar': 'struct Bar{%sint Slot,Open;float C[3],R[3],S[3],H[3];};', 'pipe': 'struct Cone{%sint Slot,Sides;float A[3],B[3],Ra,Rb;};',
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
{i}        M.Sections[r.Slot].quad(A+P*r.Ra,A+Q*r.Ra,B+Q*r.Rb,B+P*r.Rb,P+Q);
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
        a, b, ra, rb, n = r
        return '{%s%s,%d,%s,%s,%s,%s}' % (head, it['slot'], n, f3(a), f3(b), f(ra), f(rb))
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


# ------------------------------------------------------------------ the eight radiator blades (RadiatorFan of P1)
MAST = V(1500., 17000., 0.)


def blade_frames():
    """(origin, axes) of each blade: x along the span from the mast axis, y up from the blade centre, z across (back is -z)"""
    out = []
    for n in range(8):
        A = .2 + math.pi * .25 * n
        span = V(math.sin(A), math.cos(A), 0.); t = V(math.cos(A), -math.sin(A), 0.)
        out.append((MAST + Z * (7200. + 1000. * (n % 2)), np.array([span, Z, t])))
    return out


BLADES = '''    // One blade is written once: x along the span from the mast axis, y up from the blade centre, z across
    // (the structure side is -z). Par 0 = even blades (seated on the lower collar), 1 = odd (hung from the upper), 2 = all.
    for(int n=0;n!=8;++n){
        const double Turn=.2+UE_PI*.25*n;
        // Author frame (east,north,Z) maps to (north,east,Z).
        const V3 Span(FMath::Sin(Turn),FMath::Cos(Turn),0.),Across(FMath::Cos(Turn),-FMath::Sin(Turn),0.);
        const V3 Origin(1500.,17000.,7200.+1000.*(n%2));
        auto Dir=[&](const float* q){return Span*q[0]+V3::UpVector*q[1]+Across*q[2];};
        auto At=[&](const float* q){return Origin+Dir(q);};'''


def radiator_p1():
    """P1 RadiatorFan and the mast around it (survey.json): blade slabs, edge rails, tip caps, root pipes, collars, mast"""
    S = {}
    for n, (O, R) in enumerate(blade_frames()):
        b = lambda c, h: ('obb', O + np.asarray(c, float) @ R, R, np.asarray(h, float))
        S['blade_%d' % n] = b((3800, 0, 0), (3000, 2400, 25))
        S['blade_%d_rail_top' % n] = b((3800, 2400, 0), (2990, 40, 42)); S['blade_%d_rail_bottom' % n] = b((3800, -2400, 0), (2990, 40, 42))
        S['blade_%d_tip' % n] = b((6780, 0, 0), (40, 2430, 38))
        z0, z1 = (-2500., 2425.) if n % 2 == 0 else (-2425., 2490.)
        S['blade_%d_root_pipe' % n] = ('seg', O + V(830, z0, 0) @ R, O + V(830, z1, 0) @ R, 40.)
    S['collar_46'] = ('seg', MAST + Z * 4650., MAST + Z * 4850., 860.)
    S['collar_105'] = ('seg', MAST + Z * 10500., MAST + Z * 10700., 860.)
    S['band_100'] = ('seg', MAST + Z * 10000., MAST + Z * 10400., 810.)
    return S


# ------------------------------------------------------------------ P1 ApproachCrown (relay) solids, from w02m_pieces.py
XA, XF, XM, YP, ZB, ZT, ROOF = 3855., 4095., 3975., 2400., 4350., 4650., 2310.
YI = 2180.                                             # lateral of the inner tower chords added by this ticket
DISH_Y = (-1400., 0., 1400.)
DISH_LIMIT = {-1400.: 445., 0.: 548., 1400.: 445.}
D_AX = nrm((1., 0., .35)); B_AX = np.cross(D_AX, Y)
STRUT_A = lambda x, d: V(x, d * 1615., 2342.)                       # roof end; x = 3850 aft / 4100 front
STRUT_B = lambda x, d: V(XA if x < XM else XF, d * 2365., 2912.)    # knee end


def obb(c, half, axes=None):
    return ('obb', np.asarray(c, float), np.eye(3) if axes is None else np.asarray(axes, float), np.asarray(half, float))


def beam_obb(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float); ax = nrm(b - a)
    s = nrm(np.cross(ax, Z) if abs(ax[2]) < .95 else X); t = np.cross(ax, s)
    return obb((a + b) / 2, (w / 2, w / 2, np.linalg.norm(b - a) / 2), [s, t, ax])


def dish_centre(a):
    return V(3995., a, 5050.) - D_AX * 110.


def crown():
    """name -> solid of the P1 relay ApproachCrown and its supports (collision and visible originals)"""
    S = {}
    for d in (-1, 1):
        n = 'L' if d < 0 else 'R'
        for x in (XA, XF):
            e = 'aft' if x < XM else 'front'
            S['post_%s_%s' % (n, e)] = obb((x, d * YP, 3800.), (45., 45., 850.))
            S['node_%s_%s' % (n, e)] = obb((x, d * 2400., 2930.), (48., 48., 25.))
            xf = 3850. if x < XM else 4100.
            S['foot_%s_%s' % (n, e)] = obb((xf, d * 1600., 2322.75), (45., 45., 12.5))
            S['strut_%s_%s' % (n, e)] = beam_obb((xf, d * 1615., 2342.), (x, d * 2365., 2912.), 50.)
        S['tie_%s' % n] = obb((XM, d * 1977.5, 2620.), (125., 18., 18.))
        S['beacon_plate_%s' % n] = obb((XM, d * YP, 4695.), (180., 60., 12.))
        S['beacon_%s' % n] = ('seg', V(XM, d * YP, 4769.), V(XM, d * YP, 4771.), 70.)
    for x in (XA, XF):
        e = 'aft' if x < XM else 'front'
        for z in (ZT, ZT - 300.):
            S['chord_%s_%s' % (e, 'top' if z == ZT else 'bottom')] = obb((x, 0., z), (36., 2400., 36.))
        for k in range(8):
            ya = -2400. + 600. * k
            S['diag_%s_%d' % (e, k)] = beam_obb((x, ya + 26.8, ZB + 13.4), (x, ya + 573.2, ZT - 13.4), 54.)
    for k, a in enumerate(DISH_Y):
        S['stand_%d' % k] = obb((XM, a, 4695.), (160., 100., 10.))
        S['pedestal_%d' % k] = beam_obb((XM, a, 4700.), V(3995., a, 5050.) - D_AX * 120., 60.)
    S['roof'] = obb((XM, 0., ROOF - 200.), (600., 2600., 200.))
    return S


# ------------------------------------------------------------------ P1 ServiceModule and its port tank (survey.json)
TANK = V(-9500., 9200., 4000.)                         # centre of the red tank, axis along relay Y


def module_p1():
    return {'P1 ServiceModule body': obb((-9500, 12000, 4000), (1400, 2200, 1000)),
            'P1 ServiceModule top': obb((-9500, 12000, 5380), (1200, 1600, 420)),
            'P1 tank body (r 7.00 m)': ('seg', TANK - Y * 340., TANK + Y * 340., 700.),
            'P1 tank ends (r 5.50 m)': ('seg', TANK - Y * 400., TANK + Y * 400., 550.),
            'P1 tank belt outboard': ('seg', TANK - Y * 240., TANK - Y * 180., 725.),
            'P1 tank belt inboard': ('seg', TANK + Y * 180., TANK + Y * 240., 725.),
            'P1 tank pipe': ('seg', V(-9500, 9570, 4000), V(-9500, 9830, 4000), 150.)}


# ------------------------------------------------------------------ the receiver bowls that stay as they are
def depth(r):
    return 123. + (r * r - 330. * 330.) / (4. * 248.)


def dish_polys(a):
    """port of the retained receiver code (machined ring, wind rim to Limit, tripod, feed)"""
    C = dish_centre(a); lim = DISH_LIMIT[a]; P = []
    ring = lambda r, t, h: C + D_AX * h + (math.cos(t) * Y + math.sin(t) * B_AX) * r
    for j in range(32):
        u, v = j * math.pi / 16., (j + 1) * math.pi / 16.
        P.append(('HardSteel', np.array([ring(288, u, 111), ring(330, u, 123), ring(330, v, 123), ring(288, v, 111)])))
        P.append(('Edge', np.array([ring(330, u, 123), ring(330, u, 65), ring(330, v, 65), ring(330, v, 123)])))
        P.append(('Edge', np.array([ring(278, u, 104), ring(292, u, 115), ring(292, v, 115), ring(278, v, 104)])))
        band = lambda m, l, h, r, k: P.append((m, np.array([ring(l, u, h), ring(r, u, k), ring(r, v, k), ring(l, v, h)])))
        for s in range(4):
            l, r = 330. + (lim - 17. - 330.) * s / 4., 330. + (lim - 17. - 330.) * (s + 1) / 4.
            h, k = depth(l), depth(r)
            band('Porcelain', l, h, r, k); band('HardSteel', l, h - 24., r, k - 24.)
            if j % 4 == 0:
                p, q = ring(l, u, h), ring(r, u, k); run = nrm(q - p); across = math.cos(u) * B_AX - math.sin(u) * Y
                P += pad_polys('Edge', (p + q) * .5, run, across, np.cross(run, across), 0, 0, np.linalg.norm(q - p) + 2., 12., -37., 2.6, 1., 1.)
        lp = depth(lim - 17.)
        band('Edge', lim - 17., lp, lim - 8., lp + 11.); band('Porcelain', lim - 8., lp + 11., lim, lp + 10.)
        band('Edge', lim, lp + 10., lim, lp - 29.); band('HardSteel', lim, lp - 29., lim - 17., lp - 24.)
    focus = C + D_AX * 248.
    for j in range(3):
        A = ring(178., j * 2. * math.pi / 3. + .18, 24.)
        axis = nrm(focus - A); across = nrm(np.cross(axis, D_AX)); L = np.linalg.norm(focus - A)
        for s in (1., -1.):
            P += pad_polys('Seal', (A + focus) * .5, axis, across, np.cross(axis, across) * s, 0., 0., L + 5., 24., -1., 11., 3., 2.)
    P += pad_polys('HardSteel', focus, Y, B_AX, D_AX, 0, 0, 103, 99, -34, 31, 32, 7)
    P += pad_polys('Glass', focus, Y, B_AX, D_AX, 0, 0, 72, 71, 30, 41, 26, 4)
    return P


ANCHOR = '        const V3 focus=Centre+D*248.;'      # dock_signals.py inserts receiver_rims.inl before this line, exactly once

DISH_CODE = '''    // Three receivers: machined ring, tripod and feed stay exactly as built; the
    // wind rim (receiver_rims.inl) is still inserted before the focus line below.
    const V3 Y=V3::YAxisVector;
    for(double a:{-1400.,0.,1400.}){
        const V3 D=V3(1.,0.,.35).GetSafeNormal(),B=D^Y;
        const V3 Centre=V3(3995,a,5050)-D*110.;
        auto Ring=[&](double r,double t,double h){return Centre+D*h+(FMath::Cos(t)*Y+FMath::Sin(t)*B)*r;};
        for(int j=0;j<32;j++){
            const double u=j*UE_PI/16.,v=u+UE_PI/16.;
            M.Sections[HardSteel].quad(Ring(288,u,111),Ring(330,u,123),Ring(330,v,123),Ring(288,v,111),D);
            M.Sections[Edge].quad(Ring(330,u,123),Ring(330,u,65),Ring(330,v,65),Ring(330,v,123),
                                     Ring(1,(u+v)*.5,0)-Centre);
            M.Sections[Edge].quad(Ring(278,u,104),Ring(292,u,115),Ring(292,v,115),Ring(278,v,104),D);
        }
        const V3 focus=Centre+D*248.;
        for(int j=0;j<3;j++){
            V3 A=Ring(178.,j*2.*UE_PI/3.+.18,24.);
            const V3 axis=(focus-A).GetSafeNormal(),across=(axis^D).GetSafeNormal();
            const double len=(focus-A).Size();
            for(double s:{1.,-1.}){
                M.place((A+focus)*.5,axis,across,(axis^across)*s);
                M.pad(Seal,0.,0.,len+5.,24.,-1.,11.,3.,2.);
            }
        }
        M.place(focus,Y,B,D);M.pad(HardSteel,0,0,103,99,-34,31,32,7);M.pad(Glass,0,0,72,71,30,41,26,4);
    }
'''
