# ART-WORLD-02 P1 (Claude, MAIN262 / MAIN264): meadow (12) and relay (13) near modules + the crown support subgroups, three LODs.
# Dimensions, pivots and placement follow r4 / MAIN262 pieces[]: silhouettes are kept; P1 adds what the concept lacked
#   structure   hub collars / node section that every link, spoke, tank saddle and boom lands on; greenhouse spokes converge on the hub;
#               habitation level cores; container stacks on corner posts; relay link end plate on the mast chord; radiator collars
#   members     braced trusses (r4 orientation), framed mirrors / solar / radiator panels, drum stringers, dish feed tripods
#   surfaces    glazing bands (separate glass child), window strips, hazard / identity paint, beacons (FLIGHT-01 amber / teal family)
#   mouth       MAIN262 sign face + two beacon skins on the installed header (<= 5 cm, NoCollision); crown body as P0; four supports
#               from the measured 23.10 m roof to the crown feet inside the two exception prisms (ApproachCrownSupport_*)
# build(station, piece, lod) -> {child: Mesh}; child '' is the opaque piece, 'Glass' the glazing child.
import math
import numpy as np
import w02m_kit as K

SLOTS = {'hull': 'MI_AGP006_HullPanel', 'dark': 'MI_AGP006_StructureDark', 'amber': 'MI_AGP006_HazardAmber', 'green': 'MI_AGP006_PaintGreen',
         'rust': 'MI_AGP006_RustPaint', 'win': 'MI_AGP006_WindowWarm', 'beacon': 'MI_AGP006_Beacon', 'glass': 'MI_AGP006_GreenhouseGlass',
         'white': 'MI_AGP006_TurbineWhite', 'solar': 'MI_W02_SolarCell', 'mirror': 'MI_W02_Mirror', 'red': 'MI_W02_SignalRed',
         'port': 'MI_MK_Emissive_PortAmber', 'stbd': 'MI_MK_Emissive_StarboardTeal'}
X, Y, Z = np.eye(3)
SM, SR = np.array([165.0, 15.0, 0.0]), np.array([170.0, 15.0, 0.0])
PIECES = {'meadow': ['Hub', 'HangarLink', 'GreenhouseA', 'GreenhouseA_Mirrors', 'GreenhouseB', 'GreenhouseB_Mirrors', 'Tanks', 'SolarWing', 'Habitation',
                     'StorageYard', 'BerthSigns', 'ApproachCrown', 'ApproachCrownSupport'],
          'relay': ['Mast', 'MastPods', 'MastBeacons', 'DishA', 'DishB', 'DishC', 'RadiatorFan', 'RingAntenna', 'ServiceModule', 'ServiceTrusses', 'HangarLink',
                    'BerthSigns', 'ApproachCrown', 'ApproachCrownSupport']}
LOGICAL = {'ApproachCrownSupport': 'ApproachCrown'}                   # sub-piece -> MAIN262 logical piece
CHUNKS = {('meadow', 'Hub'): 2, ('relay', 'Mast'): 4, ('relay', 'MastPods'): 2, ('relay', 'MastBeacons'): 4}
ROOF, ROOF_GAP = 23.1, 0.0025                                         # MAIN262 measured roof top; support feet 2.5 mm above (0..5 mm)


def sg(n, lod, lo=6):
    return max(lo, int(round(n * (1.0, 0.625, 0.375)[lod] / 2)) * 2)


def axes_from(u, v):
    u = K.nrm(u); v = K.nrm(v - np.dot(v, u) * u)
    return np.array([u, v, np.cross(u, v)])


def stepped(base, feats, z0, z1, base_slot='hull'):
    """profile points along t from z0 to z1 at radius base with raised / recessed features (t0, t1, r, slot); recess side walls dark"""
    pts, sl = [(z0, base)], []
    for t0, t1, r, s in sorted(feats):
        if t1 <= z0 or t0 >= z1:
            continue
        pts += [(t0, base), (t0, r), (t1, r), (t1, base)]; sl += [base_slot, s if r > base else 'dark', s, s if r > base else 'dark']
    pts.append((z1, base)); sl.append(base_slot)
    out, osl = [pts[0]], []                                          # drop zero-length spans
    for p, s in zip(pts[1:], sl):
        if abs(p[0] - out[-1][0]) < 1e-9 and abs(p[1] - out[-1][1]) < 1e-9:
            continue
        out.append(p); osl.append(s)
    return out, osl


# ================================================================ shared kit
def hangar_link(M, x1, lod, relay):
    """K-HangarLink: r4 braced truss (6 m, rod 0.7, diamond about x) from x 132.5 + pressurised tube + end hatch frame; relay: end plate
    on the mast corner chord. The hangar end stays outside original-assembly-preserve (I-03 pending)."""
    a, b = np.array([132.5, 15.0, 0.0]), np.array([x1, 15.0, 0.0])
    M.el('link_truss'); ax, u, v, _ = K.truss(M, a, b, 6.0, 0.7, 'dark', 'dark', lod=lod)
    M.el('link_tube', proxy='cover:link_truss')
    tube_end = 154.5 if not relay else x1 - 0.3
    prof, sl = stepped(2.2, [(t, t + 0.6, 2.5, 'dark') for t in np.arange(3.6, tube_end - 133.2 - 1.0, 6.0)] if lod < 2 else [], 0.0, tube_end - 133.2)
    K.lathe(M, (133.2, 15, 0), X, [(0.0, 0)] + prof + [(tube_end - 133.2, 0)], sg(24, lod), ['amber'] + sl + ['hull'], proxy=None)
    M.el('link_hatch_frame')
    K.box(M, (132.85, 15, 0), (0.25, 3.45, 3.45), np.array([X, u, v]), 'amber')
    if relay:
        M.el('link_mast_plate')
        K.box(M, (b[0] - 0.2, 15, 0), (0.25, 3.6, 3.6), np.array([X, u, v]), 'dark')      # x 161.95 .. 162.45: chord ends inside
        M.el('link_mast_clamp')
        K.box(M, (162.93, 15, 0), (1.0, 1.0, 1.6), np.array([[0.70710678, 0.70710678, 0], [-0.70710678, 0.70710678, 0], Z]), 'amber')


