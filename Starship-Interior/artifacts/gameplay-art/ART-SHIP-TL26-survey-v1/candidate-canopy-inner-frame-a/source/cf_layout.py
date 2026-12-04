# TL26 canopy inner frame study (Claude): two grey/material preview versions of the helm canopy's inner frame, built over the current cumulative ship
# (candidate-sample-exterior-a pieces: Interior_Crew 1d676198, Hull_Sample 125265e3, helm console, helm seat). The canopy is the crew hull's nose dome:
# inner rings d1..d4 (x 1196.5 / 1237.4 / 1267.8 / 1283.0), three panes (starboard -25.7..45, top 60..105, port 120..150 deg; 0 = +Y, 90 = up), two
# 15 deg struts (45..60 and 105..120) meeting at the nose cap disc (x 1283, r 40.75) = the round head of r2-helm-forward. Glass and openings are kept.
#   A  one-piece shallow-folded frame (zone bulkhead): every pane edge gets a band on the liner that folds into the reveal and ends in a narrow gasket
#      seal lip on the room face of the glass; each strut gets a raised panel between its two folds that rises and narrows into a collar ring on the
#      nose cap; the four pane corners at the hub are filleted (5 cm) so the struts widen into the collar; a sill apron runs round the lower hub
#      from the port pane's lower band to the starboard pane's lower band.
#   B  removable clamp frame: a fixed graphite support (landing band + reveal lining) stays in the hull round every pane; separate alloy clamp
#      strips (flange on the support, web down the reveal, foot with a gasket bead on the glass) run along each pane edge, screwed every ~16 cm;
#      at the outer corners they stop short of graphite corner blocks (one screw each), at the hub they run under an alloy node ring held on six
#      standoffs with six bolts.
# Every vertex is the exact intersection of offset planes (reveal, liner facet or nose disc, glass cell): u = distance from the reveal plane into the
# opening, v = distance from the host / glass plane towards the room.
# Usage: python -B cf_layout.py <base pieces.npz> <work dir> [overrides key=value,...]
# Formal A (candidate-canopy-inner-frame-a): collarRimV=2.8 raises the collar's outer rim from 1.5 to 2.8 above the nose disc, so the 2.0 frame bands end under the
# rim instead of showing a small crown of fold facets above it (the known limit of the preview); nothing else changes.
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
BASE, WORK = sys.argv[1:3]
OVR = dict(kv.split('=') for kv in sys.argv[3].split(',')) if len(sys.argv) > 3 else {}   # optional overrides key=value,... (formal A: collarRimV=2.8); none = the preview-canopy-inner-frame build
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
YC, ZC, RCI, RC = -270.0, 85.0, 196.0, 210.0
DOME = [20.0, 40.0, 60.0, 78.0]
XI = [1150.0] + [1150 + 136 * math.sin(math.radians(a)) for a in DOME]; RI = [RCI] + [RCI * math.cos(math.radians(a)) for a in DOME]
XO = [1150.0] + [1150 + 150 * math.sin(math.radians(a)) for a in DOME]; RO = [RC] + [RC * math.cos(math.radians(a)) for a in DOME]
deg = lambda s: math.degrees(math.asin(s))
C_DECK, C_TOP = deg(-ZC / RCI), deg((205 - ZC) / RCI)
def angle_list(special):
    base = [-90.0 + 15 * k for k in range(24)]; out = [a for a in base if all(abs(a - s) > 2.5 for s in special)] + list(special); return sorted(out)
