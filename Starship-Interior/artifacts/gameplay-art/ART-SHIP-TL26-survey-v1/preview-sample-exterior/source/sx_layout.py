# TL26 sample-module exterior study (Claude): layout of the two grey versions over the current ship.
#   A "longitudinal carrier": a box girder on the upper-inboard hull (crown on phi 108) from a knee that lands in the
#     neck's sample-side end ring, over the bow dome, onto the bow face, where it lands on a stadium frame round the
#     receiving port; the frame's lower part is pierced by the probe mount beam (the beam plugs into the frame).
#   B "local embrace": two oblique arc ribs that rise out of the hull just forward of the bow band on the outboard side,
#     sweep over the dome and land in two supports on the bow face beside the port (platform side); a removable arc
#     cover sits on the dome between them.
# Usage: python sx_layout.py <base pieces.npz> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sx_geo as G

BASE, WORK = sys.argv[1:3]
d = np.load(BASE, allow_pickle=True)
n0, pts0, part0, piece0, zone0 = d['n'], d['pts'], d['part'], d['piece'], d['zone']
new0 = d['isNew'] if 'isNew' in d else np.zeros(len(n0), bool)
off0 = np.concatenate([[0], np.cumsum(n0)])
SH = np.concatenate([pts0[off0[i]:off0[i + 1]] for i in range(len(n0)) if part0[i] == 'SM_TL26_Hull_Sample' and piece0[i] == 'shell'])
H = G.Hull(SH)
MR = H.m_rim
HS = 'SM_TL26_Hull_Sample'
PORT = (297.3, 125.0); FACE_X = H.st[-1][0]
smooth = lambda t: 0.0 if t <= 0 else (1.0 if t >= 1 else t * t * (3 - 2 * t))


