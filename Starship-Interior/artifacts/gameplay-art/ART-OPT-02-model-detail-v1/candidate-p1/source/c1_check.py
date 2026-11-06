# ART-OPT-02 candidate-p1 (Claude): read-only checks of the exported replacement part, all on raw FBX values (fbx_raw, float64).
#  A pivot control - Blender re-export of the ORIGINAL reproduces batch_010.fbx part_01838 (positions, polygons, normals, UVs, Lcl, units);
#  B identity - one mesh model part_01838, one material mat_0202, Lcl / UnitScaleFactor as the original, 142 triangles, no UCX / extra models;
#  C unchanged - the 102 kept triangles equal the original's (positions, normals, both UV layers) corner by corner;
#  D removed - exactly the four strut triangles, located by position, are gone;
#  E new struts - each closed (every welded edge used twice, consistent winding, positive volume, Euler 2), no degenerate faces (UE rule),
#    section measured from the file, back face on the original plane (gap to the windshield unchanged);
#  F interference - triangle/triangle intersections and coplanar overlaps (> 1 mm2) of the new struts against the kept frame, the seal,
#    the three glass parts and every part whose manifest box meets the struts' box; the original strips are run the same way so only NEW
#    contacts count; nearest clearance is reported;
#  G seat view - on-screen width (perpendicular, 25/50/75 % of the visible length) and outline offsets at 720p / 1080p, pixels newly covered.
# Writes data/checks.json. Usage: python c1_check.py <游戏 root> <candidate dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, C = sys.argv[1:3]
sys.path.insert(0, os.path.join(C, 'source')); sys.dont_write_bytecode = True
from fbx_raw import model_mesh, parse_fbx, find
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); SD = os.path.join(UL, 'SourceData'); B10 = os.path.join(SD, 'FBX', 'batch_010.fbx')
CAND = os.path.join(C, 'fbx', 'batch_010_part_01838.fbx'); PIV = os.path.join(C, 'logs', 'pivot', 'part_01838_original_reexport.fbx')
G = json.load(open(os.path.join(C, 'data', 'candidate-geometry.json'), encoding='utf-8')); MAN = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}
TO = np.array([100.0, -100.0, 100.0]); R = {}; OK = True
def lcl(m): return {k: [round(float(x), 6) for x in m['lcl'].get(k, [0, 0, 0] if k != 'Lcl Scaling' else [1, 1, 1])] for k in ('Lcl Translation', 'Lcl Rotation', 'Lcl Scaling')}
def corner_arrays(m):
    V = np.array(m['vertices']); P = m['polygons']
    pos = np.array([V[i] for p in P for i in p]); nrm = np.array(m['normals']['']); uv = {k: np.array(v) for k, v in m['uvs'].items()}
    return P, pos, nrm, uv
orig = model_mesh(B10, 'part_01838'); piv = model_mesh(PIV, 'part_01838'); cand = model_mesh(CAND, 'part_01838')
# ---- A ----
Po, po, no, uo = corner_arrays(orig); Pp, pp, np_, up = corner_arrays(piv)
A = {'sameTriangleCount': len(Po) == len(Pp), 'maxPosDiff_cm': float(np.abs(pp - po).max() * 100) if pp.shape == po.shape else None,
     'maxNormalDiff': float(np.abs(np_ - no).max()) if np_.shape == no.shape else None,
     'maxUVDiff': {k: float(np.abs(up[k] - uo[k]).max()) for k in uo if k in up and up[k].shape == uo[k].shape},
     'lclSame': lcl(piv) == lcl(orig), 'lcl': lcl(orig), 'unitScale': [orig['global'].get('UnitScaleFactor'), piv['global'].get('UnitScaleFactor')],
     'materials': [orig['materials'], piv['materials']]}
A['pass'] = bool(A['sameTriangleCount'] and A['maxPosDiff_cm'] < 1e-4 and A['maxNormalDiff'] < 1e-5 and all(v < 1e-5 for v in A['maxUVDiff'].values())
                 and set(A['maxUVDiff']) == {'UVMap', 'SourceProjection'} and A['lclSame'] and A['unitScale'][0] == A['unitScale'][1] and A['materials'][0] == A['materials'][1])