ANG = angle_list([C_DECK, C_TOP, 180 - C_TOP, 180 - C_DECK]); NA = len(ANG)
aidx = lambda a: min(range(NA), key=lambda k: abs(ANG[k] - a))
def ring(x, r, a): return np.array([x, YC + r * math.cos(math.radians(a)), ZC + r * math.sin(math.radians(a))])
Pi = lambda s, j: ring(XI[s], RI[s], ANG[j % NA]); Po = lambda s, j: ring(XO[s], RO[s], ANG[j % NA]); MID = lambda s, j: (Pi(s, j) + Po(s, j)) / 2
QIN = np.array([1150.0, YC, ZC]); X4 = XI[4]
# ------------------------------------------------------------------ base pieces and a check that the formula rings are the shipped liner / reveals
D = np.load(BASE); assert set(D.files) <= {'n', 'pts', 'part', 'piece', 'zone', 'isNew'}, D.files
n0 = D['n']; off0 = np.r_[0, np.cumsum(n0)]; pts0 = D['pts']; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str)
rv = np.concatenate([pts0[off0[f]:off0[f + 1]] for f in np.flatnonzero(np.char.startswith(piece0, 'reveal_canopy'))])
ref = np.array([Pi(s, j) for s in range(1, 5) for j in range(NA)] + [Po(s, j) for s in range(1, 5) for j in range(NA)])
dmin = np.array([np.linalg.norm(ref - p, axis=1).min() for p in rv]); assert dmin.max() < 1e-3, dmin.max()
nc = np.concatenate([pts0[off0[f]:off0[f + 1]] for f in np.flatnonzero(piece0 == 'nose_cap_liner')]); assert np.abs(nc[:, 0] - X4).max() < 1e-3
# ------------------------------------------------------------------ planes (n, d): n . x = d (+ offset), n unit
def plane_fit(P, toward):
    P = np.asarray(P, float); c = P.mean(0); _, _, vt = np.linalg.svd(P - c); n = vt[2]
    if n @ (np.asarray(toward, float) - c) < 0: n = -n
    return (n, float(n @ c))
cellH = lambda r, j: plane_fit([Pi(r, j), Pi(r, j + 1), Pi(r + 1, j + 1), Pi(r + 1, j)], QIN)
cellG = lambda r, j: plane_fit([MID(r, j), MID(r, j + 1), MID(r + 1, j + 1), MID(r + 1, j)], QIN)
DISC = (np.array([-1.0, 0.0, 0.0]), -X4)
def same(p, q): return np.abs(p[0] - q[0]).max() < 1e-9 and abs(p[1] - q[1]) < 1e-7
def solve(eqs):
    U = []
    for pl, o in eqs:
        if not any(same(pl, q) and abs(o - oo) < 1e-12 for q, oo in U): U.append((pl, o))
    assert len(U) >= 3, 'under-determined vertex'
    A = np.array([p[0] for p, o in U]); b = np.array([p[1] + o for p, o in U]); x, res, rk, _ = np.linalg.lstsq(A, b, rcond=None); assert rk == 3
    return x, float(np.abs(A @ x - b).max())
RES = []                                                                         # largest plane residual per member (lstsq corners)
def psolve(Rp, Rn, up, un, Fp, Fn, v):
    """vertex at u from two edge planes and v from two host / glass planes. The host offsets are kept exact: same edge plane -> 3 planes; same host -> 3 planes;
    two edge chords and two facets (a crease between columns) -> the sum plane of the edges (equal distance u to both on average) and both facets"""
    if same(Rp, Rn): return solve([(Rp, up), (Fp, v), (Fn, v)])
    if same(Fp, Fn): return solve([(Rp, up), (Rn, un), (Fp, v)])
    if abs(up - un) < 1e-12:
        s = Rp[0] + Rn[0]; L = np.linalg.norm(s); return solve([((s / L, (Rp[1] + Rn[1]) / L), 2 * up / L), (Fp, v), (Fn, v)])
    return solve([(Rp, up), (Rn, un), (Fp, v), (Fn, v)])
# ------------------------------------------------------------------ face sets
OUT = []                                                                         # (piece, zone, pts)
def tidy(P):
    Q = []
    for p in P:
        if not Q or np.linalg.norm(p - Q[-1]) > 1e-6: Q.append(p)
    if len(Q) > 1 and np.linalg.norm(Q[0] - Q[-1]) < 1e-6: Q.pop()
    return Q