def yspan(y0, y1):
    """centre / half of a box spanning y0..y1 (sign layers get distinct depths: no two overlapping faces share a plane)"""
    return (y0 + y1) / 2, (y1 - y0) / 2


def berth_signs(M, station, lod):
    """MAIN262 mounts: sign face (16 x 2.4 m plate + trim, inside 20 x 3) and two beacon lenses on the installed header, all in
    y 48.705 .. 48.75 (header face 48.70, mount 48.75); identity token only, the station text is runtime-drawn"""
    M.el('sign_face', 'decoration', reason='MAIN262 signsAndBeacons.mouthSurfaceException: header-bound graphic <= 5 cm on the installed header, NoCollision')
    yc, hy = yspan(48.705, 48.745); K.box(M, (0, yc, 18.3), (8.0, hy, 1.2), slot='dark', proxy=False)          # plate z 17.1 .. 19.5
    yc, hy = yspan(48.72, 48.75)
    for z in (19.45, 17.15):
        K.box(M, (0, yc, z), (7.94, hy, 0.06), slot='amber', proxy=False)
    yc, hy = yspan(48.718, 48.749)
    for x in (-7.95, 7.95):
        K.box(M, (x, yc, 18.3), (0.06, hy, 1.19), slot='amber', proxy=False)
    tx, tz = -6.6, 18.3                                              # station identity token (left of the runtime text field)
    if station == 'meadow':                                           # wheat ear: stalk + 3 pairs of grains + top grain
        yc, hy = yspan(48.728, 48.748); K.box(M, (tx, yc, tz - 0.2), (0.05, hy, 0.75), slot='amber', proxy=False)
        for zz in (tz - 0.35, tz + 0.05, tz + 0.45):
            for s in (-1, 1):
                a = math.radians(35) * s; A = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
                yc, hy = yspan(48.726, 48.750) if s < 0 else yspan(48.727, 48.749)
                K.box(M, (tx + s * 0.16, yc, zz), (0.09, hy, 0.2), A, 'amber', proxy=False)
        yc, hy = yspan(48.729, 48.7495); K.box(M, (tx, yc, tz + 0.78), (0.08, hy, 0.18), slot='amber', proxy=False)
    else:                                                             # dish: bowl arc + feed boom + mast
        for k in range(7):
            a = math.radians(200 + 20 * k); yc, hy = yspan(48.726, 48.750) if k % 2 == 0 else yspan(48.727, 48.749)
            p = (tx + 0.55 * math.cos(a), yc, tz + 0.15 + 0.55 * math.sin(a))
            A = np.array([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [math.cos(a), 0, math.sin(a)]])
            K.box(M, p, (0.11, hy, 0.05), A, 'amber', proxy=False)
        yc, hy = yspan(48.728, 48.748); K.box(M, (tx, yc, tz + 0.05), (0.04, hy, 0.35), slot='amber', proxy=False)
        yc, hy = yspan(48.729, 48.7495); K.box(M, (tx, yc, tz - 0.62), (0.06, hy, 0.25), slot='amber', proxy=False)
    M.el('beacon_left', 'decoration', reason='MAIN262 beacon skin (left amber), emissive lens <= 5 cm on the installed header, NoCollision')
    K.box(M, (-20.0, 48.7275, 20.5), (0.18, 0.0225, 0.38), slot='port', proxy=False)
    M.el('beacon_right', 'decoration', reason='MAIN262 beacon skin (right teal), emissive lens <= 5 cm on the installed header, NoCollision')
    K.box(M, (20.0, 48.7275, 20.5), (0.18, 0.0225, 0.38), slot='stbd', proxy=False)


def crown_supports(M, station, lod):
    """ApproachCrownSupport_Left / _Right: per side two struts from the roof mounts (x +-16, y 38.5 / 41) to nodes under the crown
    feet, a tie between them; feet 2.5 mm above the 23.10 m roof; everything inside the MAIN262 exception prisms"""
    xf = 21.55 if station == 'meadow' else 23.55                     # inner face of the P0 crown foot (post) on each side
    yposts = (38.5, 41.0) if station == 'meadow' else (38.55, 40.95)
    for side, name in ((-1, 'Left'), (1, 'Right')):
        for ym, yp, tag in ((38.5, yposts[0], 'aft'), (41.0, yposts[1], 'front')):
            M.el('ApproachCrownSupport_%s_%s' % (name, tag)); m0 = M.mark()
            K.box(M, (side * 16.0, ym, ROOF + ROOF_GAP + 0.125), (0.45, 0.45, 0.125), slot='dark', proxy=False)          # foot plate
            xn = side * (xf + 0.45)                                  # node 3 cm wider than the crown foot section (no shared face planes)
            K.box(M, (xn, yp, 29.3), (0.48, 0.48, 0.25), slot='dark', proxy=False)
            K.beam(M, (side * 16.15, ym, ROOF + 0.32), (side * (xf + 0.1), yp, 29.12), 0.5, 'amber', proxy=False)       # strut
            M.hullof(m0)
        M.el('ApproachCrownSupport_%s_tie' % name)
        xm = side * (16.0 + xf) / 2
        K.box(M, (xm, (38.5 + 41.0) / 2, 26.2), (0.18, 1.25, 0.18), slot='dark')