R['A_pivotControl'] = A; OK &= A['pass']
# ---- B ----
top = parse_fbx(CAND); objs = find(top, 'Objects')[0][2]
models = [(mm[1][1].split(b'\x00')[0].decode(), mm[1][2].decode()) for mm in find(objs, 'Model')]
Pc, pc, nc, uc = corner_arrays(cand)
B = {'models': models, 'materials': cand['materials'], 'lcl': lcl(cand), 'lclSameAsOriginal': lcl(cand) == lcl(orig), 'unitScale': cand['global'].get('UnitScaleFactor'),
     'triangles': len(Pc), 'allTriangles': all(len(p) == 3 for p in Pc), 'uvLayers': sorted(uc), 'ucx': [n for n, _ in models if n.upper().startswith(('UCX_', 'UBX_', 'USP_', 'UCP_'))]}
B['pass'] = bool(models == [('part_01838', 'Mesh')] and B['materials'] == ['mat_0202'] and B['lclSameAsOriginal'] and B['unitScale'] == orig['global'].get('UnitScaleFactor')
                 and B['triangles'] == 142 and B['allTriangles'] and B['uvLayers'] == ['SourceProjection', 'UVMap'] and not B['ucx'])
R['B_identity'] = B; OK &= B['pass']
# ---- C ----
REM = set(G['removedRawFaces']); keep = [i for i in range(len(Po)) if i not in REM]
ko = np.array([3 * i + k for i in keep for k in range(3)]); kc = np.arange(3 * 102)
Cc = {'keptTriangles': len(keep), 'maxPosDiff_cm': float(np.abs(pc[kc] - po[ko]).max() * 100), 'maxNormalDiff': float(np.abs(nc[kc] - no[ko]).max()),
      'maxUVDiff': {k: float(np.abs(uc[k][kc] - uo[k][ko]).max()) for k in uo}, 'orderKept': True}
Cc['pass'] = bool(Cc['maxPosDiff_cm'] < 1e-4 and Cc['maxNormalDiff'] < 1e-5 and all(v < 1e-5 for v in Cc['maxUVDiff'].values()))
R['C_unchanged102'] = Cc; OK &= Cc['pass']
# ---- D ----
UEo = po * TO; UEc = pc * TO
rem_tris = {i: UEo[3 * i:3 * i + 3].round(3).tolist() for i in sorted(REM)}
still = [i for i in sorted(REM) if any(np.allclose(np.sort(UEc[3 * j:3 * j + 3], 0), np.sort(UEo[3 * i:3 * i + 3], 0), atol=1e-3) for j in range(len(Pc)))]
D = {'removedRawFaces': sorted(REM), 'locatedBy': 'vertex positions of the four strut corners (proposal-p0 strut.json), then matched to raw indices', 'removed_ue_cm': rem_tris,
     'stillPresent': still}