def earclip(P):
    P = [np.asarray(p, float) for p in P]; nrm = sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P))); nrm /= np.linalg.norm(nrm)
    a = np.cross(nrm, [1, 0, 0] if abs(nrm[0]) < 0.9 else [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(nrm, a); Q = [np.array([p @ a, p @ b]) for p in P]
    idx = list(range(len(P))); T = []; cr = lambda o, p, q: (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 500:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(Q[i0], Q[i1], Q[i2]) <= 1e-12: continue
            if any(cr(Q[i0], Q[i1], Q[m]) >= 0 and cr(Q[i1], Q[i2], Q[m]) >= 0 and cr(Q[i2], Q[i0], Q[m]) >= 0 for m in idx if m not in (i0, i1, i2)): continue
            T.append([P[i0], P[i1], P[i2]]); idx.pop(k); break
    T.append([P[i] for i in idx]); return T
def emit(piece, faces):
    """faces: list of (pts, zone) of one closed solid; orientation fixed by the signed volume; non-planar quads split"""
    F = []
    for P, z in faces:
        P = tidy([np.asarray(p, float) for p in P])
        if len(P) < 3: continue
        if len(P) == 4:
            nn = np.cross(P[2] - P[0], P[3] - P[1]); nn /= max(np.linalg.norm(nn), 1e-12); dev = abs((P[1] - P[0]) @ nn)
            if dev > 2e-3: F += [([P[0], P[1], P[2]], z), ([P[0], P[2], P[3]], z)]; continue
        if len(P) > 4:
            c = np.mean(P, 0); nn = sum(np.cross(P[i] - c, P[(i + 1) % len(P)] - c) for i in range(len(P))); nn /= np.linalg.norm(nn)
            if max(abs((p - c) @ nn) for p in P) > 2e-3: F += [(t, z) for t in earclip(P)]; continue
        F.append((P, z))
    vol = sum(np.dot(P[0], np.cross(P[i], P[i + 1])) for P, z in F for i in range(1, len(P) - 1)) / 6.0
    for P, z in F: OUT.append((piece, z, P[::-1] if vol < 0 else P))
    return abs(vol)
def sweep_faces(ST, zones, closed, capzone=None):
    m = len(zones); K = len(ST); F = []
    for k in range(K if closed else K - 1):
        A, B = ST[k], ST[(k + 1) % K]
        for i in range(m): F.append(([A[i], A[(i + 1) % m], B[(i + 1) % m], B[i]], zones[i]))
    if not closed:
        for P, rev in ((ST[0], True), (ST[-1], False)):
            P = tidy([np.asarray(p, float) for p in P])
            for t in earclip(P): F.append((t[::-1] if rev else t, capzone))
    return F
def revolve_faces(sec, zones):
    ST = [[ring(x, r, a) for r, x in sec] for a in ANG]; return sweep_faces(ST, zones, True)
def cyl_faces(c0, c1, r, nseg, zone, phase=0.0):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    F = [([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]], zone) for i in range(nseg)]; F += [(R0[::-1], zone), (R1, zone)]; return F
# ------------------------------------------------------------------ panes and their edge segments
PANES = [dict(name='starboard', j0=aidx(C_DECK), j1=aidx(45)), dict(name='top', j0=aidx(60), j1=aidx(105)), dict(name='port', j0=aidx(120), j1=aidx(150))]
for p in PANES:
    p['PC'] = np.mean([MID(s, j) for s in range(1, 5) for j in range(p['j0'], p['j1'] + 1)], 0)
    p['nodes'] = [(1, j) for j in range(p['j0'], p['j1'] + 1)] + [(s, p['j1']) for s in (2, 3, 4)] + [(4, j) for j in range(p['j1'] - 1, p['j0'] - 1, -1)] + [(s, p['j0']) for s in (3, 2)]
def seg(p, a, b):
    (sa, ja), (sb, jb) = a, b; S = dict(a=a, b=b, pane=p['name'])
    S['R'] = plane_fit([Pi(*a), Pi(*b), Po(*a), Po(*b)], p['PC'])
    if sa == sb == 1: j = min(ja, jb); S.update(kind='back', H=cellH(0, j), G=cellG(1, j), col=j)
    elif sa == sb == 4: j = min(ja, jb); S.update(kind='front', H=DISC, G=cellG(3, j), col=j)
    else:
        r = min(sa, sb); hi = ja == p['j1']; S.update(kind='side_hi' if hi else 'side_lo', H=cellH(r, ja if hi else ja - 1), G=cellG(r, ja - 1 if hi else ja), col=ja if hi else ja - 1, row=r)
    return S
for p in PANES:
    N = p['nodes']; p['segs'] = [seg(p, N[i], N[(i + 1) % len(N)]) for i in range(len(N))]
def outer_kind(p, S):
    """what lies outside a side edge: a strut, or the lower liner (sill)"""
    if S['kind'] == 'side_hi': return 'strut' if p['name'] in ('starboard', 'top') else 'sill'
    if S['kind'] == 'side_lo': return 'strut' if p['name'] in ('top', 'port') else 'sill'
    return S['kind']
def cellw(s, j): return float(np.linalg.norm(Pi(s, j + 1) - Pi(s, j)))
def edge_unit(a, b): d = Pi(*b) - Pi(*a); return d / np.linalg.norm(d)
# ------------------------------------------------------------------ loop sweep (closed path round a pane) with optional fillets at the hub corners
def loop_stations(p, fillet):
    N, SG = p['nodes'], p['segs']; L = len(N); ST = []
    for i in range(L):
        sp, sn = SG[i - 1], SG[i]; node = N[i]
        corner = (sp['kind'] != sn['kind']) and node[0] == 4 and fillet > 0
        if not corner:
            if sp['kind'] == sn['kind']: ST.append(dict(node=node, prev=sp, next=sn, oprev=sp, onext=sn)); continue
            # plain corner: two extra stations 2.5 cm inside the other edge's reveal plane keep the non-planar corner faces inside the corner square
            # (u_other < 2.5 at every depth: a cut square to the liner edge drifts ~4.5 cm at the glass because the d1 reveal leans)
            ST.append(dict(node=node, prev=sp, next=sp, oprev=sp, onext=sp, E=(sn['R'][0], sn['R'][1] + 2.5)))
            ST.append(dict(node=node, prev=sp, next=sn, oprev=sp, onext=sn))
            ST.append(dict(node=node, prev=sn, next=sn, oprev=sn, onext=sn, E=(sp['R'][0], sp['R'][1] + 2.5))); continue
        flen = min(np.linalg.norm(Pi(*sn['b']) - Pi(*node)), np.linalg.norm(Pi(*sp['a']) - Pi(*node))); f = min(fillet, 0.6 * flen)
        K = Pi(*node); A = K + f * edge_unit(node, sp['a']); C = K + f * edge_unit(node, sn['b']); dep = Po(*node) - Pi(*node)
        Dg = dict(kind='diag', R=plane_fit([A, C, A + dep, C + dep], p['PC']), H=plane_fit([A, C, K], QIN), G=sp['G'], pane=p['name']); assert same(sp['G'], sn['G'])
        ST.append(dict(node=node, prev=sp, next=Dg, oprev=sp, onext=sn, sub='A')); ST.append(dict(node=node, prev=Dg, next=sn, oprev=sp, onext=sn, sub='C'))
    return ST
def diag_host(p, node):
    """liner plane outside both edges at a pane corner: row 0 of the outside column at d1, the nose disc at d4"""
    s, j = node
    if s == 4: return DISC
    return cellH(0, j - 1 if j == p['j0'] else j)
def loop_points(p, ST, sec, Wfun):
    """corner rule: a host-family vertex outside both edges (u < 0) sits on the liner plane that is really under it (the diagonal cell / nose disc at a
    pane corner, the side or front host at a fillet sub-station), so it keeps its offset exactly; vertices over the opening (u >= 0) take the plane
    least-squares of both edges"""
    P = []
    for st in ST:
        row = []
        for sv in sec:
            pair = (st['oprev'], st['onext']) if sv.get('outer') else (st['prev'], st['next']); eqs = []; us = []
            for S in pair:
                u = sv['u'] if not isinstance(sv['u'], tuple) else -Wfun(p, S, st['node']) + sv['u'][1]
                eqs += [(S['R'], u), (S[sv['f']], sv['v'])]; us.append(u)
            kinds = {pair[0]['kind'], pair[1]['kind']}
            if 'E' in st: x, r = solve([(pair[0]['R'], us[0]), (pair[0][sv['f']], sv['v']), (st['E'], 0.0)])
            elif sv['f'] == 'H' and len(kinds) == 2 and max(us) < 0:
                if 'diag' in kinds: H = [S for S in pair if S['kind'] != 'diag'][0]['H']
                else: H = diag_host(p, st['node'])
                x, r = solve([(pair[0]['R'], us[0]), (pair[1]['R'], us[1]), (H, sv['v'])])
            else: x, r = psolve(pair[0]['R'], pair[1]['R'], us[0], us[1], pair[0][sv['f']], pair[1][sv['f']], sv['v'])
            row.append(x); RES.append(r)
        P.append(row)
    return P
# ------------------------------------------------------------------ version A
HB, GAP, T, CF, LIPV, LIPT, LIPW = 2.0, 0.15, 0.8, 0.8, 0.25, 0.6, 1.2
SEC_A = [dict(u=('W', 0.0), f='H', v=0.3, outer=True, z='bulkhead'), dict(u=('W', 0.6), f='H', v=HB, outer=True, z='bulkhead'),
         dict(u=-CF, f='H', v=HB, z='bulkhead'), dict(u=GAP + T, f='H', v=HB - CF - GAP - T, z='bulkhead'),
         dict(u=GAP + T, f='G', v=LIPV + LIPT, z='gasket'), dict(u=GAP + T + LIPW, f='G', v=LIPV + LIPT, z='gasket'), dict(u=GAP + T + LIPW, f='G', v=LIPV, z='gasket'),
         dict(u=GAP, f='G', v=LIPV, z='bulkhead'), dict(u=GAP, f='H', v=0.3, z='bulkhead')]
def W_A(p, S, node):
    k = outer_kind(p, S)
    if k == 'back': return 3.0
    if k == 'front': return 5.5
    if k == 'strut': return 2.0
    s = node[0]; w = min(7.0, cellw(s, S['col']) - 0.6)                            # sill side: as wide as the narrow -30..-25.7 cell allows
    if p['name'] == 'starboard' and s == 1: w = min(w, 3.0)                          # starboard lower corner at d1 is 5 cm above the deck
    return w
STRUTS = [dict(name='stbd_top', jc=aidx(45), lo='starboard', hi='top'), dict(name='top_port', jc=aidx(105), lo='top', hi='port')]
def strut_planes(st):
    jc = st['jc']; PL = {p['name']: p for p in PANES}
    RL = plane_fit([Pi(1, jc), Pi(4, jc), Po(1, jc), Po(4, jc)], PL[st['lo']]['PC']); RR = plane_fit([Pi(1, jc + 1), Pi(4, jc + 1), Po(1, jc + 1), Po(4, jc + 1)], PL[st['hi']]['PC'])
    c1, c2 = (Pi(1, jc) + Pi(1, jc + 1)) / 2, (Pi(2, jc) + Pi(2, jc + 1)) / 2; ch = Pi(1, jc + 1) - Pi(1, jc); ch /= np.linalg.norm(ch); nr = cellH(1, jc)[0]
    e1 = (c2 - c1) - ((c2 - c1) @ ch) * ch - ((c2 - c1) @ nr) * nr; e1 /= np.linalg.norm(e1); E1 = (e1, float(e1 @ c1) + 1.0)
    pm = math.radians((ANG[jc] + ANG[jc + 1]) / 2); rad = np.array([0.0, math.cos(pm), math.sin(pm)]); E5 = (-rad, float(-rad @ ring(X4, 33.0, math.degrees(pm))))
    return RL, RR, E1, E5
BR = {1: (3.0, 3.0), 2: (3.4, 2.6), 3: (4.0, 2.2), 4: (4.8, 1.8), 5: (4.0, 1.8)}                # station: (height Hs, chamfer run e)
def bridge(st):
    jc = st['jc']; RL, RR, E1, E5 = strut_planes(st); ST = []
    for s in (1, 2, 3, 4, 5):
        hs, e = BR[s]
        if s == 1: fam = [(cellH(1, jc), None), (E1, 0.0)]
        elif s == 4: fam = [(cellH(3, jc), None), (DISC, None)]
        elif s == 5: fam = [(DISC, None), (E5, 0.0)]
        else: fam = [(cellH(s - 1, jc), None), (cellH(s, jc), None)]
        row = []
        for side, u, v in ((RL, -1.1, HB - 0.3), (RL, -1.1 - e, hs), (RR, -1.1 - e, hs), (RR, -1.1, HB - 0.3)):
            eqs = [(side, u)] + [(pl, v if o is None else o) for pl, o in fam]; x, r = solve(eqs); row.append(x); RES.append(r)
        ST.append(row)
    return ST
SILL_A = 6.5
def apron():
    j150, jst = aidx(150), aidx(C_DECK); cols = list(range(j150, NA)) + list(range(0, jst)); PL = {p['name']: p for p in PANES}
    def segp(j):
        a, b = Pi(4, j), Pi(4, j + 1); ch = (b - a) / np.linalg.norm(b - a); H = cellH(3, j); t = np.cross(H[0], ch)
        if t @ (np.array([X4, YC, ZC]) - a) < 0: t = -t
        t = t - (t @ H[0]) * H[0]; t /= np.linalg.norm(t); return dict(R=(t, float(t @ a)), H=H)
    SG = [segp(j) for j in cols]
    Rp = plane_fit([Pi(1, j150), Pi(4, j150), Po(1, j150), Po(4, j150)], PL['port']['PC']); Es = (-Rp[0], -Rp[1])
    Rs = plane_fit([Pi(1, jst), Pi(4, jst), Po(1, jst), Po(4, jst)], PL['starboard']['PC']); Ee = (-Rs[0], -Rs[1])
    sec = [(-SILL_A, 0.35), (-SILL_A + 0.8, 2.2), (0.3, 2.2), (0.3, 0.35)]; ST = []
    for k in range(len(SG) + 1):
        row = []
        for u, v in sec:
            if k == 0: x, r = solve([(SG[0]['R'], u), (SG[0]['H'], v), (Es, 3.5)])
            elif k == len(SG): x, r = solve([(SG[-1]['R'], u), (SG[-1]['H'], v), (Ee, 1.5)])
            else: x, r = psolve(SG[k - 1]['R'], SG[k]['R'], u, u, SG[k - 1]['H'], SG[k]['H'], v)
            row.append(x); RES.append(r)
        ST.append(row)
    return ST
COLLAR_RIM = float(OVR.get('collarRimV', 1.5))                                       # formal A: 2.8, the rim stands 0.8 above the 2.0 frame band so the band ends under it
COLLAR_A = [(22.0, X4 + 0.1), (22.0, X4 - 2.8), (24.2, X4 - 4.5), (37.6, X4 - 4.5), (40.6, X4 - COLLAR_RIM), (40.6, X4 + 0.1)]
def build_A():
    for p in PANES:
        ST = loop_stations(p, 5.0); P = loop_points(p, ST, SEC_A, W_A); emit('cf_a_frame_%s' % p['name'], sweep_faces(P, [s['z'] for s in SEC_A], True))
    for st in STRUTS: emit('cf_a_mullion_%s' % st['name'], sweep_faces(bridge(st), ['bulkhead'] * 4, False, 'bulkhead'))
    emit('cf_a_collar', revolve_faces(COLLAR_A, ['bulkhead'] * len(COLLAR_A)))
    emit('cf_a_sill_apron', sweep_faces(apron(), ['bulkhead'] * 4, False, 'bulkhead'))
# ------------------------------------------------------------------ version B
SEC_SUP = [dict(u=('W', 0.0), f='H', v=0.3, outer=True), dict(u=('W', 0.0), f='H', v=0.85, outer=True), dict(u=GAP + 0.6, f='H', v=0.85), dict(u=GAP + 0.6, f='G', v=0.3), dict(u=GAP, f='G', v=0.3), dict(u=GAP, f='H', v=0.3)]
W_B = lambda p, S, node: 2.2
STRIP = [(-1.8, 'H', 0.9, 'alloy'), (-1.8, 'H', 1.8, 'alloy'), (1.6, 'H', 1.8, 'alloy'), (1.6, 'G', 0.95, 'alloy'), (3.0, 'G', 0.95, 'alloy'), (3.0, 'G', 0.35, 'alloy'),
         (2.7, 'G', 0.35, 'gasket'), (2.6, 'G', 0.06, 'gasket'), (1.3, 'G', 0.06, 'gasket'), (1.2, 'G', 0.35, 'alloy'), (0.8, 'G', 0.35, 'alloy'), (0.8, 'H', 0.9, 'alloy')]
SCREWS = []
def hexhead(c, nrm, r=0.55, h=0.35, zone='graphite'):
    return cyl_faces(c - 0.05 * nrm, c + h * nrm, r, 6, zone)
def strip_runs(p):
    SG = p['segs']; runs = []; cur = [SG[0]]
    for S in SG[1:]:
        if S['kind'] == cur[-1]['kind']: cur.append(S)
        else: runs.append(cur); cur = [S]
    runs.append(cur)
    if len(runs) > 4 and runs[-1][0]['kind'] == runs[0][0]['kind']: runs[0] = runs[-1] + runs[0]; runs.pop()
    assert [r[0]['kind'] for r in runs] == ['back', 'side_hi', 'front', 'side_lo'], [r[0]['kind'] for r in runs]
    return runs
def build_B():
    for p in PANES:
        ST = loop_stations(p, 0.0); P = loop_points(p, ST, SEC_SUP, W_B); emit('cf_b_support_%s' % p['name'], sweep_faces(P, ['graphite'] * len(SEC_SUP), True))
        runs = strip_runs(p)
        for k, run in enumerate(runs):
            before, after = runs[k - 1][-1], runs[(k + 1) % 4][0]
            eb = 3.0 if before['kind'] == 'front' else 3.4; ea = 3.0 if after['kind'] == 'front' else 3.4     # past the 2.5 cm corner square
            ST = []
            for i in range(len(run) + 1):
                row = []
                for u, f, v, z in STRIP:
                    if i == 0: x, r = solve([(run[0]['R'], u), (run[0][f], v), (before['R'], eb)])
                    elif i == len(run): x, r = solve([(run[-1]['R'], u), (run[-1][f], v), (after['R'], ea)])
                    else: x, r = psolve(run[i - 1]['R'], run[i]['R'], u, u, run[i - 1][f], run[i][f], v)
                    row.append(x); RES.append(r)
                ST.append(row)
            name = 'cf_b_strip_%s_%s' % (p['name'], run[0]['kind']); emit(name, sweep_faces(ST, [s[3] for s in STRIP], False, 'alloy'))
            if run[0]['kind'] == 'front': continue                                   # under the node ring: no screws
            # screws on the flange: centre line between section vertices 1 (u -1.8) and 2 (u 1.6) at u -0.4, every ~16 cm, 4 cm from each end
            C = [0.59 * np.asarray(r_[1]) + 0.41 * np.asarray(r_[2]) for r_ in ST]; L = np.r_[0, np.cumsum([np.linalg.norm(C[i + 1] - C[i]) for i in range(len(C) - 1)])]
            nsc = max(2, int(round((L[-1] - 8.0) / 16.0)) + 1)
            for t in np.linspace(4.0, L[-1] - 4.0, nsc):
                i = min(int(np.searchsorted(L, t, side='right')) - 1, len(C) - 2); w = (t - L[i]) / (L[i + 1] - L[i]); c = C[i] + w * (C[i + 1] - C[i])
                S_ = run[min(i, len(run) - 1)]; nrm = S_['H'][0]; SCREWS.append(c); emit('cf_b_screw', hexhead(c, nrm))
        # corner blocks at the two outer (d1) corners
        for side in (runs[3][-1], runs[1][0]):
            back = runs[0][0] if side is runs[3][-1] else runs[0][-1]
            V = {}
            for a_ in (-2.4, 3.2):
                for b_ in (-2.4, 3.2):
                    for v in (1.0, 2.2):
                        if a_ < 0 and b_ < 0: x, r = solve([(side['R'], a_), (back['R'], b_), (diag_host(p, (1, p['j0'] if side is runs[3][-1] else p['j1'])), v)])
                        elif a_ < 0: x, r = solve([(side['R'], a_), (back['R'], b_), (side['H'], v)])
                        elif b_ < 0: x, r = solve([(side['R'], a_), (back['R'], b_), (back['H'], v)])
                        else: x, r = solve([(side['R'], a_), (back['R'], b_), (back['H'], v)])          # over the opening corner: exact distances to both edges
                        V[(a_, b_, v)] = x; RES.append(r)
            q = lambda *k: [V[t] for t in k]; lo, hi = -2.4, 3.2
            F = [(q((lo, lo, 1.0), (hi, lo, 1.0), (hi, hi, 1.0), (lo, hi, 1.0)), 'graphite'), (q((lo, lo, 2.2), (lo, hi, 2.2), (hi, hi, 2.2), (hi, lo, 2.2)), 'graphite'),
                 (q((lo, lo, 1.0), (lo, lo, 2.2), (hi, lo, 2.2), (hi, lo, 1.0)), 'graphite'), (q((hi, lo, 1.0), (hi, lo, 2.2), (hi, hi, 2.2), (hi, hi, 1.0)), 'graphite'),
                 (q((hi, hi, 1.0), (hi, hi, 2.2), (lo, hi, 2.2), (lo, hi, 1.0)), 'graphite'), (q((lo, hi, 1.0), (lo, hi, 2.2), (lo, lo, 2.2), (lo, lo, 1.0)), 'graphite')]
            emit('cf_b_corner_block', F)
            c = np.mean([V[(a_, b_, 2.2)] for a_ in (lo, hi) for b_ in (lo, hi)], 0); nrm = side['H'][0] + back['H'][0]; nrm /= np.linalg.norm(nrm); emit('cf_b_screw', hexhead(c, nrm, 0.65))
    NODE = [(21.5, X4 - 3.6), (21.5, X4 - 5.2), (44.5, X4 - 5.2), (45.5, X4 - 4.2), (45.5, X4 - 3.6)]
    emit('cf_b_node_ring', revolve_faces(NODE, ['alloy'] * len(NODE)))
    for k in range(6):
        a = 30.0 + 60.0 * k; c = ring(X4, 31.0, a)
        emit('cf_b_node_standoff', cyl_faces(c + np.array([0.1, 0, 0]), c + np.array([-3.65, 0, 0]), 1.6, 12, 'graphite'))
        emit('cf_b_node_bolt', cyl_faces(c + np.array([-5.15, 0, 0]), c + np.array([-5.8, 0, 0]), 0.9, 6, 'graphite'))
# ------------------------------------------------------------------ write
def save(path, extra, tag):
    n = list(n0); pts = [pts0]; part = list(part0); piece = list(piece0); zone = list(zone0); new = [False] * len(n0)
    for pc, z, P in extra: n.append(len(P)); pts.append(np.array(P)); part.append('SM_TL26_Interior_Crew'); piece.append(pc); zone.append(z); new.append(True)
    np.savez_compressed(path, n=np.array(n), pts=np.concatenate(pts), part=np.array(part), piece=np.array(piece), zone=np.array(zone), isNew=np.array(new))
REP = {}
save(os.path.join(WORK, 'data', 'pieces_now.npz'), [], 'now')
OUT.clear(); RES.clear(); build_A(); A_out = list(OUT); REP['A'] = {'faces': len(A_out), 'tris': int(sum(len(P) - 2 for _, _, P in A_out)), 'maxPlaneResidualCm': round(max(RES), 4)}
save(os.path.join(WORK, 'data', 'pieces_A.npz'), A_out, 'A')
OUT.clear(); RES.clear(); build_B(); B_out = list(OUT); REP['B'] = {'faces': len(B_out), 'tris': int(sum(len(P) - 2 for _, _, P in B_out)), 'maxPlaneResidualCm': round(max(RES), 4), 'screws': len(SCREWS) + 6}
save(os.path.join(WORK, 'data', 'pieces_B.npz'), B_out, 'B')
LAYOUT = {'base': BASE, 'rings': {'inner': [[round(x, 3), round(r, 3)] for x, r in zip(XI, RI)], 'outer': [[round(x, 3), round(r, 3)] for x, r in zip(XO, RO)]}, 'axis': [YC, ZC],
          'panes': {p['name']: [ANG[p['j0']], ANG[p['j1']]] for p in PANES}, 'struts': {s['name']: [ANG[s['jc']], ANG[s['jc'] + 1]] for s in STRUTS}, 'noseDiscX': X4,
          'A': {'bandHeight': HB, 'foldChamfer': CF, 'returnGapThickness': [GAP, T], 'lip': {'offGlass': LIPV, 'thickness': LIPT, 'intoOpening': LIPW}, 'bandWidth': {'back': 3.0, 'front(disc)': 5.5, 'strut': 2.0, 'sill': '7 (min cell - 0.6)'},
                'hubFillet': 5.0, 'mullion': {str(k): {'height': v[0], 'chamferRun': v[1]} for k, v in BR.items()}, 'collar': COLLAR_A, 'sillApronWidth': SILL_A},
          'B': {'supportBand': 2.2, 'supportTop': 0.85, 'strip': STRIP, 'stripEndGap': {'outerCorner': 3.4, 'hub': 3.0}, 'cornerBlock': [-2.4, 3.2, 1.0, 2.2], 'node': {'r': [21.5, 45.5], 'v': [3.6, 5.2], 'standoffs': 6, 'bolts': 6}},
          'counts': REP, 'overrides': OVR}
json.dump(LAYOUT, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('CF_LAYOUT', json.dumps(REP))
