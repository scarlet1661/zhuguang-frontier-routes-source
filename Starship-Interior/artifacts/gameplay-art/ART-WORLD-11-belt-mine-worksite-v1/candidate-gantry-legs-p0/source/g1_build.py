# ART-WORLD-11 candidate-gantry-legs-p0 (Claude, MAIN618): the two main columns of the loader gantry of the belt mine (row belt_mine/000) rebuilt
# inside their own envelope as I-section columns. Source = the installed gantry FBX of MAIN563 (196 triangles); its other 140 triangles (crossbeam,
# hopper, chute, rails) are copied corner by corner, and so are the end faces and corner chamfers of each column (12 of its 28 triangles).
# Per column, the two broad faces (14 m x 36 m, looking east and west) and the two caps are replaced:
#   edge posts    the 2.6 m at the south and at the north end stay in the old face plane over the full height: two posts, each standing on one
#                 of the two existing rails and running up into the crossbeam
#   web           between the posts the face is set back 1.15 m on both sides (a 0.7 m web), from the top of the foot block to the head haunch;
#                 the web faces use the DARK slot of the gantry (MI_W04_GreyDark, strip D of the installed page), everything else the shell slot
#   foot          a solid block over the full section, 2.75 m high, covering the ends of both rails; on its ledge two triangular gusset plates
#                 (0.6 m thick, 4.4 m high) lean against the web
#   head          a solid block under and inside the crossbeam; it joins the web by a sloped haunch
#   stiffeners    two level plates across the recess (0.6 m thick, 0.15 m behind the face)
# Nothing leaves the old column solid; foot, head, outline, chamfers, pivot, the two slots and their order are kept. UV0 of the new faces follows
# the MAIN563 rules on the installed page (shell: sides on the panel strip from the foot of the column, up-facing faces on the dust strip,
# down-facing on the plain swatch; dark: strip D along the height), so the installed material instances fit as they are. Plain Python + numpy;
# the FBX is written into the source FBX as template (k6_fbxio); the node keeps its name.
# Usage: python g1_build.py <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from g1_common import *
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
PAR = {'unit': 'cm, site frame (heights are site z; the column foot is at -215, the deck top at -205)', 'postWidth': 260.0, 'recessDepth': 115.0, 'footTop': 60.0, 'gusset': {'topZ': 500.0, 'thickness': 60.0, 'atThirdsOfTheWeb': [1, 2]},
       'headHaunchBottom': 2150.0, 'headBottom': 2350.0, 'stiffeners': [[800.0, 860.0], [1500.0, 1560.0]], 'behindFace': 15.0, 'webSlot': 'MI_W04_GreyDark'}
B = Mesh(SRC); assert B.model == 'SM_W04_Mine_LoaderGantry' and len(B.TRI) == 196 and (B.MAT[sum(LEGS, [])] == 0).all(); SHELL = 0; DARK = B.slots.index(PAR['webSlot']); SD = ST['D']
def start_at_extra(q, extras):
    """rotate a convex polygon so that it starts at one of its extra points (points on a straight edge), if it has any: the fan from there has no flat triangle"""
    for i, p in enumerate(q):
        if any(np.abs(p - e).max() < 1e-9 for e in extras): return q[i:] + q[:i]
    return q
