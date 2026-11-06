# ART-OPT-02 candidate-p1 (Claude, MAIN379 permission): builds the replacement geometry of batch_010.fbx / part_01838 as plain data.
# 1 reads the original model raw from the FBX (fbx_raw, float64 file values: metres, UE = (x, -y, z) * 100, origin 0);
# 2 finds the strut triangles BY VERTEX POSITION (the four corners of each strut as measured in proposal-p0 data/strut.json) and checks they
#   are exactly raw polygons {68, 69, 70, 71} (left 70-71, right 68-69) - the face index alone is not trusted;
# 3 replaces each strut by a closed prism, both ends capped on the original end edges, 20 triangles per strut. Section (cm, u along the end
#   edge, v toward the pilot): back 4.5 on the original strip plane (glass gap unchanged), sides drawn in along the seat's line of sight with
#   a break at v 0.5 (half-width 1.65), front face 2.0 at v 1.0. Why not the approved C numbers (back 3.7 / chamfer 0.5): the exterior
#   mullion part_02460 (Kestrel/ExteriorP2/Cockpit_n01815, the "bright edge") is an open channel behind the strip and the original 4.5 cm
#   strip is its cabin-side cover. The approved C built as specified (argument "approvedC", scratch dir only) and ray-probed in the scene
#   (data/raycast-approvedC.json) shows that channel along the inner edge of each strut: 5-7 samples of 0.5 px per probed row turn from the
#   strut into back-facing part_02460 faces = a new 2.5-3.5 px see-through seam; its outer side wall also covers 1-2 new samples. Keeping
#   the back at 4.5 and tapering the sides keeps the seat silhouette inside the original strip (checked in c1_check.py G: 0 newly covered
#   px at 720p / 1080p for the nominal eye; the break / front half-widths were picked by a scan of the same mask test).
# 4 winding and normals are set in the FBX raw frame (right-handed; UE is its mirror): every new triangle's raw cross product points out of
#   the prism, as the original faces' raw cross products agree with their file normals (asserted). Normals per corner = face normal (the
#   original part is flat-shaded); UVs follow the original part's own rule, an exact box projection in metres by dominant normal axis
#   (asserted on all 318 original corners) for both layers UVMap and SourceProjection.
# Keeps the other 102 triangles exactly (same vertex entries, order, normals, UVs). Writes data/candidate-geometry.json.
# Usage: python c1_geom.py <游戏 root> <candidate dir> [approvedC]   (approvedC: evidence build of the MAIN379 numbers, never the candidate)
import sys, os, json, hashlib
import numpy as np
ROOT, C = sys.argv[1:3]
sys.path.insert(0, os.path.join(C, 'source')); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FBX = os.path.join(ROOT, 'Starship-Unreal-Lab', 'SourceData', 'FBX', 'batch_010.fbx')
PROP = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-OPT-02-model-detail-v1', 'proposal-p0')
assert sha(os.path.join(PROP, 'SHA256SUMS.txt')) == 'aa4146f515f4e51abcf3dd23970d3347628877ee744a4a2714c8d1f057fe3a28'
S = json.load(open(os.path.join(PROP, 'data', 'strut.json'), encoding='utf-8'))
m = model_mesh(FBX, 'part_01838'); RAW = np.array(m['vertices'], float); POL = m['polygons']; NRM = np.array(m['normals'][''], float)
UV = {k: np.array(v, float) for k, v in m['uvs'].items()}
assert RAW.shape == (318, 3) and len(POL) == 106 and all(len(p) == 3 for p in POL) and m['materials'] == ['mat_0202']
TOUE = np.array([100.0, -100.0, 100.0]); UE = RAW * TOUE
# ---- convention of the original: raw winding cross product agrees with the file normal on every face ----
agree = [float(np.cross(RAW[f[1]] - RAW[f[0]], RAW[f[2]] - RAW[f[0]]) @ NRM[3 * i]) for i, f in enumerate(POL)]
assert min(agree) > 0, ('original raw winding vs normals', min(agree))
# ---- UV rule check on the original ----
def uv_rule(pos, n):
    a = int(np.argmax(np.abs(n))); x, y, z = pos
    return {'UVMap': [(-y, 1 - z), (-x, 1 - z), (-y, x + 1)][a], 'SourceProjection': [(-y, z), (x, z), (-y, x)][a]}
