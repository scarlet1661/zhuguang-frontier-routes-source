# TL26 drive-section roof service covers study (Claude): roof_unit_drive (x -520) and roof_unit_aft (x -820) of SM_TL26_Hull_Crew redone as low service covers, two
# versions over the candidate-drive-radiators-a assembly (read only). The P0 source only defines the two units as boxes ('roof unit', alloy base + ceramic lid) with no
# equipment under them: the uses below are design suggestions (drive = the large change-out cover for the drive-section pumps / valve group behind the machinery end
# wall; aft = the small daily inspection cover for the tail thruster / nozzle control valves and sensors).
#   A  two independent low covers: a solid plinth seated on the facetted crown (let 0.3 in), a gasket strip, a ceramic lid plate with its edge folded down into a skirt
#      outside the plinth; large cover (drive, 110 x 88, top 9.9 over the skin) removable with four flush pulls (+X / -X faces); small cover (aft, 70 x 60, top 8.9)
#      hinged on its -X edge (two knuckles + straps) with one flush pull on the +X face.
#   B  one short back ridge: a chamfered deck x -880..-440 over the crown (top 8 over the skin), both ends ramping down to the skin over 40 cm; the large lid
#      (120 x 72) and the small lid (70 x 56) sit in the deck with their own seam groove; large = lift-off with four flush pulls, small = hinged on -X (knuckles on
#      the deck) with one pull on +X.
# Every solid is built over the real hull surface zs(x, y) (ray down on to the shell facets), split at the crown ridge (y -270) and the facet stations x -760 / -480 so
# every cell stays planar; non-planar cells are emitted as two triangles. Drops roof_unit_drive(_lid) and roof_unit_aft(_lid) (20 faces).
# Writes <work>/data/pieces_now.npz (base, isNew cleared), pieces_A.npz, pieces_B.npz, layout.json.
# Usage: python -B rc_layout.py <candidate-drive-radiators-a data/pieces.npz> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool); np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str)
HC = 'SM_TL26_Hull_Crew'; YC, ZC = -270.0, 85.0
OLD = ('roof_unit_drive', 'roof_unit_drive_lid', 'roof_unit_aft', 'roof_unit_aft_lid')
BX = (-760.0, -480.0); BY = (YC,)                                              # facet stations / crown ridge: cell breaks
# ------------------------------------------------------------------ hull crown surface
hull_idx = np.flatnonzero((part0 == HC) & (piece0 == 'shell'))
HT = np.concatenate([[[S0['pts'][off0[f]:off0[f + 1]][0], S0['pts'][off0[f]:off0[f + 1]][i], S0['pts'][off0[f]:off0[f + 1]][i + 1]] for i in range(1, n0[f] - 1)] for f in hull_idx]).astype(float)
HTm = (HT[:, :, 2].min(1) > ZC + 60) & (HT[:, :, 0].max(1) > -1100) & (HT[:, :, 0].min(1) < -380); HTc = HT[HTm]
_zs = {}
def zs(x, y):
    k = (round(x, 4), round(y, 4))
    if k not in _zs:
        t, i = B.ray_first(np.array([x, y, 600.0]), np.array([0.0, 0.0, -1.0]), HTc); assert t is not None, (x, y); _zs[k] = 600.0 - t
    return _zs[k]
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
# ------------------------------------------------------------------ surface solids
def cells(x0, x1, y0, y1):
    xs = sorted({x0, x1} | {b for b in BX if x0 < b < x1}); ys = sorted({y0, y1} | {b for b in BY if y0 < b < y1})
    return [(xa, xb, ya, yb) for xa, xb in zip(xs, xs[1:]) for ya, yb in zip(ys, ys[1:])]
def seg(a0, a1, breaks):
    s = sorted({a0, a1} | {b for b in breaks if min(a0, a1) < b < max(a0, a1)}); return s if a0 < a1 else s[::-1]
def H(h, x, y): return h(x, y) if callable(h) else h
def solid_faces(F, centre):
    """orient every face outward from the solid centre; split non-planar quads"""
    out = []
    for V in F:
        V = np.asarray(V, float); nrm = newell(V)
        if np.linalg.norm(nrm) < 1e-9: continue
        if nrm @ (V.mean(0) - centre) < 0: V = V[::-1].copy(); nrm = -nrm
        if len(V) == 4 and abs((V[2] - V[0]) @ np.cross(V[1] - V[0], V[3] - V[0])) > 1e-6 * max(np.linalg.norm(nrm), 1e-9) * np.linalg.norm(V[2] - V[0]):
            out += [np.array([V[0], V[1], V[2]]), np.array([V[0], V[2], V[3]])]
        else: out.append(V)
    return out
