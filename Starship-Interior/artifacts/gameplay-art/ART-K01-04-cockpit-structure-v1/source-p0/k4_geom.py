# ART-K01-04 (Claude, MAIN604): geometry kernel and design of the left cockpit liner sample (main) and the left console return (backup).
# Plain Python + numpy, no Blender. Every source triangle of the edited parts is KEPT as it is; the design only ADDS closed solids that sit
# on the cabin-facing source planes inside the contract domains: lining trays (raised pressed rim round a lower field), one framed service
# cover with an inset lid and a recessed grip, joint shoes / collar / spine on the junction rib and a cable cover on the sill slope.
# Each solid is a loft of corresponding loops over one planar source face: it starts EMBED cm behind the source plane (no face of a new
# solid is coplanar with a source face) and rises at most 3 cm toward the cabin along the plane normal that faces the eye (725, 0, 187).
# Geometry is built in the RAW FBX frame in cm (raw = (x, -y, z) of UE cm, right-handed), so winding and normals are right on export.
import json
import numpy as np
EYE_UE = (725.0, 0.0, 187.0); MAXH = 3.0
def R(p): return np.array([p[0], -p[1], p[2]], float)          # UE cm -> raw cm
def UE(p): return np.array([p[0], -p[1], p[2]], float)         # raw cm -> UE cm (same mirror)
class Face:
    """a planar source face: least-squares plane of its corners, normal toward the eye, U horizontal, V up the face (U x V = n)"""
    def __init__(self, name, pts_ue):
        P = np.array([R(p) for p in pts_ue]); self.name = name; self.c = P.mean(0); n = np.linalg.svd(P - self.c)[2][2]
        if n @ (R(EYE_UE) - self.c) < 0: n = -n
        self.n = n; U = np.cross([0.0, 0.0, 1.0], n); self.U = U / np.linalg.norm(U); self.V = np.cross(n, self.U); self.flat = float(np.abs((P - self.c) @ n).max()); self.corners = P
    def uv(self, p_ue): d = R(p_ue) - self.c; return np.array([d @ self.U, d @ self.V])
    def xz(self, x, z):                                         # the face point with UE x and z (raw x, z the same): solve the plane for raw y
        y = self.c[1] - (self.n[0] * (x - self.c[0]) + self.n[2] * (z - self.c[2])) / self.n[1]; d = np.array([x, y, z]) - self.c; return np.array([d @ self.U, d @ self.V])
    def P(self, uv, h): return self.c + uv[0] * self.U + uv[1] * self.V + h * self.n
def ccw(poly): poly = np.array(poly, float); a = 0.5 * np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]); return poly if a > 0 else poly[::-1]
def offset(poly, d):                                            # convex CCW polygon moved inward by d (edge lines shifted, neighbours intersected)
    n = len(poly); L = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]; e = (b - a) / np.linalg.norm(b - a); L.append((a + d * np.array([-e[1], e[0]]), e))
    out = []
    for i in range(n):
        (p1, e1), (p2, e2) = L[i - 1], L[i]; t = np.linalg.solve(np.array([e1, -e2]).T, p2 - p1)[0]; out.append(p1 + t * e1)
    out = np.array(out); assert 0.5 * np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1]) > 1.0, 'offset %.2f collapses the outline' % d
    for i in range(n): assert (out[(i + 1) % n] - out[i]) @ (poly[(i + 1) % n] - poly[i]) > 0, 'offset %.2f flips an edge' % d
    return out
def fillet(poly, r, segs):                                      # every corner becomes an arc of segs chords; same point count for every loop
    n = len(poly); out = []
    for i in range(n):
        p = poly[i]; a = poly[i - 1] - p; b = poly[(i + 1) % n] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a /= la; b /= lb; th = np.arccos(np.clip(a @ b, -1, 1)); t = min(r / np.tan(th / 2), 0.45 * la, 0.45 * lb); rr = t * np.tan(th / 2)
        cen = p + (a + b) / np.linalg.norm(a + b) * (rr / np.sin(th / 2)); s = p + a * t - cen; e = p + b * t - cen; a0 = np.arctan2(s[1], s[0]); a1 = np.arctan2(e[1], e[0])
        while a1 < a0: a1 += 2 * np.pi
        for k in range(segs + 1): ang = a0 + (a1 - a0) * k / segs; out.append(cen + rr * np.array([np.cos(ang), np.sin(ang)]))
    return np.array(out)