# ================================================================ meadow
def hub(lod):
    M = K.Mesh('Hub', lod); s = sg(32, lod); big = lod < 2
    feats = [(-106, -90, 10.4, 'dark'), (-58.5, -51.5, 11.5, 'hull'), (-26, 6, 11.5, 'hull'), (96.5, 103.5, 11.5, 'hull'), (126, 134, 10.0, 'dark')]
    if big:
        feats += [(z, z + 1.6, 9.5, 'dark') for z in (-80.8, -44.0, 24.0, 50.0, 78.0, 112.0)]
        feats += [(z, z + 2.0, 8.85, 'win') for z in (-70.0, -36.0, 12.0, 34.0, 64.0)]
    prof, sl = stepped(9.0, feats, -118.6, 147.6)
    full = [(-120.0, 0), (-120.0, 7.6)] + prof + [(149.0, 7.6), (149.0, 2.6), (152.5, 2.6), (152.5, 0)]
    fsl = ['dark', 'dark'] + sl + ['dark', 'dark', 'dark', 'dark']
    cut = next(i for i, p in enumerate(full) if p[0] > 15.0)          # split at z 15 (plain hull there): two chunks, open seam rings
    lo_, hi_ = full[:cut] + [(15.0, 9.0)], [(15.0, 9.0)] + full[cut:]
    bands0 = [(-120, -106), (-106, -90), (-90, -58.5), (-58.5, -51.5), (-51.5, -26), (-26, 6), (6, 15)]
    bands1 = [(15, 96.5), (96.5, 103.5), (103.5, 126), (126, 134), (134, 152.5)]
    M.el('hub'); M.chunk = 0; K.lathe(M, SM, Z, lo_, s, fsl[:cut], bands=bands0)
    M.chunk = 1; K.lathe(M, SM, Z, hi_, s, fsl[cut - 1:], bands=bands1)
    M.el('hub_beacon')
    dome = [(152.45, 0), (152.45, 3.55)] + [(152.45 + 3.55 * math.sin(math.pi / 2 * j / 5), 3.55 * math.cos(math.pi / 2 * j / 5)) for j in range(1, 5)] + [(156.0, 0)]
    K.lathe(M, SM, Z, dome, sg(16, lod), 'beacon')
    return {'': M}


def greenhouse(lod, k):
    xc, zc, r, hl = ((265.0, 100.0, 44.0, 100.0), (245.0, -55.0, 30.0, 66.0))[k]; C = np.array([xc, 15.0, zc]); s = sg(48, lod)
    M = K.Mesh('Greenhouse' + 'AB'[k], lod); G = K.Mesh('Greenhouse%s_Glass' % 'AB'[k], lod)
    bands = [(j * hl / 3.6 - hl / 13, j * hl / 3.6 + hl / 13) for j in range(-3, 4)]
    body, sl = [(-hl + 3, r)], []
    for t0, t1 in bands:                                             # LOD0 framed recess; LOD1 plain recess; LOD2 plain drum (glass proud)
        if lod == 0:
            pts = [(t0 - 1.0, r), (t0 - 1.0, r + 0.5), (t0, r + 0.5), (t0, r - 0.5), (t1, r - 0.5), (t1, r + 0.5), (t1 + 1.0, r + 0.5), (t1 + 1.0, r)]
            ss = ['hull', 'dark', 'dark', 'dark', 'dark', 'dark', 'dark', 'dark']
        elif lod == 1:
            pts = [(t0, r), (t0, r - 0.5), (t1, r - 0.5), (t1, r)]; ss = ['hull', 'dark', 'dark', 'dark']
        else:
            pts, ss = [], []
        body += pts; sl += ss
    body.append((hl - 3, r)); sl.append('hull')
    prof = [(-hl - 11, 0), (-hl - 11, 9.0), (-hl - 10.2, 12.0), (-hl - 3, 12.0), (-hl - 3, r + 2), (-hl + 3, r + 2)] + body + \
           [(hl - 3, r + 2), (hl + 3, r + 2), (hl + 3, 12.0), (hl + 10.2, 12.0), (hl + 11, 9.0), (hl + 11, 0)]
    psl = ['dark', 'dark', 'dark', 'green', 'green', 'green'] + sl + ['green', 'green', 'green', 'dark', 'dark', 'dark']
    nst = (24, 16, 0)[lod]
    M.el('drum')
    K.lathe(M, C, Y, prof, s, psl, bands=[(-hl - 11, -hl - 3), (-hl - 3, -hl + 3), (-hl + 3, hl - 3, r + 0.85), (hl - 3, hl + 3), (hl + 3, hl + 11)])
    ax, u, w = K.frame(Y)
    for i in range(nst):                                             # stringers riding on the frame rings over the glazing
        a = 2 * math.pi * (i + 0.5) / nst; rad = u * math.cos(a) + w * math.sin(a); tan = np.cross(Y, rad)
        K.box(M, C + rad * (r + 0.55), (0.3, 0.25, hl - 2.7), np.array([tan, rad, Y]), 'dark', proxy=False)
    for t0, t1 in bands:                                             # glazing child: open strips (outward) over the dark recess floor
        G.el('glazing_%+d' % round(t0), 'decoration', reason='glazing skin over the recessed drum floor (covered by the drum proxy)')
        rg = r - 0.15 if lod < 2 else r + 0.15                        # LOD2 drum has no recess: the glass rides 15 cm proud
        K.lathe(G, C, Y, [(t0, rg), (t1, rg)], s, 'glass', proxy=None)
    M.el('spokes')                                                   # two trusses from the drum side into the hub collar at zc
    for dy in (-45.0, 45.0):
        th = math.radians(35.0) * np.sign(dy); a_ = np.array([xc - r + 0.8, 15 + dy, zc]); b_ = np.array([165 + 10.7 * math.cos(th), 15 + 10.7 * math.sin(th), zc])
        K.truss(M, a_, b_, 3.0, 0.45, 'dark', 'dark', bay=6.0, lod=lod)
    return {'': M, 'Glass': G}


def mirrors(lod, k):
    xc, zc, r, hl = ((265.0, 100.0, 44.0, 100.0), (245.0, -55.0, 30.0, 66.0))[k]; C = np.array([xc, 15.0, zc])
    M = K.Mesh('Greenhouse%s_Mirrors' % 'AB'[k], lod)
    for e in (-1, 1):
        cp = C + Y * e * (hl + 19) + Z * (r + 4); u = X; v = K.nrm((0, e * .55, 1)); w = np.cross(u, v); f = w if np.dot(C - cp, w) > 0 else -w
        A = np.array([u, v, w]); hu, hv = r + 8, 26.0
        M.el('mirror_%s' % ('aft' if e < 0 else 'fwd')); m0 = M.mark()
        fs = ['dark', 'dark', 'dark', 'dark', 'mirror' if np.dot(f, w) < 0 else 'dark', 'mirror' if np.dot(f, w) > 0 else 'dark']
        K.box(M, cp, (hu, hv, 0.25), A, fs, proxy=False)
        for sv in (-1, 1):
            K.box(M, cp + v * sv * hv, (hu + 0.4, 0.5, 0.45), A, 'dark', proxy=False)
        for su in (-1, 1):
            K.box(M, cp + u * su * hu, (0.5, hv + 0.3, 0.4), A, 'dark', proxy=False)
        for uu in (-hu / 2, 0.0, hu / 2):                            # back ribs (all LODs: the struts land on them)
            K.box(M, cp + u * uu - f * 0.6, (0.3, hv - 0.6, 0.45), np.array([u, v, f]), 'dark', proxy=False)
        M.obb(m0, A)
        M.el('mirror_%s_struts' % ('aft' if e < 0 else 'fwd'))
        for su in (-1, 1):
            p0 = C + Y * e * (hl + 7) + X * su * 6 + Z * 9.5
            p1 = cp + u * su * hu / 2 - v * 14 - f * 1.0
            K.beam(M, p0, p1, 1.2, 'dark')
    return {'': M}