D['pass'] = not still and sorted(REM) == [68, 69, 70, 71]; R['D_removed'] = D; OK &= D['pass']
# ---- E ----
new = UEc[3 * 102:].reshape(-1, 3, 3); side = np.sign(new.mean(1)[:, 1]); E = {}
glass = model_mesh(B10, 'part_01822'); gV = np.array(glass['vertices']) * TO; gP = glass['polygons']
g0 = gV[gP[0]]; gn = np.cross(g0[1] - g0[0], g0[2] - g0[0]); gn /= np.linalg.norm(gn); EYE = np.array([725.0, 0.0, 187.0])
if gn @ (EYE - g0[0]) < 0: gn = -gn
def glass_gap(p): return float((p - g0[0]) @ gn)
# winding / normal agreement in the FBX raw frame (right-handed) for EVERY candidate face, and the original's for reference
def agree(P_, V_, N_): return [float(np.cross(V_[3 * i + 1] - V_[3 * i], V_[3 * i + 2] - V_[3 * i]) @ N_[3 * i]) for i in range(len(P_))]
agC, agO = agree(Pc, pc, nc), agree(Po, po, no)
newRaw = pc[3 * 102:].reshape(-1, 3, 3)
for s, name in ((-1, 'left'), (1, 'right')):
    T = new[side == s]; TR = newRaw[side == s]; key = {}; ids = []
    for t in TR:                                                        # topology and volume in the raw frame (the frame the file is in)
        row = []
        for p in t:
            k = tuple(np.round(p, 6)); key.setdefault(k, len(key)); row.append(key[k])
        ids.append(row)
    edges = {}
    for r in ids:
        for a, b in ((r[0], r[1]), (r[1], r[2]), (r[2], r[0])): edges[(a, b)] = edges.get((a, b), 0) + 1
    undirected = {}
    for (a, b), c in edges.items(): undirected[tuple(sorted((a, b)))] = undirected.get(tuple(sorted((a, b))), 0) + c
    closed = all(c == 2 for c in undirected.values()); consistent = all(edges.get((b, a), 0) == 1 for (a, b) in edges) and all(c == 1 for c in edges.values())
    vol = float(sum(np.dot(t[0], np.cross(t[1], t[2])) for t in TR) / 6.0) * 1e6       # raw m3 -> cm3; > 0 = outward in the right-handed file frame
    cen = TR.reshape(-1, 3).mean(0); ax_raw = (np.array(G['struts'][name]['axis']) / TO); ax_raw /= np.linalg.norm(ax_raw)
    outward = []
    for t in TR:
        nn = np.cross(t[1] - t[0], t[2] - t[0]); c = t.mean(0); d = c - cen
        if abs(d @ ax_raw) > 0.7: o = ax_raw * np.sign(d @ ax_raw)    # caps (0.7 m from the middle along the axis)
        else: o = d - ax_raw * (d @ ax_raw)
        outward.append(float(nn @ o) > 0)
    cross2 = [float(np.sum(np.cross(t[1] - t[2], t[0] - t[2]) ** 2)) for t in T]; area = [math.sqrt(c) / 2 for c in cross2]
    fr = G['struts'][name]; n = np.array(fr['towardPilot']); ey = np.array(fr['edgeDir']); Tc = np.array(fr['top_ue']); ax_ = np.array(fr['axis'])
    Bc = np.array(fr['bottom_ue']); pts = np.unique(T.reshape(-1, 3).round(5), axis=0)
    ring = pts[np.abs((pts - Tc) @ ax_) < np.abs((pts - Bc) @ ax_)]                                         # the top ring (cap on the original top edge)
    u = (ring - Tc) @ ey; v = (ring - Tc) @ n; v = np.where(np.abs(v) < 1e-6, 0.0, v)
    back = pts[np.abs((pts - Tc) @ n) < 1e-4]; gaps = [glass_gap(p) for p in back]
    origgap = [glass_gap(p) for i in fr['removedRawFaces'] for p in UEo[3 * i:3 * i + 3]]
    oc = np.array(fr['originalCorners_ue']['top'] + fr['originalCorners_ue']['bottom'])
    backEq = all(min(np.linalg.norm(p - q) for q in pts) < 1e-3 for p in oc)        # the 4 back corners are the original strip corners
    E[name] = {'triangles': len(T), 'welded': {'V': len(key), 'E': len(undirected), 'F': len(T), 'euler': len(key) - len(undirected) + len(T)}, 'closed': closed, 'consistentWinding': consistent,
               'volume_cm3_rawFrame': round(vol, 3), 'allFacesOutward_rawFrame': all(outward), 'minCross2_ueRule': min(cross2), 'minArea_cm2': round(min(area), 4),
               'section_cm': {'ringPoints': len(ring), 'backWidth': round(float(np.ptp(u[np.abs(v) < 1e-4])), 4), 'depth': round(float(v.max()), 4),
                              'frontWidth': round(float(np.ptp(u[np.abs(v - v.max()) < 1e-4])), 4), 'breakAt': round(float(sorted(set(np.round(v, 4)))[1]), 4),
                              'breakWidth': round(float(np.ptp(u[np.abs(v - sorted(set(np.round(v, 4)))[1]) < 1e-4])), 4), 'backCornersAreOriginal': backEq},
               'length_cm': fr['length_cm'], 'gapToGlass_cm': [round(min(gaps), 4), round(max(gaps), 4)], 'originalGapToGlass_cm': [round(min(origgap), 4), round(max(origgap), 4)]}
    E[name]['pass'] = bool(closed and consistent and vol > 0 and all(outward) and E[name]['welded']['euler'] == 2 and min(cross2) > 1e-8 and min(area) >= 1e-4
                           and E[name]['section_cm']['ringPoints'] == 6 and backEq
                           and abs(E[name]['section_cm']['backWidth'] - 4.5) < 1e-3 and abs(E[name]['section_cm']['depth'] - 1.0) < 1e-3
                           and abs(E[name]['section_cm']['frontWidth'] - 2.0) < 1e-3 and abs(E[name]['section_cm']['breakAt'] - 0.5) < 1e-3
                           and abs(E[name]['section_cm']['breakWidth'] - 3.3) < 1e-3
                           and abs(min(gaps) - min(origgap)) < 1e-3 and abs(max(gaps) - max(origgap)) < 1e-3)
    OK &= E[name]['pass']