def ring(poly, d, r, segs, rmin=1.0): return fillet(offset(poly, d) if d > 0 else np.array(poly, float), max(r - d, rmin), segs)
def loft(face, loops):
    """closed solid from corresponding loops [(points2d (N, 2), height)], capped at both ends with centre fans; triangles in raw cm, outward"""
    L3 = [np.array([face.P(p, h) for p in pts]) for pts, h in loops]; N = len(L3[0]); T = []
    for a, b in zip(L3[:-1], L3[1:]):
        for i in range(N):
            j = (i + 1) % N; q = (a[i], a[j], b[j], b[i])
            if np.linalg.norm(q[0] - q[2]) <= np.linalg.norm(q[1] - q[3]): T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
            else: T += [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
    c0 = L3[0].mean(0); c1 = L3[-1].mean(0)
    for i in range(N): j = (i + 1) % N; T.append((c0, L3[0][j], L3[0][i])); T.append((c1, L3[-1][i], L3[-1][j]))
    T = np.array(T); vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6.0
    if vol < 0: T = T[:, ::-1]
    return T
EMBED_SHEET, EMBED_SOLID, EMBED_OVER = 0.2, 0.5, 0.35   # EMBED_OVER: a feature that crosses another one starts at a different depth, so their hidden bases are not coplanar
def tray(face, poly, H, F, rim, segs, r=2.5, cham=1.0, embed=EMBED_SHEET):
    """lining panel: pressed rim of height H and width rim, 45 degree outer chamfer, field at height F inside a 45 degree step"""
    poly = ccw(poly); step = H - F
    return loft(face, [(ring(poly, 0, r, segs), -embed), (ring(poly, 0, r, segs), H - cham), (ring(poly, cham, r, segs), H), (ring(poly, rim, r, segs), H), (ring(poly, rim + step, r, segs), F)])
def slab(face, poly, H, segs, r=1.5, cham=1.0, embed=EMBED_SOLID):
    poly = ccw(poly); return loft(face, [(ring(poly, 0, r, segs), -embed), (ring(poly, 0, r, segs), H - cham), (ring(poly, cham, r, segs), H)])
def cover(face, poly, H, lid, frame, grip, grip_floor, segs, r=3.0, cham=1.0, embed=EMBED_SHEET):
    """framed service cover: frame of height H and width frame, lid inset to height lid, grip pocket (rectangle polygon) down to grip_floor"""
    poly = ccw(poly); g = ccw(grip); step = H - lid
    return loft(face, [(ring(poly, 0, r, segs), -embed), (ring(poly, 0, r, segs), H - cham), (ring(poly, cham, r, segs), H), (ring(poly, frame, r, segs), H), (ring(poly, frame + step, r, segs), lid),
                       (ring(g, 0, 1.2, segs, rmin=0.6), lid), (ring(g, lid - grip_floor, 1.2, segs, rmin=0.6), grip_floor)])
# ---------------------------------------------------------------- source faces (UE cm corners, from the source FBX)
def faces():
    F = {}
    F['skin'] = Face('part_02243 triangles 2, 3 (left lining ahead of X 790)', [(790, -300, 190), (790, -282.6, 73.9), (920, -271.8, 58.5), (920, -275, 80)])
    F['return'] = Face('part_02241 triangles 9, 10 (window return below Z 187)', [(755, -221.2, 127), (790, -290.5, 127), (790, -299.5, 187), (755, -230.2, 187)])
    F['rib'] = Face('part_00127 triangles 36, 37 (cabin face of the junction rib)', [(745, -221.6, 126.9), (757.5, -217, 128.5), (742.5, -217, 185.6), (730, -221.6, 187.2)])
    F['ribfoot'] = Face('part_00127 triangles 38, 39 (rib foot)', [(757.5, -217, 128.5), (745, -207.9, 110.9), (757.5, -203.5, 112.5), (745, -221.6, 126.9)])
    F['wall'] = Face('part_00122 triangles 32, 33 (cabin face of the wall return)', [(740, -221.2, 187), (460, -221.2, 127), (755, -221.2, 127), (460, -221.2, 187)])
    F['sill'] = Face('part_00122 triangles 34, 35 (sill slope)', [(755, -221.2, 127), (460, -207.5, 111), (755, -207.5, 111), (460, -221.2, 127)])
    return F
def lerp(a, b, t): return np.array(a, float) + (np.array(b, float) - np.array(a, float)) * t
def design(lod, attempt=1):
    """returns {part id: [(feature name, kind, triangles raw cm)]} for the main item"""
    segs = (3, 2, 1)[lod]; F = faces(); S = F['skin']; out = {'part_02243': [], 'part_02241': [], 'part_00127': [], 'part_00122': []}
    ztop = lambda x: 190.0 - (x - 790.0) * (110.0 / 130.0) - 5.24      # 4 cm inside the sloping upper edge of the skin quad
    zbot = lambda x: 73.9 - (x - 790.0) * (15.4 / 130.0) + 4.03        # 4 cm inside its lower edge
    xz = lambda pts: [S.xz(x, z) for x, z in pts]
    # skin: wedge panel under the sill line, framed service cover below the belt joint, forward lower panel
    out['part_02243'].append(('upper wedge lining panel', 'tray', tray(S, xz([(794, 128.5), (856.5, 128.5), (794, ztop(794))]), 2.6, 1.1, 4.0, segs)))
    cx0, cx1, cz0, cz1 = 797.0, 843.0, 82.5, 123.0; gx = (cx0 + cx1) / 2
    out['part_02243'].append(('framed service cover with recessed grip', 'cover', cover(S, xz([(cx0, cz0), (cx1, cz0), (cx1, cz1), (cx0, cz1)]), 3.0, 1.5, 4.5, xz([(gx - 6.5, 91.5), (gx + 6.5, 91.5), (gx + 6.5, 95.3), (gx - 6.5, 95.3)]), 0.4, segs)))
    out['part_02243'].append(('forward lower lining panel', 'tray', tray(S, xz([(850, zbot(850)), (916, zbot(916)), (916, ztop(916)), (860.1, 125.5), (850, 125.5)]), 2.6, 1.1, 4.0, segs)))
    # window return: one lining panel inside the parallelogram
    Wr = F['return']; a, b, c, d = (755, -221.2, 127), (790, -290.5, 127), (790, -299.5, 187), (755, -230.2, 187)
    q = lambda s, t: Wr.uv(lerp(lerp(a, b, s), lerp(d, c, s), t)); out['part_02241'].append(('window-return lining panel', 'tray', tray(Wr, [q(0.07, 0.07), q(0.93, 0.07), q(0.93, 0.93), q(0.07, 0.93)], 2.6, 1.1, 4.0, segs)))
    # junction rib: foot shoe, head collar, spine between them, foot pad
    Rb = F['rib']; a, b, c, d = (745, -221.6, 126.9), (757.5, -217, 128.5), (742.5, -217, 185.6), (730, -221.6, 187.2); q = lambda s, t: Rb.uv(lerp(lerp(a, b, s), lerp(d, c, s), t))
    out['part_00127'].append(('rib foot shoe', 'slab', slab(Rb, [q(0.14, 0.015), q(0.95, 0.015), q(0.95, 0.16), q(0.14, 0.16)], 3.0, segs)))
    out['part_00127'].append(('rib head collar', 'slab', slab(Rb, [q(0.14, 0.84), q(0.95, 0.84), q(0.95, 0.985), q(0.14, 0.985)], 3.0, segs)))
    out['part_00127'].append(('rib spine', 'slab', slab(Rb, [q(0.32, 0.11), q(0.77, 0.11), q(0.77, 0.89), q(0.32, 0.89)], 1.7, segs, r=1.2, cham=0.8, embed=EMBED_OVER)))
    Rf = F['ribfoot']; a, b, c, d = (745, -207.9, 110.9), (757.5, -203.5, 112.5), (757.5, -217, 128.5), (745, -221.6, 126.9); q = lambda s, t: Rf.uv(lerp(lerp(a, b, s), lerp(d, c, s), t))
    out['part_00127'].append(('rib foot pad', 'slab', slab(Rf, [q(0.1, 0.1), q(0.9, 0.1), q(0.9, 0.86), q(0.1, 0.86)], 2.0, segs, r=1.2, cham=0.8)))
    # wall return, forward of X 650 only: two lining panels and the sill cable cover with one joint collar
    # straight forward edge at X 726: the two wall bolts (part_01240 / 01242 at X 728.9 .. 731.3) stay exposed in the strip between the panel and the rib
    W = F['wall']; xr = lambda z: 726.0; wxz = lambda pts: [W.xz(x, z) for x, z in pts]
    out['part_00122'].append(('wall lining panel A', 'tray', tray(W, wxz([(654, 131), (692, 131), (692, 183), (654, 183)]), 2.6, 1.1, 4.0, segs, embed=EMBED_SOLID)))
    out['part_00122'].append(('wall lining panel B', 'tray', tray(W, wxz([(696, 131), (xr(131), 131), (xr(183), 183), (696, 183)]), 2.6, 1.1, 4.0, segs, embed=EMBED_SOLID)))
    Sl = F['sill']; a, b, c, d = (654, -207.5, 111), (741, -207.5, 111), (741, -221.2, 127), (654, -221.2, 127); q = lambda s, t: Sl.uv(lerp(lerp(a, b, s), lerp(d, c, s), t))
    out['part_00122'].append(('sill cable cover', 'slab', slab(Sl, [q(0.0, 0.14), q(1.0, 0.14), q(1.0, 0.86), q(0.0, 0.86)], 2.4, segs, r=1.5, cham=1.2)))
    out['part_00122'].append(('cable cover joint collar', 'slab', slab(Sl, [q(0.60, 0.07), q(0.68, 0.07), q(0.68, 0.93), q(0.60, 0.93)], 3.0, segs, r=1.0, cham=0.7, embed=EMBED_OVER)))
    return out, F
# ---------------------------------------------------------------- backup: left console return, rebuilt INSIDE the source solid
RETURN_FACES = {'inner aft face (triangles 6, 7)': (6, 7), 'middle aft face (triangles 22, 23)': (22, 23), 'outer aft face (triangles 38, 39)': (38, 39)}   # corners are read from the source triangles, never typed
def offset_var(poly, ds):                                       # convex CCW polygon, edge i (from vertex i to i + 1) moved inward by ds[i]
    n = len(poly); L = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]; e = (b - a) / np.linalg.norm(b - a); L.append((a + ds[i] * np.array([-e[1], e[0]]), e))
    out = []
    for i in range(n):
        (p1, e1), (p2, e2) = L[i - 1], L[i]; t = np.linalg.solve(np.array([e1, -e2]).T, p2 - p1)[0]; out.append(p1 + t * e1)
    out = np.array(out)
    for i in range(n): assert (out[(i + 1) % n] - out[i]) @ (poly[(i + 1) % n] - poly[i]) > 0, 'offset flips an edge'
    return out