def sbox(x0, x1, y0, y1, hb, ht, tin=0.0, xin=None):
    """solid over the hull surface: bottom footprint (x0..x1, y0..y1) at height hb over the skin, top footprint inset tin (or xin along x) at height ht; hb / ht may be functions of (x, y)"""
    xi = tin if xin is None else xin; tx0, tx1, ty0, ty1 = x0 + xi, x1 - xi, y0 + tin, y1 - tin
    P = lambda x, y, h: np.array([x, y, zs(x, y) + H(h, x, y)]); F = []
    for xa, xb, ya, yb in cells(tx0, tx1, ty0, ty1): F.append([P(xa, ya, ht), P(xb, ya, ht), P(xb, yb, ht), P(xa, yb, ht)])
    for xa, xb, ya, yb in cells(x0, x1, y0, y1): F.append([P(xa, ya, hb), P(xa, yb, hb), P(xb, yb, hb), P(xb, ya, hb)])
    # walls: bottom edge on the outer footprint, top edge on the inset footprint, split at the breaks (same parametric split on both edges)
    def wall(b0, b1, t0, t1, breaks, axis):
        sb = seg(b0[axis], b1[axis], breaks); L = b1[axis] - b0[axis]
        for pa, pb in zip(sb, sb[1:]):
            fa, fb = (pa - b0[axis]) / L, (pb - b0[axis]) / L
            qa = b0 + (b1 - b0) * fa; qb = b0 + (b1 - b0) * fb; ra = t0 + (t1 - t0) * fa; rb = t0 + (t1 - t0) * fb
            F.append([P(qa[0], qa[1], hb), P(qb[0], qb[1], hb), P(rb[0], rb[1], ht), P(ra[0], ra[1], ht)])
    c = lambda x, y: np.array([x, y])
    wall(c(x0, y0), c(x1, y0), c(tx0, ty0), c(tx1, ty0), BX, 0); wall(c(x1, y1), c(x0, y1), c(tx1, ty1), c(tx0, ty1), BX, 0)
    wall(c(x1, y0), c(x1, y1), c(tx1, ty0), c(tx1, ty1), BY, 1); wall(c(x0, y1), c(x0, y0), c(tx0, ty1), c(tx0, ty0), BY, 1)
    centre = np.array([(x0 + x1) / 2, (y0 + y1) / 2, zs((x0 + x1) / 2, (y0 + y1) / 2) + (H(hb, (x0 + x1) / 2, (y0 + y1) / 2) + H(ht, (x0 + x1) / 2, (y0 + y1) / 2)) / 2])
    return solid_faces(F, centre)
def ring(x0, x1, y0, y1, t, hb, ht):
    """four strips of width t inside the footprint (ends of the side strips 0.1 clear of the end strips: no shared planes)"""
    return sbox(x0, x0 + t, y0, y1, hb, ht) + sbox(x1 - t, x1, y0, y1, hb, ht) + sbox(x0 + t + 0.1, x1 - t - 0.1, y0, y0 + t, hb, ht) + sbox(x0 + t + 0.1, x1 - t - 0.1, y1 - t, y1, hb, ht)
def cyl(c0, c1, r, nseg, phase=0.0):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    F = [np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)]
    return solid_faces(F, (c0 + c1) / 2)
# ------------------------------------------------------------------ cover kit
def pull_face(emit, pre, xf, yc, sgn, zlo, zhi, zone_p='rail'):
    """flush pull in a vertical face at x = xf facing sgn (+1 = +X): a 10 cm wide paddle 0.4 proud (let 0.1 into the face) over a dark finger slot (0.05 proud)"""
    pa = (xf - 0.1, xf + 0.4) if sgn > 0 else (xf - 0.4, xf + 0.1); sa = (xf - 0.15, xf + 0.05) if sgn > 0 else (xf - 0.05, xf + 0.15)
    emit(pre + 'pull', sbox(pa[0], pa[1], yc - 5.0, yc + 5.0, zlo + 1.2, zhi), zone_p); emit(pre + 'pull_slot', sbox(sa[0], sa[1], yc - 4.5, yc + 4.5, zlo, zlo + 1.0), 'enamel_dark')