def tanks(lod):
    M = K.Mesh('Tanks', lod)
    for i in range(5):
        a = 1.25 * i; dr = np.array([math.cos(a), math.sin(a), 0.0]); zc = -95.0 - 6 * (i % 2); c = SM + dr * 22 + Z * zc
        M.el('tank_%d' % i); m0 = M.mark()
        K.sphere(M, c, 11.0, sg(24, lod), max(6, sg(12, lod)), 'hull' if i % 2 else 'green', band=(0.6, 11.3, 'dark'), proxy=False)
        K.lathe(M, c, Z, [(10.6, 0), (10.6, 1.2), (12.0, 1.2), (12.0, 0)], sg(12, lod), 'amber', proxy=None)
        M.desc('sphere', c=c, r=11.3, extra=np.array([c + Z * 12.0 + X * 1.25 + Y * 1.25, c + Z * 12.0 - X * 1.25 + Y * 1.25,
                                                      c + Z * 12.0 + X * 1.25 - Y * 1.25, c + Z * 12.0 - X * 1.25 - Y * 1.25]))
        M.el('tank_%d_saddle' % i); m1 = M.mark(); t = np.cross(Z, dr)
        for dz in (-3.0, 3.0):
            r_in, r_out = 9.8, 22 - math.sqrt(121 - dz * dz) + 0.4
            K.box(M, SM + Z * (zc + dz) + dr * ((r_in + r_out) / 2), ((r_out - r_in) / 2, 0.8, 0.6), np.array([dr, t, Z]), 'dark', proxy=False)
        if lod < 2:
            K.lathe(M, SM + Z * zc + dr * 9.8, dr, [(0, 0), (0, 0.5), (1.8, 0.5), (1.8, 0)], 8, 'amber', proxy=None)
        M.obb(m1, np.array([dr, t, Z]))
    return {'': M}


def solar_wing(lod):
    M = K.Mesh('SolarWing', lod)
    M.el('root_joint')
    K.lathe(M, (165, 6.0, 130), -Y, [(0, 0), (0, 2.6), (0.6, 2.6), (0.6, 2.2), (4.0, 2.2), (4.0, 0)], sg(16, lod), 'dark')
    M.el('boom'); K.beam(M, (165, 2.3, 130), (165, -135.0, 130), 2.4, 'hull')
    v = K.nrm((1, 0, 0.2)); w = np.cross(Y, v); A = np.array([Y, v, w])
    for k in range(3):
        c = np.array([165.0, 15 - 60 - 40 * k, 130.0])
        M.el('panel_%d' % k); m0 = M.mark()
        K.box(M, c, (18.0, 16.0, 0.3), A, ['dark', 'dark', 'dark', 'dark', 'solar', 'solar'], proxy=False)
        for sv in (-1, 1):
            K.box(M, c + v * sv * 16.0, (18.35, 0.4, 0.42), A, 'dark', proxy=False)
        for su in (-1, 1):
            K.box(M, c + Y * su * 18.0, (0.4, 16.2, 0.38), A, 'dark', proxy=False)
        if lod == 0:                                                 # cell divider bars on both faces (u / v bars at distinct depths)
            for sv in (-5.33, 5.33):
                for sw in (-1, 1):
                    K.box(M, c + v * sv + w * sw * 0.33, (17.9, 0.12, 0.045), A, 'dark', proxy=False)
            for su in (-9.0, 9.0):
                for sw in (-1, 1):
                    K.box(M, c + Y * su + w * sw * 0.32, (0.12, 15.9, 0.045), A, 'dark', proxy=False)
        M.obb(m0, A)
        M.el('clamp_%d' % k); _, bu, bv = K.frame(-Y)
        K.box(M, c, (1.6, 1.6, 2.5), np.array([bu, bv, -Y]), 'dark')
    return {'': M}


def habitation(lod):
    M = K.Mesh('Habitation', lod); Hc = np.array([150.0, -85.0, -40.0]); A = np.array([Y, Z, X])
    for k in range(4):
        c = Hc + np.array([6.0 * k, 0, 14.0 * k]); hx = 26.0 - 3 * k
        M.el('module_%d' % k); K.cbox(M, c, (16.0, 6.0, hx), 1.5, A, 'hull')
        M.el('module_%d_windows' % k, 'decoration', reason='lit window strips proud 0.3 m of the module wall (glow surface, inside the module proxy margin)', proxy='none')
        for s_ in (-1, 1):
            K.box(M, c + np.array([0, s_ * 16.1, 1.0]), (22.0 - 3 * k, 0.2, 1.3), slot='win', proxy=False)
        if lod < 2:
            M.el('module_%d_roof' % k)
            K.box(M, c + np.array([0, 0, 6.4]), (8.0, 6.0, 0.6), slot='dark')
    M.el('cores')
    for x in (156.0, 171.0):
        K.cbox(M, (x, -85.0, -19.0), (2.5, 3.0, 26.5), 0.6, np.eye(3), 'dark')
    M.el('link_truss'); K.truss(M, (176.0, -85.0, -20.0), (156.0, 15.0, -20.0), 5.0, 0.6, 'dark', 'dark', bay=10.0, lod=lod)
    return {'': M}