RETURN_ATTEMPTS = {1: dict(plate=4.5, base=3.0, post=3.2, depth=2.5, slope=1.0),      # attempt 1: readable but faint in the left view (4587 px, mean change 3.3 levels)
                   2: dict(plate=5.0, base=3.5, post=3.5, depth=4.0, slope=2.0)}      # attempt 2: deeper inset and 2 cm bevels, so the frame reads by its slopes even in shade
def design_return(lod, src_cm, attempt=2):
    return _design_return(lod, src_cm, **RETURN_ATTEMPTS[attempt])
def _design_return(lod, src_cm, plate, base, post, depth, slope):
    """src_cm: the source triangles (T, 3, 3) in raw cm. Returns {source triangle pair: triangles raw cm}: each of the three cabin-facing
    side quads becomes a frame flush with the source face (upper bearing plate band, base band, corner posts) round an inset closure
    face `depth` cm inside the source solid. The outline uses the source vertices themselves, so every outer edge stays shared."""
    out = {}; info = {}
    if lod == 2: return out, info                                # LOD2 is the source mesh
    for name, pair in RETURN_FACES.items():
        pts = np.unique(np.round(src_cm[list(pair)].reshape(-1, 3), 9), axis=0); assert len(pts) == 4, (name, len(pts)); quad = [UE(p) for p in pts]
        f = Face(name, quad); q = np.array([f.uv(p) for p in quad]); q = q[np.argsort(np.arctan2(q[:, 1] - q[:, 1].mean(), q[:, 0] - q[:, 0].mean()))]   # CCW round the centre
        if False: q = q[::-1]
        # which edge is the top / bottom: by mean V (up the face); the other two are the post edges
        mid = [(q[i] + q[(i + 1) % 4])[1] / 2 for i in range(4)]; top = int(np.argmax(mid)); bot = int(np.argmin(mid)); ds = [post] * 4; ds[top] = plate; ds[bot] = base
        rim = offset_var(q, ds); floor = offset_var(q, [d + slope for d in ds]); L0 = np.array([f.P(p, 0.0) for p in q]); L1 = np.array([f.P(p, 0.0) for p in rim]); L2 = np.array([f.P(p, -depth) for p in floor]); T = []
        for a, b in ((L0, L1), (L1, L2)):
            for i in range(4):
                j = (i + 1) % 4; T += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
        T += [(L2[0], L2[1], L2[2]), (L2[0], L2[2], L2[3])]; T = np.array(T); nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        if (nrm[-1] @ f.n) < 0: T = T[:, ::-1]                   # the closure face looks the way the source face looked (toward the cabin)
        out[pair] = T; info[name] = {'sourceTriangles': list(pair), 'frameCm': {'plateBand': plate, 'baseBand': base, 'posts': post}, 'insetDepthCm': depth, 'closureFaceSizeCm': [round(float(np.linalg.norm(floor[1] - floor[0])), 1), round(float(np.linalg.norm(floor[2] - floor[1])), 1)], 'normalUe': np.round(UE(f.n), 3).tolist(), 'planarityCm': round(f.flat, 4)}
    return out, info