def build_leg(leg):
    """returns the kept source ordinals and the new faces [(polygon (k, 3) site cm, normal site, part, slot)] of one column; every polygon is convex and its
    first corner does not lie on an edge that carries extra points, so a fan from the first corner triangulates it"""
    S = B.S[leg]; lo = S.reshape(-1, 3).min(0); hi = S.reshape(-1, 3).max(0); xa, xb = lo[0], hi[0]; y0, y1 = lo[1], hi[1]; zb, zt = lo[2], hi[2]; n = swapd(B.N[leg][:, 0]); kept = [i for i, m in zip(leg, n) if abs(m[2]) < 0.5 and abs(abs(m[0]) - 1.0) > 1e-6]      # end faces and chamfers
    ch = float(np.unique(np.round(S[..., 1], 4))[1] - y0); assert abs(ch - 12.0) < 1e-6 and len(kept) == 12
    ya, yb = y0 + PAR['postWidth'], y1 - PAR['postWidth']; yc0, yc1 = y0 + ch, y1 - ch; D = PAR['recessDepth']; dr = PAR['behindFace']; G = PAR['gusset']; z1, zg, z3, z4 = PAR['footTop'], G['topZ'], PAR['headHaunchBottom'], PAR['headBottom']
    gy = []
    for k in G['atThirdsOfTheWeb']: c = ya + (yb - ya) * k / 3.0; gy += [c - G['thickness'] / 2, c + G['thickness'] / 2]
    ycol = [ya] + gy + [yb]; isg = [False, True, False, True, False]; rest = [(zg, None)]; z = zg; segs = []
    for ra, rb in PAR['stiffeners']: segs += [(z, ra, D, D, 'web'), (ra, rb, dr, dr, 'stiffener')]; z = rb
    segs += [(z, z3, D, D, 'web'), (z3, z4, D, 0.0, 'haunch')]; assert zb < z1 < zg < segs[0][1] and z4 < zt; zin = [zb, z1] + [s[0] for s in segs] + [z4, zt]; F = []
    for xf, s in ((xb, -1.0), (xa, 1.0)):                       # the east face and the west face; s = inward direction in x
        P = lambda y, z_, d=0.0: np.array([xf + s * d, y, z_]); out = np.array([-s, 0.0, 0.0]); add = lambda pts, nrm, part, slot=SHELL: F.append((np.array(pts), np.array(nrm, float), part, slot))
        add([P(yc0, zb)] + [P(ya, z_) for z_ in zin] + [P(yc0, zt)], out, 'post_face'); add([P(yc1, zt)] + [P(yb, z_) for z_ in zin[::-1]] + [P(yc1, zb)], out, 'post_face')
        add([P(ya, zb), P(yb, zb)] + [P(y, z1) for y in ycol[::-1]], out, 'foot_face'); add([P(ya, z4), P(yb, z4), P(yb, zt), P(ya, zt)], out, 'head_face')
        for c in range(5):                                      # the foot zone of the recess: web columns and the two gussets
            a, b = ycol[c], ycol[c + 1]; da = dr if isg[c] else D
            q = [P(a, z1), P(b, z1)] + ([P(b, z1, dr)] if (not isg[c] and c < 4 and isg[c + 1]) else []) + [P(b, z1, da), P(a, z1, da)] + ([P(a, z1, dr)] if (not isg[c] and c > 0 and isg[c - 1]) else [])
            add(start_at_extra(q, [P(b, z1, dr), P(a, z1, dr)]), [0, 0, 1], 'gusset_toe' if isg[c] else 'foot_ledge')
            if isg[c]:
                q = [P(a, z1, dr), P(b, z1, dr), P(b, zg, D), P(a, zg, D)]; nrm = np.cross(q[1] - q[0], q[3] - q[0]); nrm = nrm / np.linalg.norm(nrm); add(q, nrm if nrm[0] * (-s) > 0 else -nrm, 'gusset_face')
                add([P(a, z1, dr), P(a, zg, D), P(a, z1, D)], [0, -1, 0], 'gusset_side'); add([P(b, z1, dr), P(b, zg, D), P(b, z1, D)], [0, 1, 0], 'gusset_side')
            else: add([P(a, z1, D), P(b, z1, D), P(b, zg, D), P(a, zg, D)], out, 'web_face', DARK)
        for yy, ny in ((ya, 1.0), (yb, -1.0)): add([P(yy, z1), P(yy, zg), P(yy, zg, D), P(yy, z1, D)], [0, ny, 0], 'post_cheek')
        for k, (za, zb_, da, db, kind) in enumerate(segs):
            if k == 0: q = [P(ya, zb_, db)] + [P(y, za, da) for y in ycol] + [P(yb, zb_, db)]           # its lower edge carries the corners of the foot zone
            else: q = [P(ya, za, da), P(yb, za, da), P(yb, zb_, db), P(ya, zb_, db)]
            if kind == 'haunch': nrm = np.cross(q[1] - q[0], q[3] - q[0]); nrm = nrm / np.linalg.norm(nrm); nrm = nrm if nrm[0] * (-s) > 0 else -nrm
            else: nrm = out
            add(q, nrm, {'web': 'web_face', 'stiffener': 'stiffener_face', 'haunch': 'head_haunch'}[kind], DARK if kind == 'web' else SHELL)
            for yy, ny in ((ya, 1.0), (yb, -1.0)):                # cheeks of the two posts
                up = [P(yy, zb_, dr)] if (kind == 'web' and k + 1 < len(segs) and segs[k + 1][4] == 'stiffener') else []; dn_ = [P(yy, za, dr)] if (kind == 'web' and k > 0 and segs[k - 1][4] == 'stiffener') else []
                w = [P(yy, za), P(yy, zb_)] + up + [P(yy, zb_, db), P(yy, za, da)] + dn_; w = [p for i, p in enumerate(w) if np.abs(p - w[i - 1]).max() > 1e-9]; add(start_at_extra(w, up + dn_), [0, ny, 0], 'post_cheek')
            if k + 1 < len(segs) and abs(segs[k + 1][2] - db) > 1e-9:
                dn = segs[k + 1][2]; a, b = min(db, dn), max(db, dn); add([P(ya, zb_, a), P(yb, zb_, a), P(yb, zb_, b), P(ya, zb_, b)], [0, 0, -1.0 if db > dn else 1.0], 'stiffener_underside' if db > dn else 'stiffener_top')
    for zc, nz, part in ((zb, -1.0, 'foot_cap'), (zt, 1.0, 'head_cap')):
        F.append((np.array([[xa + ch, y0, zc], [xb - ch, y0, zc], [xb, yc0, zc], [xb, ya, zc], [xb, yb, zc], [xb, yc1, zc], [xb - ch, y1, zc], [xa + ch, y1, zc], [xa, yc1, zc], [xa, yb, zc], [xa, ya, zc], [xa, yc0, zc]]), np.array([0.0, 0.0, nz]), part, SHELL))
    return kept, F, (zb, zt, y0, y1), (lo, hi), (ya, yb)