def storage_yard(lod):
    M = K.Mesh('StorageYard', lod); Cs = np.array([205.0, 105.0, -10.0])
    M.el('deck'); K.box(M, Cs + (0, 0, -16), (30.0, 18.0, 1.2), slot='dark')
    for x in (175.0, 235.0):
        for y in (87.0, 123.0):
            M.el('post_%d_%d' % (x, y)); K.beam(M, (x, y, -26.4), (x, y, 12.4), 1.4, 'dark')
    for y in (87.0, 123.0):
        M.el('rail_%d' % y); K.box(M, (205.0, y, 12.0), (30.6, 0.5, 0.6), slot='dark')
    cols = ('amber', 'green', 'rust')
    for i in range(5):
        for j in range(2):
            x, y = 181.0 + 12 * i, 97.0 + 16 * j
            M.el('stack_%d_%d' % (i, j)); m0 = M.mark()
            for l in range(3):
                zb = -24.82 + 7.18 * l
                K.box(M, (x, y, zb + 3.6), (5.6, 6.5, 3.55), slot=cols[(i + j + l) % 3], proxy=False)
                if lod < 2:                                          # corner posts overlap the next level by 2 cm; alternate 1 cm in size
                    hp = 0.2 + 0.01 * (l % 2)
                    for sx in (-1, 1):
                        for sy in (-1, 1):
                            K.box(M, (x + sx * 5.45, y + sy * 6.35, zb + 3.6), (hp, hp, 3.6), slot='dark', proxy=False)
                if lod == 0:                                         # door bars on the +x end
                    for dy in (-2.2, 2.2):
                        K.box(M, (x + 5.62, y + dy, zb + 3.6), (0.06, 0.12, 3.2), slot='dark', proxy=False)
            M.obb(m0, np.eye(3))
    M.el('crane_base'); K.lathe(M, (235.0, 123.0, 12.3), Z, [(0, 0), (0, 2.0), (2.1, 2.0), (2.1, 0)], sg(16, lod), 'dark')
    M.el('crane_boom'); K.beam(M, (235.0, 123.0, 13.6), (195.0, 165.0, 24.0), 2.2, 'amber')
    M.el('crane_hook'); m0 = M.mark()
    K.box(M, (195.0, 165.0, 17.6), (0.08, 0.08, 5.5), slot='dark', proxy=False)
    K.box(M, (195.0, 165.0, 12.2), (0.7, 0.7, 0.9), slot='amber', proxy=False)
    M.obb(m0, np.eye(3))
    M.el('link_truss'); K.truss(M, (175.0, 87.0, -10.0), (173.6, 21.0, -10.0), 5.0, 0.6, 'dark', 'dark', bay=10.0, lod=lod)
    M.el('greenhouse_bracket')                                       # closes the r4 2 m gap to the GreenhouseB end ring (structural tie)
    K.beam(M, (235.0, 87.0, -25.0), (235.0, 83.4, -25.8), 0.9, 'dark')
    return {'': M}


def crown_meadow(lod):
    M = K.Mesh('ApproachCrown', lod); G = K.Mesh('ApproachCrown_Glass', lod); R, zc, seg = 22.0, 30.5, (18, 12, 9)[lod]
    arc = lambda rr, a, y: np.array([rr * math.cos(a), y, zc + rr * math.sin(a)])
    for yy in (38.5, 41.0):
        M.el('rib_%s' % ('aft' if yy < 40 else 'front'), proxy='cover:crown_sectors')
        path = [np.array([R, yy, 29.5])] + [arc(R, math.pi * k / seg, yy) for k in range(seg + 1)] + [np.array([-R, yy, 29.5])]
        K.sweep_rect(M, path, Y, 0.45, 0.45, 'green', proxy=False)
    M.el('purlins', proxy='cover:crown_sectors')
    for k in range(7):
        a = math.pi * k / 6; rad = np.array([math.cos(a), 0, math.sin(a)]); tan = np.array([-math.sin(a), 0, math.cos(a)])
        K.box(M, arc(R, a, 39.75), (1.25, 0.36, 0.36), np.array([Y, rad, tan]), 'dark', proxy=False)
    M.el('crown_sectors')                                             # six 30-degree sectors of the arch band (ribs + purlins)
    for k in range(6):
        a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6; pts = []
        for a in np.linspace(a0, a1, 4):                             # inner 21.2 m: below the LOD2 rib chords (21.22 m)
            for rr in (21.2, (R + 0.45) / math.cos(math.pi / seg)):
                for yy in (38.05, 41.45):
                    pts.append(arc(rr, a, yy))
        if k == 0 or k == 5:
            xs = R if k == 0 else -R
            pts += [np.array([xs + sx * 0.45, yy, 29.5]) for sx in (-1, 1) for yy in (38.05, 41.45)]
        M.desc('hull', points=np.array(pts))
    G.el('glazing', 'decoration', reason='arch glazing slab 4 cm under the ribs (covered by the crown sector proxies)')
    gpath = [arc(21.6, math.pi * k / seg, 39.75) for k in range(seg + 1)]
    K.sweep_rect(G, gpath, Y, 0.85, 0.02, 'glass', proxy=False)
    return {'': M, 'Glass': G}


# ================================================================ relay
MAST_N, MAST_Z = 51, (-200.0, 420.0)
MAST_CUTS = (0, 13, 26, 39, 51)


def mast(lod):
    M = K.Mesh('Mast', lod); z0, z1 = MAST_Z; bayL = (z1 - z0) / MAST_N
    for c in range(4):
        i0, i1 = MAST_CUTS[c], MAST_CUTS[c + 1]; M.chunk = c
        M.el('mast_c%d' % c)
        K.truss(M, SR + Z * (z0 + bayL * i0), SR + Z * (z0 + bayL * i1), 10.0, 1.1, 'hull', 'dark', lod=lod, n=i1 - i0,
                open_ends=(c > 0, c < 3), node_ends=(True, c == 3))
    _, u, v = K.frame(Z)
    for c, zc in ((0, z0 - 0.35), (3, z1 + 0.35)):                 # caps: chords sink 5 cm into them
        M.chunk = c; M.el('mast_cap_%s' % ('bottom' if c == 0 else 'top'))
        K.box(M, SR + Z * zc, (5.8, 5.8, 0.4), np.array([u, v, Z]), 'dark')
    for zc in (100.0, 200.0, 300.0):
        M.chunk = next(c for c in range(4) if z0 + bayL * MAST_CUTS[c] <= zc < z0 + bayL * MAST_CUTS[c + 1])
        M.el('band_%d' % zc); K.lathe(M, SR, Z, [(zc, 0), (zc, 8.1), (zc + 4, 8.1), (zc + 4, 0)], 16, 'red')
    return {'': M}