E['normalsAgreeWithWinding_rawFrame'] = {'candidateMinDot': min(agC), 'originalMinDot': min(agO), 'pass': min(agC) > 0 and min(agO) > 0}
OK &= E['normalsAgreeWithWinding_rawFrame']['pass']
R['E_newStruts'] = E
# ---- F interference ----
def tri_tri(t1, t2, eps=1e-6):                                          # separating-axis test, eps in cm (axes normalised); True = touching or crossing
    def sep(axis):
        l2 = np.dot(axis, axis)
        if l2 < 1e-18: return False
        axis = axis / math.sqrt(l2); p1 = t1 @ axis; p2 = t2 @ axis
        return p1.max() < p2.min() - eps or p2.max() < p1.min() - eps
    e1 = [t1[1] - t1[0], t1[2] - t1[1], t1[0] - t1[2]]; e2 = [t2[1] - t2[0], t2[2] - t2[1], t2[0] - t2[2]]
    n1 = np.cross(e1[0], -e1[2]); n2 = np.cross(e2[0], -e2[2])
    axes = [n1, n2] + [np.cross(a, b) for a in e1 for b in e2] + [np.cross(n, e) for n in (n1, n2) for e in e1 + e2]   # + in-plane axes: coplanar pairs
    return not any(sep(ax) for ax in axes)
def inset(t, d=1e-3):                                                   # every edge moved inward by d cm (0.01 mm): homothety about the incentre
    a, b, c = np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[0] - t[1])
    I = (a * t[0] + b * t[1] + c * t[2]) / (a + b + c); r = np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / (a + b + c)
    return I + (t - I) * (max(r - d, 0.0) / r)
def pt_tri(p, a, b, c):
    ab, ac = b - a, c - a; n = np.cross(ab, ac); nn = np.linalg.norm(n)
    if nn < 1e-12: return 1e9
    n /= nn; q = p - n * ((p - a) @ n); M = np.array([ab, ac]).T; uv, *_ = np.linalg.lstsq(M, q - a, rcond=None)
    if uv[0] >= -1e-9 and uv[1] >= -1e-9 and uv.sum() <= 1 + 1e-9: return abs((p - a) @ n)
    def seg(p, a, b): t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-18), 0, 1); return np.linalg.norm(p - (a + t * (b - a)))
    return min(seg(p, a, b), seg(p, b, c), seg(p, c, a))
def coplanar_overlap_mm2(t1, t2):
    n1 = np.cross(t1[1] - t1[0], t1[2] - t1[0]); n1 /= np.linalg.norm(n1); n2 = np.cross(t2[1] - t2[0], t2[2] - t2[0]); n2 /= np.linalg.norm(n2)
    if abs(n1 @ n2) < 0.9999 or abs((t2[0] - t1[0]) @ n1) > 0.005: return 0.0
    ax = np.argmax(np.abs(n1)); idx = [i for i in range(3) if i != ax]; poly = [p[idx] for p in t1]
    clip = [p[idx] for p in t2]
    def area(pl): return 0.5 * abs(sum(pl[i][0] * pl[(i + 1) % len(pl)][1] - pl[(i + 1) % len(pl)][0] * pl[i][1] for i in range(len(pl)))) if len(pl) > 2 else 0.0
    sgn = 1 if (clip[1][0] - clip[0][0]) * (clip[2][1] - clip[0][1]) - (clip[1][1] - clip[0][1]) * (clip[2][0] - clip[0][0]) > 0 else -1
    for i in range(3):
        a, b = clip[i], clip[(i + 1) % 3]; inside = lambda p: sgn * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) >= 0; out = []
        for j in range(len(poly)):
            p, q = poly[j], poly[(j + 1) % len(poly)]
            if inside(q):
                if not inside(p): out.append(inter(p, q, a, b))
                out.append(q)
            elif inside(p): out.append(inter(p, q, a, b))
        poly = out
        if not poly: return 0.0
    return area(poly) * 100.0 / abs(n1[ax])                                  # cm2 -> mm2, de-project