def uv_dark(Ps, ya, yb): r0, r1 = SD['rows']; h = r1 - r0; return np.array([[p[2] / SD['periodCm'], 1.0 - (r0 + 0.5 + (p[1] - ya) / (yb - ya) * (h - 1)) / NPAGE] for p in Ps])        # strip D along the height, its rows across the web
def frame(RP, RN, RUV):
    e1 = RP[1] - RP[0]; e2 = RP[2] - RP[0]; d1 = RUV[1] - RUV[0]; d2 = RUV[2] - RUV[0]; det = d1[0] * d2[1] - d2[0] * d1[1]; det = det if abs(det) > 1e-20 else 1e-20
    Tt = (e1 * d2[1] - e2 * d1[1]) / det; Bt = (e2 * d1[0] - e1 * d2[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; Tc = Tc / np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sg = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); sg[sg == 0] = 1; return Tc, np.cross(RN, Tc) * sg[:, None]
KV = np.unique(B.VR.reshape(-1, 3), axis=0); welded = 0; ROWS = []; inside_worst = 0.0     # per triangle: raw P, N, UV, TAN, BIN, slot, element, part, source ordinal or -1
def keep(i, element): ROWS.append((B.R[i], B.N[i], B.UV[i], B.TAN[i], B.BIN[i], int(B.MAT[i]), element, 'kept end face / chamfer' if element.startswith('leg') else '', i))
for li, leg in enumerate(LEGS):
    kept, F, comp, (lo, hi), (ya, yb) = build_leg(leg); name = 'leg_west' if li == 0 else 'leg_east'
    for i in kept: keep(i, name)
    for poly, n, part, slot in F:
        inside_worst = max(inside_worst, float(np.maximum(lo - poly, poly - hi).max())); uvp = uv_dark(poly, ya, yb) if slot == DARK else uv_shell(poly, n, comp)
        for j in range(1, len(poly) - 1):
            Pt = poly[[0, j, j + 1]]; uv = uvp[[0, j, j + 1]].copy(); R = site2raw(Pt); nr = swapd(n)
            for k in range(3):
                d = np.abs(KV - R[k]).max(1); m = int(np.argmin(d))
                if d[m] < 1e-3: R[k] = KV[m]; welded += 1
            c = np.cross(R[1] - R[0], R[2] - R[0]); assert np.linalg.norm(c) > 1e-3, (part, Pt)
            if c @ nr < 0: R = R[[0, 2, 1]]; uv = uv[[0, 2, 1]]
            uv[:, 0] -= math.floor(uv[:, 0].min()); N3 = np.repeat(nr[None], 3, 0); T_, B_ = frame(R, N3, uv); ROWS.append((R, N3, uv, T_, B_, slot, name, part, -1))
rest = [i for i in range(len(B.TRI)) if i not in set(sum(LEGS, []))]; assert rest == list(range(56, 196)) and inside_worst < 1e-9
for i in rest: keep(i, 'rest of the gantry')
N = len(ROWS); RP = np.array([r[0] for r in ROWS]); RN = np.array([r[1] for r in ROWS]); RUV = np.array([r[2] for r in ROWS]); TAN = np.array([r[3] for r in ROWS]); BIN = np.array([r[4] for r in ROWS]); MAT = np.array([r[5] for r in ROWS], np.int32); SRCO = [r[8] for r in ROWS]
def exact(rows):
    """index table on the exact values, so every copied corner keeps its source numbers bit for bit"""
    tab = {}; out = []; ix = []
    for r_ in np.asarray(rows, float):
        key = r_.tobytes()
        if key not in tab: tab[key] = len(out); out.append(r_)
        ix.append(tab[key])
    return np.array(out, float), np.array(ix, np.int32)
VT, VI = exact(RP.reshape(-1, 3)); NTb, NIx = exact(RN.reshape(-1, 3)); UTb, UIx = exact(RUV.reshape(-1, 2)); PV = VI.reshape(-1, 3).copy(); assert np.array_equal(VT[PV], RP) and (np.einsum('ij,ij->i', np.cross(RP[:, 1] - RP[:, 0], RP[:, 2] - RP[:, 0]), RN.sum(1)) > 0).all()
def edges_of(tri_):
    seen = set(); out = []
    for f in range(len(tri_)):
        for j in range(3):
            e = (int(tri_[f, j]), int(tri_[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
edge_rule = bool(np.array_equal(np.sort(edges_of(B.TRI)), np.sort(B.EDG)))
new = {'version': B.doc['version'], 'top': [K.clone(nd) for nd in B.doc['top']], 'footId': B.doc['footId']}; g = geometry(new); put = lambda nd, t_, a_: nd.props.__setitem__(0, K.array(t_, np.asarray(a_).reshape(-1)))
pvi = PV.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', VT); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(PV)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', NTb); put(ln.one('NormalsIndex'), 'i', NIx); lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', UTb); put(lu.one('UVIndex'), 'i', UIx)
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN); put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.ones(N, np.int32))
FBXO = os.path.join(OUT, 'fbx', 'SM_W04_Mine_LoaderGantry.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
def runs(key):
    out = []; s = 0
    for i in range(1, N + 1):
        if i == N or key(i) != key(s): out.append((key(s), s, i - 1)); s = i
    return out
elem = [{'element': k[0], 'kind': 'new' if k[1] else 'copied from the source', 'firstTriangle': a, 'lastTriangle': b, 'triangles': b - a + 1, **({} if k[1] else {'sourceOrdinals': [SRCO[i] for i in range(a, b + 1)] if b - a < 12 else [SRCO[a], SRCO[b]]})} for k, a, b in runs(lambda i: (ROWS[i][6], SRCO[i] < 0))]
parts = {}
for r in ROWS:
    if r[8] < 0: d = parts.setdefault(r[7], {'slot': B.slots[r[5]], 'triangles': 0}); d['triangles'] += 1
cnt = lambda M_: {B.slots[s]: int((M_ == s).sum()) for s in range(len(B.slots))}; box_ = lambda V: [V.reshape(-1, 3).min(0).round(4).tolist(), V.reshape(-1, 3).max(0).round(4).tolist()]; nnew = sum(o < 0 for o in SRCO); keptlegs = [o for o in SRCO if 0 <= o < 56]
REP = {'task': 'MAIN618', 'name': 'SM_W04_Mine_LoaderGantry', 'candidate': {'fbx': 'fbx/SM_W04_Mine_LoaderGantry.fbx', 'sha256': sha(FBXO)}, 'source': {'fbx': rel(SRC), 'sha256': sha(SRC), 'triangles': int(len(B.TRI))}, 'template': 'the source FBX: every node kept, 11 geometry arrays replaced, names unchanged', 'parameters': PAR,
       'triangles': {'candidate': N, 'copied': N - nnew, 'copiedOutsideTheColumns': 140, 'copiedInTheColumns': len(keptlegs), 'removedFromTheColumns': 56 - len(keptlegs), 'new': nnew, 'net': N - len(B.TRI), 'bySlot': cnt(MAT), 'bySlotSource': cnt(B.MAT)}, 'slots': B.slots, 'elements': elem, 'newParts': parts,
       'scopeOfTheContract': {'columns': LEGS, 'keptInScope': keptlegs, 'replacedInScope': [o for o in sum(LEGS, []) if o not in set(keptlegs)]}, 'sourceOrdinalOfEachTriangle': SRCO, 'newCornersWeldedToSourceVertices': welded, 'newGeometryOutsideTheOldColumnBoxCm': inside_worst,
       'boundsRawCm': {'candidate': box_(RP), 'source': box_(B.R)}, 'boundsSiteCm': {'candidate': box_(raw2site(RP)), 'source': box_(B.S)},
       'layers': {'normals': 'copied corners as the source; new faces flat (as the source columns)', 'uv0': 'copied corners as the source; new: the MAIN563 rules on the installed page (m1_layout.json %s...): shell faces by the machine-shell rule, web faces on strip D' % sha(os.path.join(M563, 'source', 'm1_layout.json'))[:8], 'smoothing': 1,
                  'edgesArray': 'exporter rule; the same rule reproduces the source array as a set: %s' % edge_rule}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('G1_BUILD', REP['candidate']['sha256'][:12], 'tris', N, 'new', nnew, 'copied', N - nnew, 'net', N - len(B.TRI), REP['triangles']['bySlot'], 'parts', {k: v['triangles'] for k, v in parts.items()}, 'welded', welded, 'edge rule', edge_rule)