def mast_pods(lod):
    M = K.Mesh('MastPods', lod)
    for c, (zc, r) in enumerate(((60.0, 9.0), (240.0, 8.0))):
        M.chunk = c; M.el('pod_%d' % c)
        rings = max(6, sg(14, lod)); prof = [(-r * math.cos(math.pi * j / rings), r * math.sin(math.pi * j / rings)) for j in range(rings + 1)]
        prof = [(t, 0 if abs(q) < 1e-9 else q) for t, q in prof]
        lo = [p for p in prof if p[0] < -0.8]; mid = [p for p in prof if 0.8 < p[0] < 0.3 * r]; hi = [p for p in prof if p[0] > 0.42 * r]
        rb = math.sqrt(r * r - 0.64); r30, r42 = math.sqrt(r * r - (0.3 * r) ** 2), math.sqrt(r * r - (0.42 * r) ** 2)
        full = lo + [(-0.8, rb), (-0.8, r + 0.4), (0.8, r + 0.4), (0.8, rb)] + mid + [(0.3 * r, r30), (0.3 * r, r30 - 0.12), (0.42 * r, r42 - 0.12), (0.42 * r, r42)] + hi
        slf = ['hull'] * len(lo) + ['red', 'red', 'red'] + ['hull'] * (len(mid) + 1) + ['dark', 'win', 'dark'] + ['hull'] * len(hi)
        K.lathe(M, SR + Z * zc, Z, full, sg(24, lod), slf[:len(full) - 1], proxy=None)
        if lod < 2:
            for k in range(2):                                       # docking hatches on the equator belt
                d_ = np.array([math.cos(math.pi * k + 0.4), math.sin(math.pi * k + 0.4), 0])
                K.lathe(M, SR + Z * zc + d_ * (r - 0.6), d_, [(0, 0), (0, 1.8), (1.4, 1.8), (1.4, 0)], 12, 'dark', proxy=None)
        M.desc('sphere', c=SR + Z * zc, r=r + 1.0)                    # covers the belt (r + 0.4) and the hatch corners (9.96 m at r 9)
    return {'': M}


def mast_beacons(lod):
    M = K.Mesh('MastBeacons', lod)
    fixtures = ((0, -194.0, 2.2, (-199.6, -196.0)), (1, 71.5, 1.6, (68.8, 70.3)), (2, 250.5, 1.6, (247.8, 249.3)), (3, 426.0, 2.2, (420.6, 424.2)))
    for c, zc, r, (p0, p1) in fixtures:
        M.chunk = c; M.el('beacon_%d' % c); rp = 0.6 if r < 2 else 0.9
        K.lathe(M, SR, Z, [(p0, 0), (p0, rp), (p1, rp), (p1, 0)], sg(12, lod), 'dark', proxy=None)
        K.sphere(M, SR + Z * zc, r, sg(16, lod), max(6, sg(8, lod)), 'beacon', proxy=False)
        M.desc('sphere', c=SR + Z * zc, r=r, extra=np.array(K.circ_ring(SR, Z, X, Y, rp, p0, 8)))
        if c == 0:                                                   # lies inside the Mast chunk-0 truss envelope proxy
            M.el('beacon_0_crossbeam', proxy='cover:Mast/mast_c0')
            K.box(M, SR + Z * (-199.58), (7.4, 0.45, 0.4), slot='dark', proxy=False)   # bottom -199.98: clear of chord caps (-200) and cap top
    return {'': M}


def dish_piece(lod, k):
    zc, R, dv = ((310.0, 56.0, (.75, -.35, .55)), (175.0, 32.0, (-.6, .55, .3)), (-150.0, 20.0, (.2, .8, -.4)))[k]
    d = K.nrm(dv); base = SR + Z * zc; c = base + d * 14; M = K.Mesh('Dish' + 'ABC'[k], lod)
    M.el('collar'); K.lathe(M, SR, Z, [(zc - 1.5, 0), (zc - 1.5, 8.4), (zc + 1.5, 8.4), (zc + 1.5, 0)], 16, 'dark')
    M.el('arm'); m0 = M.mark()
    K.beam(M, base, base + d * 13.0, 2.5, 'dark', proxy=False)
    K.lathe(M, base + d * 12.6, d, [(0, 0), (0, 3.0), (0.9, 3.0), (0.9, 0)], 16, 'dark', proxy=None)       # same polygon in every LOD
    M.hullof(m0)
    M.el('dish')
    patches = {0: dict(n_ang=8, r_cuts=(0, 5, 10)), 1: dict(n_ang=6, r_cuts=(0, 5, 10)), 2: dict(n_ang=6, r_cuts=(0, 10))}[k]; patches.update(minRings=4, minSeg=sg(48, 2))
    K.dish(M, c, d, R, R * .32, 0.6, sg(48, lod), (10, 6, 4)[lod], 'white', 'hull', 'dark', patches=patches)
    f = R / (4 * .32); _, u, w = K.frame(d)
    feed = c + d * f
    for j in range(3):
        a = 2 * math.pi * j / 3 + 0.3; rho = 0.55 * R; foot = c + d * (.32 * R * 0.55 ** 2) + (u * math.cos(a) + w * math.sin(a)) * rho
        M.el('feed_strut_%d' % j); K.beam(M, foot, feed - d * 1.0, 0.5 if R > 25 else 0.35, 'dark')
    M.el('feed_horn')
    K.lathe(M, feed, -d, [(-2.0, 0), (-2.0, 1.6), (0.0, 1.6), (1.6, 0.9), (1.6, 0)], sg(12, lod), 'hull')
    return {'': M}