def line(p0, p1, ds=2.0, forced=()):
    """samples of the straight param line p0 -> p1 ((m, phi)); step ~ds cm (metric); extra samples where m crosses the
    forced values (fold stations)"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    ts = np.linspace(0, 1, 400); P = p0 + (p1 - p0) * ts[:, None]
    rh = np.array([H.metric_rho(m, p) for m, p in P])
    seg = np.hypot(np.diff(P[:, 0]), rh[:-1] * np.radians(np.diff(P[:, 1]))); L = float(seg.sum())
    k = max(2, int(math.ceil(L / ds)) + 1); T = set(np.linspace(0, 1, k).tolist())
    for f in forced:
        if (p0[0] - f) * (p1[0] - f) < 0:
            T.add(float((f - p0[0]) / (p1[0] - p0[0])))
    T = np.array(sorted(T)); return p0 + (p1 - p0) * T[:, None], T, L


FOLDS = H.mk  # m of the dome stations and the rim
NEW = []      # (piece, zone, list of triangles)


def add(piece, zone, tris):
    NEW.append((piece, zone, tris))


# ------------------------------------------------------------------ version A
def build_A():
    PHI = 108.0
    # spine (crown): m from the knee (x 232) to 21 cm onto the bow face (ends under the frame arch); full height over
    # the dome so it reads from the whole-ship view, eased down only on the face (open cover leans 30 deg off the face)
    a_end = MR + 21.0
    cyl = [(m, PHI) for m in np.arange(232.0 - H.st[0][0], 0.0, 20.0)] + [(0.0, PHI)]
    dome, _, _ = line((0.0, PHI), (a_end, PHI), ds=3.0, forced=FOLDS)
    cl = np.array(cyl[:-1] + [tuple(p) for p in dome])
    tf = np.clip((cl[:, 0] - MR) / 21.0, 0, 1)
    hw = 17.0 - 3.0 * np.array([smooth(v) for v in tf])
    top = 15.0 - 6.0 * np.array([smooth(v) for v in tf])
    add('xa_spine', 'alloy', G.strip(H, cl, hw, top, base=-0.4, nac=6))
    # edge flanges (one plate under the crown), stopped short of the bands; the last one runs over the dome to the rim
    for x0, x1 in ((236.0, 390.0), (410.0, 652.0)):
        c2 = np.array([(x - H.st[0][0], PHI) for x in np.linspace(x0, x1, 9)])
        add('xa_flange', 'alloy', G.strip(H, c2, 24.0, 2.4, base=-0.3, nac=6))
    c3, _, _ = line((2.0, PHI), (MR - 2.0, PHI), ds=3.0, forced=FOLDS)
    add('xa_flange', 'alloy', G.strip(H, c3, 24.0, 2.4, base=-0.3, nac=6))
    # knee: at x 250 from under the crown down the hull into the neck's sample-side end ring (ring top z 247.3)
    mk = 250.0 - H.st[0][0]
    ph = sorted(set(np.arange(PHI + 3.0, 146.6, 1.0).tolist()) | {120.0, 135.0, 146.5})
    ck = np.array([(mk, p) for p in ph]); tk = (ck[:, 1] - 115.0) / 31.5
    add('xa_knee', 'alloy', G.strip(H, ck, 16.0, 11.6 - 3.6 * tk, base=-0.35, nac=6))
    # stadium frame round the port and the cover slot: outer r 52 / inner r 38 about (297.3, 125) and (297.3, 160)
    C1, C2 = np.array(PORT), np.array([PORT[0], 160.0])
    th_b = np.radians(np.linspace(180, 360, 25)); th_t = np.radians(np.linspace(0, 180, 25))
    loop = lambda r: np.concatenate([C1 + r * np.stack([np.cos(th_b), np.sin(th_b)], 1), C2 + r * np.stack([np.cos(th_t), np.sin(th_t)], 1)])
    FT = FACE_X + 5.4
    add('xa_frame', 'alloy', G.flat_ring(loop(52.0), loop(38.0), FACE_X - 0.3, FT))
    # bolts on the frame (on the ring centre line r 45), clear of the beam (it pierces the bottom) and of the cover
    bolts = [C1 + 45 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for a in (205, 300, 335)]
    bolts += [C2 + 45 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for a in (30, 150)]
    bolts += [np.array([PORT[0] - 45, 142.5]), np.array([PORT[0] + 45, 142.5])]
    for b in bolts:
        add('xa_bolt', 'gasket', G.cyl((FT - 0.2, b[0], b[1]), (1, 0, 0), 1.6, 0.0, 1.4, nseg=8))
    # knee foot bolts: two rows on the knee near the ring
    for a in (138.0, 142.0):
        for dm in (-9.0, 9.0):
            p = H.S(mk + dm, a); nn = H.N(mk + dm, a); hk = 11.6 - 3.6 * (a - 115.0) / 31.5
            add('xa_bolt', 'gasket', G.cyl(p + nn * (hk - 0.2), nn, 1.6, 0.0, 1.4, nseg=8))
    return {'phi': PHI, 'spineEndM': a_end, 'frame': {'centres': [C1.tolist(), C2.tolist()], 'rOuter': 52.0, 'rInner': 38.0, 'xTop': FT}, 'bolts': len(bolts) + 4}


# ------------------------------------------------------------------ version B
def build_B():
    face_len = 25.0
    RIBS = {'R1': ((0.5, -10.0), (MR, 140.0)), 'R2': ((0.5, 75.0), (MR, 185.0))}
    info = {}
    ends = {}
    for name, (p0, p1) in RIBS.items():
        k = (p1[1] - p0[1]) / (p1[0] - p0[0]); pe = (MR + face_len, p1[1] + k * face_len)
        cl, T, L = line(p0, pe, ds=2.0, forced=FOLDS)
        trim = (MR - p0[0]) / (pe[0] - p0[0])
        # web: grows out of the skin over the first 30 %, full 14 cm over the dome, eased to 8 cm by the rim so the
        # part on the bow face stays clear of the platform rail (X 771.8) and sinks into its support (cheeks 10 cm)
        t_ease = trim - 0.12
        web = np.array([0.6 + 13.4 * smooth(t / 0.3) if t < 0.3 else (14.0 if t <= t_ease else (14.0 - 6.0 * smooth((t - t_ease) / 0.12) if t <= trim else 8.0)) for t in T])
        dw = np.array([3.0 + 8.0 * smooth(t / 0.15) for t in T])
        add('xb_rib', 'alloy', G.strip(H, cl, 4.0, web, base=-0.4, nac=2))
        add('xb_doubler', 'alloy', G.strip(H, cl, dw, 1.5, base=-0.3, nac=4))
        E = H.S(*pe); E2 = H.S(cl[-4, 0], cl[-4, 1]); dv = (E - E2)[1:]; dv /= np.linalg.norm(dv)
        ends[name] = (E, dv, k)
        info[name] = {'back': list(p0), 'rim': list(p1), 'faceEnd': [round(v, 3) for v in pe], 'faceEndYZ': [round(float(E[1]), 2), round(float(E[2]), 2)], 'lengthCm': round(L, 1), 'slopeDegPerCm': round(k, 4)}
    # supports on the bow face: base plate, two cheeks either side of the rib web, an end block, a cross pin
    for name, (E, dv, k) in ends.items():
        u = np.array([0.0, dv[0], dv[1]]); w = np.array([1.0, 0.0, 0.0]); v = np.cross(w, u)
        o = np.array([FACE_X, E[1], E[2]])
        # base let 0.5 into the face (the doubler's base sits at -0.3); the end block overlaps the cheeks and swallows
        # the rib's end cap, so no two faces are coplanar
        add('xb_support', 'graphite', G.box(o, u, v, w, (-16.0, 13.0), (-13.0, 13.0), (-0.5, 2.3)))
        for s in (-1, 1):
            add('xb_support', 'graphite', G.box(o, u, v, w, (-13.0, 8.0), tuple(sorted((s * 4.3, s * 8.3))), (2.0, 10.0)))
        add('xb_support', 'graphite', G.box(o, u, v, w, (-0.6, 8.4), (-4.7, 4.7), (1.8, 10.4)))
        add('xb_pin', 'alloy', G.cyl(o + u * -5.0 + w * 6.0, v, 1.8, -10.0, 10.0, nseg=8))
    # removable arc cover between the ribs on the dome (midline strip, edges 15 cm clear of each rib centre line)
    (a0, b0), (a1, b1) = RIBS['R1']; (c0, d0), (c1, d1) = RIBS['R2']
    k1 = (b1 - b0) / (a1 - a0); k2 = (d1 - d0) / (c1 - c0)
    phi1 = lambda m: b0 + k1 * (m - a0); phi2 = lambda m: d0 + k2 * (m - c0)
    ms = sorted(set(np.arange(30.0, 118.01, 2.0).tolist()) | {v for v in FOLDS if 30 < v < 118})
    cl = np.array([(m, 0.5 * (phi1(m) + phi2(m))) for m in ms]); hw = []
    for m, pm in cl:
        rh = H.metric_rho(m, pm); kk = math.radians(0.5 * (k1 + k2)) * rh      # metric slope of the midline (circumferential cm per m cm)
        sep = rh * math.radians(phi2(m) - phi1(m)); perp = sep / math.sqrt(1 + kk * kk)
        hw.append(perp / 2 - 19.0)
    hw = np.array(hw)
    add('xb_cover', 'enamel', G.strip(H, cl, hw, 1.2, base=-0.25, nac=8))
    # cover bolts (4 per long edge) and two lift lugs on the midline
    def onstrip(i, a, hh):
        m, p = cl[i]; rh = H.metric_rho(m, p)
        j0, j1 = max(i - 1, 0), min(i + 1, len(cl) - 1); dm = cl[j1, 0] - cl[j0, 0]; dvv = rh * math.radians(cl[j1, 1] - cl[j0, 1]); L = math.hypot(dm, dvv)
        nm, nv = -dvv / L, dm / L; mm = m + a * nm; pp = p + math.degrees(a * nv / rh)
        return H.S(mm, pp), H.N(mm, pp)
    for f in (0.06, 0.35, 0.65, 0.94):
        i = int(round(f * (len(cl) - 1)))
        for s in (-1, 1):
            P, nn = onstrip(i, s * (hw[i] - 5.0), 0)
            add('xb_cover_bolt', 'gasket', G.cyl(P + nn * 1.0, nn, 1.4, 0.0, 1.2, nseg=8))
    for f in (0.3, 0.7):
        i = int(round(f * (len(cl) - 1)))
        P, nn = onstrip(i, 0.0, 0); Pa, _ = onstrip(min(i + 2, len(cl) - 1), 0.0, 0); u = Pa - P; u -= (u @ nn) * nn; u /= np.linalg.norm(u); v = np.cross(nn, u)
        add('xb_cover_lug', 'rail', G.box(P, v, u, nn, (-7.0, 7.0), (-1.5, 1.5), (1.0, 4.2)))
    info['cover'] = {'mRange': [30.0, 118.0], 'halfWidthCm': [round(float(hw.min()), 1), round(float(hw.max()), 1)], 'heightCm': 1.2}
    return info


def write(tag, info):
    n, pts, part, piece, zone, isn = list(n0), [pts0], list(part0), list(piece0), list(zone0), list(new0)
    cnt = {}
    for pc, zn, tris in NEW:
        for t in tris:
            n.append(3); pts.append(np.asarray(t, float)); part.append(HS); piece.append(pc); zone.append(zn); isn.append(True)
        cnt[pc] = cnt.get(pc, 0) + len(tris)
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), n=np.array(n), pts=np.concatenate(pts), part=np.array(part), piece=np.array(piece), zone=np.array(zone), isNew=np.array(isn))
    return {'trianglesAdded': cnt, 'total': int(sum(cnt.values()))}


os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), n=n0, pts=pts0, part=part0, piece=piece0, zone=zone0, isNew=np.zeros(len(n0), bool))
REP = {'hull': {'stations': H.st, 'mStations': H.mk, 'vertexAnglesDeg': H.V[:-1].tolist()}}
NEW.clear(); ia = build_A(); REP['A'] = {**ia, **write('A', ia)}
NEW.clear(); ib = build_B(); REP['B'] = {**ib, **write('B', ib)}
json.dump(REP, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: (v if k == 'hull' else {kk: vv for kk, vv in v.items() if kk in ('trianglesAdded', 'total', 'R1', 'R2', 'cover')}) for k, v in REP.items()}, ensure_ascii=False, default=float)[:3000])