def inter(p, q, a, b):
    d1 = q - p; d2 = b - a; den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-15: return q
    t = ((a[0] - p[0]) * d2[1] - (a[1] - p[1]) * d2[0]) / den; return p + t * d1
newT = new; origT = UEo.reshape(-1, 3, 3)[sorted(REM)]
lo = newT.reshape(-1, 3).min(0) - 2; hi = newT.reshape(-1, 3).max(0) + 2
others = {'part_01838 kept 102': UEc[:3 * 102].reshape(-1, 3, 3)}
checked, unverified = [], []
for pid, p in MAN.items():
    if pid == 'part_01838' or not (np.all(np.array(p['boundsMax']) >= lo) and np.all(np.array(p['boundsMin']) <= hi)): continue
    mm = model_mesh(os.path.join(SD, 'FBX', p['fbx']), pid); V = np.array(mm['vertices']) * TO + np.array(p['origin'])
    if not (np.allclose(V.min(0), p['boundsMin'], atol=0.2) and np.allclose(V.max(0), p['boundsMax'], atol=0.2)): unverified.append(pid); continue
    others['%s %s' % (pid, p['name'])] = np.array([V[f] for f in mm['polygons'] if len(f) == 3] + [V[[f[0], f[k], f[k + 1]]] for f in mm['polygons'] if len(f) > 3 for k in range(1, len(f) - 1)])
    checked.append(pid)
def contacts(TS):
    res = {}
    for name, OT in others.items():
        omin, omax = OT.min(1), OT.max(1); hits, pen, cop, near = 0, 0, 0.0, 1e9
        for t in TS:
            tmin, tmax = t.min(0), t.max(0); cand_ = np.where(np.all(omax >= tmin - 0.5, 1) & np.all(omin <= tmax + 0.5, 1))[0]
            for j in cand_:
                o = OT[j]
                if tri_tri(t, o):
                    hits += 1
                    if tri_tri(inset(t), inset(o)): pen += 1                    # still meeting after both are inset 0.01 mm = crossing, not touching
                cop += coplanar_overlap_mm2(t, o)
                near = min(near, min(pt_tri(p, *o) for p in t), min(pt_tri(p, *t) for p in o))
        res[name] = {'contactPairs': hits, 'touchingOnly': hits - pen, 'crossing': pen, 'coplanarOverlap_mm2': round(cop, 4),
                     'nearestVertexFace_cm': None if near > 1e8 else round(near, 4)}
    return res
Fn = contacts(newT); Fo = contacts(origT)
newHits = {k: v for k, v in Fn.items() if v['crossing'] > Fo[k]['crossing'] or v['coplanarOverlap_mm2'] > max(1.0, Fo[k]['coplanarOverlap_mm2'])}
R['F_interference'] = {'checkedParts': checked, 'unverifiedParts': unverified, 'newStruts': Fn, 'originalStrips': Fo, 'newContacts': newHits,
                       'pass': not newHits and not unverified}
OK &= R['F_interference']['pass']
# ---- G seat view ----
def cam(res):
    w, h = (1920, 1080) if res == '1080' else (1280, 720); f = (w / 2) / math.tan(math.radians(38))
    return (lambda p: np.stack([w / 2 + (p[..., 1] - EYE[1]) / (p[..., 0] - EYE[0]) * f, h / 2 - (p[..., 2] - EYE[2]) / (p[..., 0] - EYE[0]) * f], -1)), (w, h)