def radiator_fan(lod):
    M = K.Mesh('RadiatorFan', lod)
    for zc in (46.5, 105.0):
        M.el('collar_%d' % zc); K.lathe(M, SR, Z, [(zc, 0), (zc, 8.6), (zc + 2.0, 8.6), (zc + 2.0, 0)], 16, 'dark')
    for i in range(8):
        a = 2 * math.pi * i / 8 + .2; dr = np.array([math.cos(a), math.sin(a), 0]); t = np.cross(Z, dr); zc = 72.0 + 10 * (i % 2); c = SR + Z * zc + dr * 38
        A = np.array([dr, Z, t]); M.el('panel_%d' % i); m0 = M.mark()
        K.box(M, c, (30.0, 24.0, 0.25), A, ['dark', 'dark', 'dark', 'dark', 'white', 'white'], proxy=False)
        for sv in (-1, 1):
            K.box(M, c + Z * sv * 24.0, (29.9, 0.4, 0.42), A, 'dark', proxy=False)
        K.box(M, c + dr * 29.8, (0.4, 24.3, 0.38), A, 'dark', proxy=False)
        if lod < 2:
            for zz in (-12.0, 0.0, 12.0):
                for sw in (-1, 1):
                    K.box(M, c + Z * zz + t * sw * 0.3, (29.5, 0.15, 0.075), A, 'dark', proxy=False)
        z0, z1 = (47.0, zc + 24.25) if i % 2 == 0 else (zc - 24.25, 106.9)   # pipe ends inside the rims (no face on the plate edge)
        K.lathe(M, SR + dr * 8.3, Z, [(z0, 0), (z0, 0.4), (z1, 0.4), (z1, 0)], 8, 'hull', proxy=None)      # same polygon in every LOD (inside the panel box)
        M.obb(m0, A)
    return {'': M}