def pull_top(emit, pre, xe, yc, sgn, ztop, zone_p='rail'):
    """flush pull in a thin lid: a dark recess (0.05 proud of the lid top) 5 cm in from the lid edge at x = xe facing sgn, a 8 x 2.5 paddle lying in it 0.5 proud"""
    xs = (xe - 6.0, xe - 1.0) if sgn > 0 else (xe + 1.0, xe + 6.0)
    emit(pre + 'pull_slot', sbox(xs[0], xs[1], yc - 5.0, yc + 5.0, ztop - 0.8, ztop + 0.05), 'enamel_dark'); emit(pre + 'pull', sbox(xs[0] + 1.0, xs[1] - 1.0, yc - 4.0, yc + 4.0, ztop - 0.3, ztop + 0.5), zone_p)
def hinge(emit, pre, xf, ys, h_axis, strap_h1):
    """two knuckles r 2.2 along y just outside the -X face at x = xf (axis h_axis over the skin), each with a strap up the face (let 0.1 in, top strap_h1)"""
    for y0 in ys:
        z0, z1 = zs(xf - 2.4, y0 - 6.0) + h_axis, zs(xf - 2.4, y0 + 6.0) + h_axis
        emit(pre + 'hinge_knuckle', cyl([xf - 2.4, y0 - 6.0, z0], [xf - 2.4, y0 + 6.0, z1], 2.2, 12, math.pi / 12), 'alloy')
        emit(pre + 'hinge_strap', sbox(xf - 0.6, xf + 0.1, y0 - 4.0, y0 + 4.0, h_axis + 1.0, strap_h1), 'alloy')
def cover_A(emit, pre, x0, x1, y0, y1, hc, removable, pulls_y):
    """plinth let 0.3 in, gasket, lid plate (top hc + 2.9 over the skin) with a 2.3 skirt outside the plinth down to 2 over the skin"""
    emit(pre + 'plinth', sbox(x0, x1, y0, y1, -0.3, hc), 'alloy')
    emit(pre + 'gasket', sbox(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, hc - 0.1, hc + 0.6), 'gasket')
    emit(pre + 'lid', sbox(x0 - 3.0, x1 + 3.0, y0 - 3.0, y1 + 3.0, hc + 0.5, hc + 2.9), 'ceramic')
    emit(pre + 'skirt', ring(x0 - 2.9, x1 + 2.9, y0 - 2.9, y1 + 2.9, 2.3, 2.0, hc + 0.6), 'ceramic')
    for yc in pulls_y: pull_face(emit, pre, x1 + 2.9, yc, +1, 2.6, hc + 0.3)
    if removable:
        for yc in pulls_y: pull_face(emit, pre, x0 - 2.9, yc, -1, 2.6, hc + 0.3)
    else: hinge(emit, pre, x0 - 2.9, ((y0 + y1) / 2 - 16.0, (y0 + y1) / 2 + 16.0), 2.6, hc + 0.4)