Gs = {}
for res in ('1080', '720'):
    pr, (w, h) = cam(res); vis_y = 705 * h / 1080
    def mask(TS):
        im = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(im)
        for t in TS:
            if np.any(t[:, 0] - EYE[0] < 5): continue
            dr.polygon([tuple(x) for x in pr(t)], fill=255)
        a = np.asarray(im) > 0; a[int(vis_y):] = False; return a
    for s, name in ((-1, 'left'), (1, 'right')):
        mo = mask(origT[np.sign(origT.mean(1)[:, 1]) == s]); mn = mask(newT[side == s]); fr = G['struts'][name]
        top, bot = pr(np.array(fr['top_ue'])), pr(np.array(fr['bottom_ue'])); u = (bot - top) / np.linalg.norm(bot - top); nn = np.array([-u[1], u[0]])
        t1 = (vis_y - top[1]) / (bot[1] - top[1]); t0 = 0.0
        for t in np.linspace(0, 1, 4000):
            p = top + (bot - top) * t
            if 0 <= p[0] < w and 0 <= p[1] < h: t0 = t; break
        rows = []
        for frac in (.25, .5, .75):
            c = top + (bot - top) * (t0 + (t1 - t0) * frac); so, sn = [], []
            for sv in np.arange(-80, 80, .25):
                p = c + nn * sv
                if 0 <= p[0] < w and 0 <= p[1] < h:
                    if mo[int(p[1]), int(p[0])]: so.append(sv)
                    if mn[int(p[1]), int(p[0])]: sn.append(sv)
            rows.append({'at': frac, 'width_old': len(so) * .25, 'width_new': len(sn) * .25,
                         'edgeShift_px': [round(min(sn) - min(so), 2), round(max(sn) - max(so), 2)] if so and sn else None})
        Gs.setdefault(res, {})[name] = {'rows': rows, 'pixelsOld': int(mo.sum()), 'pixelsNew': int(mn.sum()), 'newlyCovered': int((mn & ~mo).sum()), 'freed': int((mo & ~mn).sum()),
                                        'pass': all(r['width_new'] <= r['width_old'] for r in rows) and mn.sum() <= mo.sum() and int((mn & ~mo).sum()) == 0}
        OK &= Gs[res][name]['pass']
R['G_seatView'] = Gs
# eye-offset sensitivity, information only (the acceptance camera is the nominal seat eye). Whether the strut covers new pixels depends on the
# eye position only: field of view and resolution scale the image uniformly about its centre.
def mask_at(res, eye, TS):
    w, h = (1920, 1080) if res == '1080' else (1280, 720); f = (w / 2) / math.tan(math.radians(38)); im = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(im)
    for t in TS:
        q = np.stack([w / 2 + (t[:, 1] - eye[1]) / (t[:, 0] - eye[0]) * f, h / 2 - (t[:, 2] - eye[2]) / (t[:, 0] - eye[0]) * f], -1); dr.polygon([tuple(x) for x in q], fill=255)
    a = np.asarray(im) > 0; a[int(705 * h / 1080):] = False; return a
offs = {'y-2': (0, -2, 0), 'y+2': (0, 2, 0), 'z-2': (0, 0, -2), 'z+2': (0, 0, 2), 'x-3': (-3, 0, 0), 'x+3': (3, 0, 0)}; info = {}
for k, dlt in offs.items():
    eye = EYE + np.array(dlt, float); tot = {}
    for res in ('1080', '720'):
        tot[res] = sum(int((mask_at(res, eye, newT[side == s]) & ~mask_at(res, eye, origT[np.sign(origT.mean(1)[:, 1]) == s])).sum()) for s in (-1, 1))
    info[k] = tot
R['G_eyeOffsetInfo'] = {'newlyCoveredPx_bothStruts': info, 'eye_ue_cm': EYE.tolist(), 'offsets_cm': offs, 'note': 'information only, not a pass criterion'}
# whole strut from the nominal eye (information): no frame edge, no hood cut. From a fixed eye, turning the head about the eye does not change
# what covers what, so this also stands for looking up / down along the strut. Canvas 3x the 1080p frame at the 1080p focal length.
def mask_full(TS, k=3):
    w, h = 1920, 1080; f = (w / 2) / math.tan(math.radians(38)); ox, oy = w * (k - 1) / 2, h * (k - 1) / 2; im = Image.new('L', (w * k, h * k), 0); dr = ImageDraw.Draw(im)
    for t in TS:
        q = np.stack([ox + w / 2 + (t[:, 1] - EYE[1]) / (t[:, 0] - EYE[0]) * f, oy + h / 2 - (t[:, 2] - EYE[2]) / (t[:, 0] - EYE[0]) * f], -1); dr.polygon([tuple(x) for x in q], fill=255)
    return np.asarray(im) > 0, (ox, oy, f)