def ring_antenna(lod):
    M = K.Mesh('RingAntenna', lod); c = SR + Z * 395.0; ne = (24, 12, 0)[lod]
    M.el('hub_collar'); K.lathe(M, SR, Z, [(393.5, 0), (393.5, 8.6), (396.5, 8.6), (396.5, 0)], 16, 'dark')
    M.el('ring'); m0 = M.mark()
    K.torus(M, c, Z, 60.0, 1.2, sg(96, lod), (8, 6, 4)[lod], 'hull', proxy=None)
    _, u, w = K.frame(Z); tips = []
    for e in range(24):
        a = 2 * math.pi * (e + 0.5) / 24; dr = u * math.cos(a) + w * math.sin(a); t = np.cross(Z, dr)
        if e % (24 // ne if ne else 1) == 0 and ne:
            K.box(M, c + dr * 60 + Z * 2.5, (0.12, 0.12, 1.5), np.array([dr, t, Z]), 'white', proxy=False)
            K.box(M, c + dr * 60 + Z * 3.85, (0.1, 0.9, 0.1), np.array([dr, t, Z]), 'white', proxy=False)
        tips += [c + dr * 60 + Z * 4.0 + t * s_ * 0.9 + dr * q * 0.12 for s_ in (-1, 1) for q in (-1, 1)]
    for sct in range(12):                                            # 12 sectors of the ring tube incl. the element tips
        a0, a1 = 2 * math.pi * sct / 12, 2 * math.pi * (sct + 1) / 12; pts = []
        for a in (a0, a1):
            dr = u * math.cos(a) + w * math.sin(a)
            for rad in (61.2 / math.cos(math.pi / 12), 58.8):
                for zz in (-1.2, 1.2):
                    pts.append(c + dr * rad + Z * zz)
        mine = [p for p in tips if a0 <= (math.atan2(np.dot(p - c, w), np.dot(p - c, u)) % (2 * math.pi)) < a1]
        M.desc('hull', points=np.array(pts + mine))
    M.el('spokes')
    for i in range(6):
        a = 2 * math.pi * i / 6; dr = np.array([math.cos(a), math.sin(a), 0])
        K.beam(M, c + dr * 8.3, c + dr * 59.0, 0.8, 'dark')
    return {'': M}


def service_module(lod):
    M = K.Mesh('ServiceModule', lod); Cm = np.array([120.0, -95.0, 40.0]); A = np.array([Y, Z, X])
    M.el('body'); K.cbox(M, Cm, (14.0, 10.0, 22.0), 1.5, A, 'hull')
    M.el('top'); K.cbox(M, Cm + (0, 0, 13.8), (12.0, 4.2, 16.0), 1.0, A, 'hull')
    M.el('windows', 'decoration', reason='lit window strips proud 0.35 m of the module wall (glow surface)', proxy='none')
    for k in range(3):
        K.box(M, Cm + (0, -14.25, -5 + 5 * k), (18.0, 0.35, 0.7), slot='win', proxy=False)
    for s_, col in ((-1, 'red'), (1, 'hull')):
        cx = Cm[0] + s_ * 28
        M.el('tank_%s' % ('port' if s_ < 0 else 'stbd'))
        prof, sl = stepped(7.0, [(-2.4, -1.8, 7.25, 'dark'), (1.8, 2.4, 7.25, 'dark')] if lod < 2 else [], -3.4, 3.4, col)
        K.lathe(M, (cx, Cm[1], Cm[2]), X, [(-4.0, 0), (-4.0, 5.5)] + prof + [(4.0, 5.5), (4.0, 0)], sg(24, lod), [col, col] + sl + [col, col])
        M.el('tank_%s_pipe' % ('port' if s_ < 0 else 'stbd'))
        x0 = cx - s_ * 3.7; x1 = Cm[0] + s_ * 21.7
        K.lathe(M, (min(x0, x1), Cm[1], Cm[2]), X, [(0, 0), (0, 1.5), (abs(x1 - x0), 1.5), (abs(x1 - x0), 0)], sg(12, lod), 'dark')
    for k, x in enumerate((101.0, 139.0)):
        M.el('crate_%d' % k); K.box(M, (x, -95.0, 51.45), (2.5, 5.0, 1.5), slot='red' if k else 'dark')
    return {'': M}


def service_trusses(lod):
    M = K.Mesh('ServiceTrusses', lod); Cm = np.array([120.0, -95.0, 40.0])
    M.el('truss_to_mast'); a, b = Cm + (22, 0, 0), np.array([165.0, 10.0, 40.0])
    ax, u, v, cs = K.truss(M, a, b, 6.0, 0.7, 'dark', 'dark', lod=lod)
    M.el('mast_saddle'); top = b + max(cs, key=lambda q: q[2])         # tie from the top chord end up into the radiator collar
    K.beam(M, top - Z * 0.25, (top[0], top[1], 46.8), 0.8, 'dark')
    M.el('truss_to_mast_pipe', proxy='cover:truss_to_mast')
    L = np.linalg.norm(b - a); K.lathe(M, a, ax, [(1.0, 0), (1.0, 0.6), (L - 1.0, 0.6), (L - 1.0, 0)], sg(10, lod), 'amber', proxy=None)
    M.el('supply_boom'); a2, b2 = np.array([120.0, -81.6, 32.5]), np.array([120.0, -58.5, 34.0])
    K.truss(M, a2, b2, 5.0, 0.6, 'dark', 'dark', lod=lod)
    M.el('supply_head'); m0 = M.mark(); d2 = K.nrm(b2 - a2); _, hu, hv = K.frame(d2)
    K.box(M, b2 + d2 * 1.2, (1.5, 1.5, 1.5), np.array([hu, hv, d2]), 'dark', proxy=False)
    K.lathe(M, b2 + d2 * 1.2 + hu * 1.4, hu, [(0, 0), (0, 1.2), (1.0, 1.2), (1.0, 0)], 12, 'amber', proxy=None)     # fixed polygons: one hull for all LODs
    K.lathe(M, b2 + d2 * 2.6, d2, [(0, 0), (0, 0.6), (0.9, 0.35), (0.9, 0)], 10, 'amber', proxy=None)
    M.hullof(m0)
    return {'': M}


def crown_relay(lod):
    M = K.Mesh('ApproachCrown', lod); Xg, zt, y0, y1 = 24.0, 46.5, 38.55, 40.95; ym = 39.75
    for sx in (-1, 1):
        for yy in (y0, y1):
            M.el('post_%s_%s' % ('L' if sx < 0 else 'R', 'aft' if yy < ym else 'front'))
            K.box(M, (sx * Xg, yy, (29.5 + zt) / 2), (0.45, 0.45, (zt - 29.5) / 2), slot='dark')
    M.el('top_truss'); m0 = M.mark()
    for zz in (zt, zt - 3.0):
        for yy in (y0, y1):
            K.box(M, (0, yy, zz), (Xg, 0.36, 0.36), slot='dark', proxy=False)
    nd = 8 if lod < 2 else 4
    for yy in ((y0, y1) if lod == 0 else (y0,)):
        for k in range(nd):
            xa, xb = -Xg + 2 * Xg * k / nd, -Xg + 2 * Xg * (k + 1) / nd; d = K.nrm((xb - xa, 0, 3.0))
            K.box(M, ((xa + xb) / 2, yy, zt - 1.5), (math.hypot(xb - xa, 3.0) / 2 - 0.3, 0.27, 0.27), np.array([d, Y, np.cross(d, Y)]), 'hull', proxy=False)
    M.obb(m0, np.eye(3))
    for k, dx in enumerate((-14.0, 0.0, 14.0)):
        M.el('dish_%d' % k); m1 = M.mark(); n = K.nrm((0, 1.0, 0.35)); cc = np.array([dx, ym + 0.2, zt + 4.0])
        K.box(M, (dx, ym, zt + 0.45), (1.0, 1.6, 0.1), slot='hull', proxy=False)
        K.dish(M, cc - n * 1.1, n, 3.2, 1.1, 0.15, 16, 4, 'white', 'hull', 'dark')             # same small dish in every LOD (one hull)
        M.elems['dish_%d' % k]['descriptors'].pop()                   # replaced by the hull of the whole dish + stand below
        K.beam(M, (dx, ym, zt + 0.5), cc - n * 1.2, 0.6, 'hull', proxy=False)
        M.hullof(m1)
    for sx in (-1, 1):
        M.el('beacon_%s' % ('L' if sx < 0 else 'R'))
        K.box(M, (sx * Xg, ym, 46.95), (0.6, 1.8, 0.12), slot='dark', proxy=False)
        K.sphere(M, (sx * Xg, ym, 47.7), 0.7, sg(12, lod), 6, 'beacon', proxy=False)
        M.desc('sphere', c=np.array([sx * Xg, ym, 47.7]), r=0.7,
               extra=np.array([(sx * Xg + qx * 0.6, ym + qy * 1.8, 46.95 + qz * 0.12) for qx in (-1, 1) for qy in (-1, 1) for qz in (-1, 1)]))
    return {'': M}


# ================================================================ dispatcher
def build(station, piece, lod):
    if piece == 'HangarLink':
        M = K.Mesh('HangarLink', lod); hangar_link(M, 156.0 if station == 'meadow' else 162.4, lod, station == 'relay'); return {'': M}
    if piece == 'BerthSigns':
        M = K.Mesh('BerthSigns', lod); berth_signs(M, station, lod); return {'': M}
    if piece == 'ApproachCrownSupport':
        M = K.Mesh('ApproachCrownSupport', lod); crown_supports(M, station, lod); return {'': M}
    if piece == 'ApproachCrown':
        return crown_meadow(lod) if station == 'meadow' else crown_relay(lod)
    if station == 'meadow':
        return {'Hub': lambda: hub(lod), 'GreenhouseA': lambda: greenhouse(lod, 0), 'GreenhouseB': lambda: greenhouse(lod, 1),
                'GreenhouseA_Mirrors': lambda: mirrors(lod, 0), 'GreenhouseB_Mirrors': lambda: mirrors(lod, 1), 'Tanks': lambda: tanks(lod),
                'SolarWing': lambda: solar_wing(lod), 'Habitation': lambda: habitation(lod), 'StorageYard': lambda: storage_yard(lod)}[piece]()
    return {'Mast': lambda: mast(lod), 'MastPods': lambda: mast_pods(lod), 'MastBeacons': lambda: mast_beacons(lod), 'DishA': lambda: dish_piece(lod, 0),
            'DishB': lambda: dish_piece(lod, 1), 'DishC': lambda: dish_piece(lod, 2), 'RadiatorFan': lambda: radiator_fan(lod), 'RingAntenna': lambda: ring_antenna(lod),
            'ServiceModule': lambda: service_module(lod), 'ServiceTrusses': lambda: service_trusses(lod)}[piece]()