err = 0.0
for fi, f in enumerate(POL):
    for k, vi in enumerate(f):
        r = uv_rule(RAW[vi], NRM[3 * fi + k])
        for L in ('UVMap', 'SourceProjection'): err = max(err, float(np.abs(np.array(r[L]) - UV[L][3 * fi + k]).max()))
assert err < 1e-5, err
# ---- 2 strut triangles by position ----
def corners(side):
    st = S['struts'][side]; t, b = np.array(st['top_ue']), np.array(st['bottom_ue']); w = st['width_cm'] / 2
    return [t + [0, -w, 0], t + [0, w, 0], b + [0, -w, 0], b + [0, w, 0]]
found = {}
for side in ('left', 'right'):
    cs = corners(side); hit = []
    for fi, f in enumerate(POL):
        if all(min(np.linalg.norm(UE[vi] - c) for c in cs) < 0.15 for vi in f): hit.append(fi)   # strut.json stores 0.1 cm rounding
    found[side] = hit
assert sorted(found['left']) == [70, 71] and sorted(found['right']) == [68, 69], found
REMOVE = sorted(found['left'] + found['right'])
# ---- 3 prisms ----
APPROVED_C = [(-1.85, 0.0), (1.85, 0.0), (1.85, 0.5), (1.35, 1.0), (-1.35, 1.0), (-1.85, 0.5)]  # MAIN379 numbers: back 3.7, depth 1.0, chamfer 0.5, centred
SECTION = [(-2.25, 0.0), (2.25, 0.0), (1.65, 0.5), (1.0, 1.0), (-1.0, 1.0), (-1.65, 0.5)]    # (u along the end edge, v toward the pilot) cm
if len(sys.argv) > 3 and sys.argv[3] == 'approvedC': SECTION = APPROVED_C                   # evidence build in a scratch dir only (data/raycast-approvedC.json)
EYE = np.array(S['camera']['eye_ue_cm'])
NEW_TRIS = []; FRAMES = {}
for side in ('left', 'right'):
    fs = found[side]; vs = UE[[vi for fi in fs for vi in POL[fi]]]; uniq = np.unique(vs.round(4), axis=0)
    top = uniq[uniq[:, 2] > 200]; bot = uniq[uniq[:, 2] < 200]; assert len(top) == 2 and len(bot) == 2
    top = top[np.argsort(top[:, 1])]; bot = bot[np.argsort(bot[:, 1])]
    T, B = top.mean(0), bot.mean(0); ey = (top[1] - top[0]) / np.linalg.norm(top[1] - top[0])
    assert np.allclose((bot[1] - bot[0]) / np.linalg.norm(bot[1] - bot[0]), ey, atol=1e-6)
    assert abs(np.linalg.norm(top[1] - top[0]) - 4.5) < 1e-3 and abs(np.linalg.norm(bot[1] - bot[0]) - 4.5) < 1e-3
    a = (B - T) / np.linalg.norm(B - T); n = np.cross(a, ey); n /= np.linalg.norm(n)
    if n @ (EYE - (T + B) / 2) < 0: n = -n
    f0 = UE[POL[fs[0]]]; fn = np.cross(f0[1] - f0[0], f0[2] - f0[0]); fn /= np.linalg.norm(fn)
    assert abs(abs(fn @ n) - 1) < 1e-6                                    # back face plane = original strip plane
    RT = [T + u * ey + v * n for u, v in SECTION]; RB = [B + u * ey + v * n for u, v in SECTION]
    if SECTION is not APPROVED_C: assert np.allclose([RT[0], RT[1], RB[0], RB[1]], [top[0], top[1], bot[0], bot[1]], atol=1e-6)   # back corners = original strip corners
    cT = sum(RT) / 6; cB = sum(RB) / 6
    tris = []                                                               # (triangle, kind): sides first, then the two caps
    for i in range(6):
        j = (i + 1) % 6; tris += [([RT[i], RT[j], RB[j]], 'side'), ([RT[i], RB[j], RB[i]], 'side')]
    for ring, kind in ((RT, 'top'), (RB, 'bottom')):                      # strip triangulation of the hexagon, smallest 0.5 cm2 (a fan from a back
        for i0, i1, i2 in ((0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)):    # corner leaves a 0.0125 cm2 sliver: back corner, break and front are near collinear)
            tris.append(([ring[i0], ring[i1], ring[i2]], kind))
    fixed = []
    for t, kind in tris:
        t = [np.array(p) for p in t]; c = sum(t) / 3
        if kind == 'top': o = cT - cB                                        # caps face away from the prism
        elif kind == 'bottom': o = cB - cT
        else:
            s = (c - cT) @ a / ((cB - cT) @ a); o = c - (cT + (cB - cT) * s)   # sides face away from the centre line
        r = [p / TOUE for p in t]; o_raw = o / TOUE                            # to the FBX raw frame (a mirror of UE), then orient there
        if np.cross(r[1] - r[0], r[2] - r[0]) @ o_raw < 0: r = [r[0], r[2], r[1]]
        fixed.append(r)
    NEW_TRIS += fixed
    FRAMES[side] = {'removedRawFaces': fs, 'top_ue': T.round(4).tolist(), 'bottom_ue': B.round(4).tolist(), 'edgeDir': ey.round(6).tolist(), 'axis': a.round(6).tolist(),
                    'towardPilot': n.round(6).tolist(), 'length_cm': round(float(np.linalg.norm(B - T)), 3), 'triangles': len(fixed),
                    'originalCorners_ue': {'top': top.round(4).tolist(), 'bottom': bot.round(4).tolist()}}