full = {}
for s, name in ((-1, 'left'), (1, 'right')):
    mo, (ox, oy, f) = mask_full(origT[np.sign(origT.mean(1)[:, 1]) == s]); mn, _ = mask_full(newT[side == s]); nc = mn & ~mo; ys, xs = np.nonzero(nc)
    fr = G['struts'][name]; pt = lambda p: np.array([ox + 960 + (p[1] - EYE[1]) / (p[0] - EYE[0]) * f, oy + 540 - (p[2] - EYE[2]) / (p[0] - EYE[0]) * f])
    a_, b_ = pt(np.array(fr['top_ue'])), pt(np.array(fr['bottom_ue']))
    along = ((np.stack([xs, ys], 1) - a_) @ (b_ - a_)) / ((b_ - a_) @ (b_ - a_)) if len(xs) else np.array([])
    ax_ = np.array(fr['axis']); caps = {}
    for t, tr in zip(newT[side == s], newRaw[side == s]):
        nr = np.cross(tr[1] - tr[0], tr[2] - tr[0]); nu = nr * np.array([1.0, -1.0, 1.0]); nu /= np.linalg.norm(nu)   # outward normal carried to UE (mirror)
        if abs(nu @ ax_) > 0.9:
            k_ = 'top' if nu @ ax_ < 0 else 'bottom'; caps.setdefault(k_, []).append(bool(nu @ (EYE - t.mean(0)) > 0))
    full[name] = {'pixelsOld': int(mo.sum()), 'pixelsNew': int(mn.sum()), 'newlyCovered': int(nc.sum()), 'freed': int((mo & ~mn).sum()),
                  'newlyCoveredAlong_0top_1bottom': [round(float(along.min()), 4), round(float(along.max()), 4)] if len(xs) else None,
                  'endsOnScreen_px1080': {'top': [round(float(a_[0] - ox), 1), round(float(a_[1] - oy), 1)], 'bottom': [round(float(b_[0] - ox), 1), round(float(b_[1] - oy), 1)]},
                  'capFacesEye': {k_: all(v) if all(v) or not any(v) else 'mixed' for k_, v in caps.items()}}
R['G_fullLengthInfo'] = {'struts': full, 'note': 'information only: whole strut from the nominal eye, 1080p pixel scale, no frame edge, no hood cut'}
R['note'] = 'CPU geometry checks only; Unreal import, GPU look, AA / mips and the bright edge next to each strut are engineering items. installed / unrealVerified / gpuVerified stay false.'
R['inputs'] = {'batch_010.fbx': sha(B10), 'candidate.fbx': sha(CAND), 'pivotReexport.fbx': sha(PIV), 'geometry.json': sha(os.path.join(C, 'data', 'candidate-geometry.json'))}
R['pass'] = bool(OK)
json.dump(R, open(os.path.join(C, 'data', 'checks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('C1_CHECK', 'PASS' if OK else 'FAIL', {k: (v.get('pass') if isinstance(v, dict) and 'pass' in v else None) for k, v in R.items()})
print(' E', {k: (v['section_cm'], v['gapToGlass_cm'], v['originalGapToGlass_cm'], v['welded'], v['volume_cm3_rawFrame'], v['allFacesOutward_rawFrame']) for k, v in E.items() if k in ('left', 'right')},
      E['normalsAgreeWithWinding_rawFrame'])
print(' F new contacts', R['F_interference']['newContacts'], 'unverified', unverified, 'checked', len(checked))
for res in Gs:
    for s in Gs[res]: print(' G', res, s, [(r['width_old'], r['width_new'], r['edgeShift_px']) for r in Gs[res][s]['rows']], 'newly', Gs[res][s]['newlyCovered'], 'freed', Gs[res][s]['freed'])