def facts(tris, face):
    P = tris.reshape(-1, 3); h = (P - face.c) @ face.n; ue = P * [1, -1, 1]
    return {'triangles': len(tris), 'heightAbovePlaneCm': [round(float(h.min()), 3), round(float(h.max()), 3)], 'boxUeCm': [np.round(ue.min(0), 2).tolist(), np.round(ue.max(0), 2).tolist()]}
FACE_OF = {'upper wedge lining panel': 'skin', 'framed service cover with recessed grip': 'skin', 'forward lower lining panel': 'skin', 'window-return lining panel': 'return', 'rib foot shoe': 'rib', 'rib head collar': 'rib', 'rib spine': 'rib', 'rib foot pad': 'ribfoot',
           'wall lining panel A': 'wall', 'wall lining panel B': 'wall', 'sill cable cover': 'sill', 'cable cover joint collar': 'sill'}
if __name__ == '__main__':
    import sys
    out_npz, out_json, lod = sys.argv[1], sys.argv[2], int(sys.argv[3]); D, F = design(lod); z = {}; meta = []; rep = {'lod': lod, 'faces': {k: {'name': f.name, 'normalUe': np.round(UE(f.n), 4).tolist(), 'planarityCm': round(f.flat, 4)} for k, f in F.items()}, 'parts': {}}
    for pid, feats in D.items():
        T = np.vstack([t for _, _, t in feats]); k = len(meta); V = T.reshape(-1, 3) / 100.0; idx = np.arange(len(V)).reshape(-1, 3); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)
        z['v%d' % k] = V; z['t%d' % k] = idx.astype(np.int32); z['n%d' % k] = np.repeat(n[:, None, :], 3, 1).astype(np.float32); meta.append({'id': pid + ':added', 'name': 'added_lod%d' % lod, 'twoSided': False, 'features': [(nm, len(t)) for nm, _, t in feats]})
        rep['parts'][pid] = {'addedTriangles': int(len(T)), 'features': [dict(name=nm, kind=kd, **facts(t, F[FACE_OF[nm]])) for nm, kd, t in feats]}
        area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; rep['parts'][pid]['minTriangleAreaMm2'] = round(float(area.min() * 100), 3)
    z['meta'] = np.array(json.dumps(meta)); np.savez_compressed(out_npz, **z); json.dump(rep, open(out_json, 'w', encoding='utf-8'), indent=1)
    for pid, r in rep['parts'].items(): print(pid, r['addedTriangles'], 'min area mm2', r['minTriangleAreaMm2'], [(f['name'], f['triangles'], f['heightAbovePlaneCm']) for f in r['features']])
    print('faces', {k: (v['normalUe'], v['planarityCm']) for k, v in rep['faces'].items()})