# ---- 4 assemble: keep the 102 original triangles as they are (vertex entries, order, normals, UVs), append the new ones ----
verts, polys, norms, uvs = [], [], [], {'UVMap': [], 'SourceProjection': []}
for fi, f in enumerate(POL):
    if fi in REMOVE: continue
    base = len(verts)
    for k, vi in enumerate(f):
        verts.append(RAW[vi].tolist()); norms.append(NRM[3 * fi + k].tolist())
        for L in uvs: uvs[L].append(UV[L][3 * fi + k].tolist())
    polys.append([base, base + 1, base + 2])
KEPT = len(polys)
for raw in NEW_TRIS:
    nn = np.cross(raw[1] - raw[0], raw[2] - raw[0]); nn /= np.linalg.norm(nn); base = len(verts)
    for p in raw:
        verts.append(p.tolist()); norms.append(nn.tolist()); r = uv_rule(p, nn)
        for L in uvs: uvs[L].append([float(x) for x in r[L]])
    polys.append([base, base + 1, base + 2])
assert KEPT == 102 and len(polys) == 142
json.dump({'source': {'fbx': 'Starship-Unreal-Lab/SourceData/FBX/batch_010.fbx', 'sha256': sha(FBX), 'model': 'part_01838', 'material': 'mat_0202',
                      'lcl': {k: v for k, v in m['lcl'].items() if k.startswith('Lcl')}, 'unitScaleFactor': m['global'].get('UnitScaleFactor')},
           'proposal': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/proposal-p0', 'SHA256SUMS': 'aa4146f515f4e51abcf3dd23970d3347628877ee744a4a2714c8d1f057fe3a28'},
           'uvRule': 'UVMap: x-dominant (-y, 1-z), y-dominant (-x, 1-z), z-dominant (-y, x+1); SourceProjection: (-y, z), (x, z), (-y, x); raw metres; max error on the 318 original corners %.2e' % err,
           'windingConvention': 'raw (FBX) right-handed: cross(v1 - v0, v2 - v0) agrees with the file normal on all 106 original faces (min dot %.3e); new faces built the same way' % min(agree),
           'section_cm': SECTION, 'approvedC_cm': APPROVED_C,
           'sectionChange': 'back kept at 4.5 (covers the part_02460 mullion channel like the original strip); sides drawn in to stay inside the seat silhouette',
           'removedRawFaces': REMOVE, 'struts': FRAMES, 'keptTriangles': KEPT, 'totalTriangles': len(polys),
           'original': {'vertices': RAW.tolist(), 'polygons': POL, 'normals': NRM.tolist(), 'uvs': {k: v.tolist() for k, v in UV.items()}},
           'candidate': {'vertices': verts, 'polygons': polys, 'normals': norms, 'uvs': uvs}},
          open(os.path.join(C, 'data', 'candidate-geometry.json'), 'w', encoding='utf-8'))
print('C1_GEOM removed', REMOVE, 'kept', KEPT, 'total', len(polys), 'uv rule err %.1e' % err, 'winding agree min %.2e' % min(agree))