# ------------------------------------------------------------------ build
def build(tag):
    keep = ~((part0 == HC) & np.isin(piece0, OLD)); idx = np.flatnonzero(keep); n = n0[idx]; pts = np.concatenate([S0['pts'][off0[i]:off0[i + 1]] for i in idx]); part, piece, zone = part0[idx].copy(), piece0[idx].copy(), zone0[idx].copy()
    NEW = []
    def emit(pc, F, zn): NEW.extend((pc, np.asarray(V, float), zn) for V in F)
    if tag == 'A':
        cover_A(emit, 'rc_a_large_', -575.0, -465.0, YC - 44.0, YC + 44.0, 7.0, True, (YC - 24.0, YC + 24.0))      # drive: change-out cover, lift-off, four pulls
        cover_A(emit, 'rc_a_small_', -855.0, -785.0, YC - 30.0, YC + 30.0, 6.0, False, (YC,))                       # aft: inspection cover, hinged on -X, one pull
    else:
        X0, X1, R, HD = -880.0, -440.0, 40.0, 8.0; pre = 'rc_b_'
        emit(pre + 'deck', sbox(X0 + R, X1 - R, YC - 44.0, YC + 44.0, -0.3, HD, tin=6.0, xin=0.0), 'alloy')                                                     # main deck, sides chamfered 6
        # end ramps: run 0.2 into the deck, footprint 0.05 inside, bottom -0.25, top reaching HD - 0.05: no plane shared with the deck
        emit(pre + 'deck_ramp', sbox(X0, X0 + R + 0.2, YC - 43.95, YC + 43.95, -0.25, lambda x, y: 0.4 + (HD - 0.45) * (x - X0) / R, tin=6.0, xin=0.0), 'alloy')  # aft end ramps down to the skin
        emit(pre + 'deck_ramp', sbox(X1 - R - 0.2, X1, YC - 43.95, YC + 43.95, -0.25, lambda x, y: 0.4 + (HD - 0.45) * (X1 - x) / R, tin=6.0, xin=0.0), 'alloy')  # fore end
        for nm, x0, x1, hw, removable, pulls in (('large_', -580.0, -460.0, 36.0, True, (YC - 20.0, YC + 20.0)), ('small_', -860.0, -790.0, 28.0, False, (YC,))):
            p = pre + nm; y0, y1 = YC - hw, YC + hw
            emit(p + 'seam', ring(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, 1.1, HD - 0.15, HD + 0.05), 'enamel_dark')                                 # dark seam groove round the lid (0.1 into the lid)
            emit(p + 'lid', sbox(x0, x1, y0, y1, HD - 0.1, HD + 2.3), 'ceramic')
            for yc in pulls: pull_top(emit, p, x1, yc, +1, HD + 2.3)
            if removable:
                for yc in pulls: pull_top(emit, p, x0, yc, -1, HD + 2.3)
            else: hinge(emit, p, x0, (YC - 14.0, YC + 14.0), HD + 1.0, HD + 2.2)
    NN = len(NEW)
    out = {'n': np.r_[n, [len(V) for _, V, _ in NEW]].astype(n0.dtype), 'pts': np.concatenate([pts] + [V for _, V, _ in NEW]), 'part': np.r_[part, [HC] * NN], 'piece': np.r_[piece, [pc for pc, _, _ in NEW]],
           'zone': np.r_[zone, [zn for _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    cnt = {}
    for pc, V, zn in NEW: cnt.setdefault(pc, [0, 0, zn]); cnt[pc][0] += 1; cnt[pc][1] += len(V) - 2
    return {'droppedFaces': int((~keep).sum()), 'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, V, _ in NEW)), 'pieces': cnt}
REP = {t: build(t) for t in ('A', 'B')}
crown = {x: round(zs(x, YC), 2) for x in (-880.0, -820.0, -760.0, -660.0, -520.0, -480.0, -440.0)}
LAY = {'base': BASE, 'dropped': {'faces': REP['A']['droppedFaces'], 'pieces': list(OLD), 'now': 'roof_unit_drive box x -575..-465 / y -314..-226 / top z 308.4 (28 cm over the crown) + lid 94 x 68 x 3.6; roof_unit_aft box x -865..-775 / top 293.6 + lid 74 x 68'},
       'hull': {'crownZ': crown, 'facets': 'crown ridge at y -270; first facets 47.5 cm wide each side falling 6.2-6.7 cm (7.4 deg); stations x -1040 / -760 / -480 / -400', 'ridgeSlope': 'about 2.7 deg, rising towards the bow'},
       'useSuggested': {'roof_unit_drive': 'large change-out cover over the forward drive section (pumps / valve group behind the machinery end wall x -400) - design suggestion, the P0 source defines only a unit box',
                        'roof_unit_aft': 'small daily inspection cover over the tail thruster / nozzle control valves and sensors (thrusters at x -985) - design suggestion'},
       'A': {'large': 'drive cover x -575..-465, y -314..-226 (110 x 88): plinth -0.3..7 (alloy, seated on the facets), gasket 6.9..7.6, lid plate 7.5..9.9 (ceramic) 3 cm wider than the plinth, skirt 2.3 thick down to 2 over the skin; lift-off: flush pulls (paddle 3.8..7.3 over a finger slot) at y -294 / -246 on the +X and -X skirt faces',
             'small': 'aft cover x -855..-785, y -300..-240 (70 x 60): plinth -0.3..6, gasket, lid 6.5..8.9, skirt to 2; hinged on the -X edge (two knuckles r 2.2 at y -286 / -254 with straps), one flush pull at y -270 on the +X face; opens up and back',
             'heights': 'every height measured over the local skin, so the covers follow the crown ridge and the facet pitch'},
       'B': {'deck': 'x -880..-440, y -314..-226 at the bottom, top 8 over the skin with 6 cm side chamfers (alloy), both ends ramping from 0.4 to 8 over 40 cm', 'large': 'lid x -580..-460, y -306..-234 (120 x 72), 7.9..10.3 (ceramic) in a 1 cm dark seam groove; lift-off, flush pulls (dark recess in the lid top, paddle 0.5 proud) at y -290 / -250 near the +X and -X edges',
             'small': 'lid x -860..-790, y -298..-242 (70 x 56), 7.9..10.3; hinged on -X (knuckles on the deck at y -284 / -256), one pull near the +X edge'},
       'counts': REP}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('RC_LAYOUT', json.dumps({t: {k: v for k, v in REP[t].items() if k != 'pieces'} for t in REP}), 'crown', crown)
