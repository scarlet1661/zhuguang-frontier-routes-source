# ART-WORLD-08 candidate-wall-p0 (Claude, MAIN556): the 18 haven warehouse-side wall parts -> 18 candidate FBX, one per part, each built on the
# part's OWN record in its installed RuntimeWorld batch FBX (only that Model / Geometry / Material kept, Definitions counts rewritten), so node name,
# pivot (raw origin), Lcl Rotation (0, 0, 180), slot name and order are the originals. All 18 sources are axis-aligned boxes (checked).
# Geometry: walls / pocket sides / pocket cap stay boxes (UV only). Columns: 4 vertical edges chamfered; jambs and the lintel: the 2 hangar-side edges
# chamfered; protective panels and the warehouse header: front perimeter bevel. Every new vertex lies inside the original box (checked), so outer bounds,
# the door portal and the silhouette are unchanged. Faces are flat-shaded (per-face normals). UVMap = the MAIN556 trim page (h8_layout.json);
# SourceProjection (the installed detail projection) keeps the original per-axis box projection. Tangents / binormals follow each UV layer.
# Usage: python h8_build.py <out dir>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-08-haven-hangar-main556.json'); CT = jl(CON); LAY = jl(os.path.join(HERE, 'h8_layout.json')); N = LAY['page']
AX = np.diag([100.0, -100.0, 100.0]); SG = np.sign(np.diag(AX)); GEO = LAY['geometry']; ST = LAY['strips']
DOCS = {}
def node(part):
    f = part['sourceFbx']['path']; assert sha(f) == part['sourceFbx']['sha256'], f
    if f not in DOCS: DOCS[f] = K.read(f)
    doc = DOCS[f]; objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
    nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode(); ids = {K.value(o.props[0]): o for o in objs.kids}
    mid = [k for k, o in ids.items() if o.name == 'Model' and nm(o) == part['id']][0]; rel = [c for c in con.kids if mid in (K.value(c.props[1]), K.value(c.props[2]))]
    keep = {mid} | {K.value(c.props[1]) for c in rel}; return doc, ids, mid, rel, keep
# ---------------- geometry (world cm, faces as ordered point lists, convex solids) ----------------
def prism(lo, hi, axis, chamfer):
    """rectangle cross-section perpendicular to `axis`, corners (in cyclic (i, j) order) chamfered by chamfer[k] (cm), extruded along axis"""
    i, j = [(1, 2), (2, 0), (0, 1)][axis]; c = [(lo[i], lo[j]), (hi[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[j])]; poly = []
    for k in range(4):
        P = np.array(c[k]); a = np.array(c[k - 1]); b = np.array(c[(k + 1) % 4]); ch = chamfer[k]
        if ch > 0: poly += [P + ch * (a - P) / np.linalg.norm(a - P), P + ch * (b - P) / np.linalg.norm(b - P)]
        else: poly.append(P)
    def pt(q, s): v = np.zeros(3); v[i], v[j], v[axis] = q[0], q[1], s; return v
    faces = [[pt(poly[k], lo[axis]), pt(poly[(k + 1) % len(poly)], lo[axis]), pt(poly[(k + 1) % len(poly)], hi[axis]), pt(poly[k], hi[axis])] for k in range(len(poly))]
    faces += [[pt(q, hi[axis]) for q in poly], [pt(q, lo[axis]) for q in poly[::-1]]]; return faces
def front_bevel(lo, hi, b):
    """box whose -Y face is inset by b on its 4 edges and joined to the side faces at y0 + b"""
    x0, y0, z0 = lo; x1, y1, z1 = hi; yb = y0 + b
    F = [np.array(v) for v in ((x0 + b, y0, z0 + b), (x1 - b, y0, z0 + b), (x1 - b, y0, z1 - b), (x0 + b, y0, z1 - b))]; O = [np.array(v) for v in ((x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1))]
    Bk = [np.array(v) for v in ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))]
    faces = [F] + [[F[k], F[(k + 1) % 4], O[(k + 1) % 4], O[k]] for k in range(4)] + [[O[k], O[(k + 1) % 4], Bk[(k + 1) % 4], Bk[k]] for k in range(4)] + [Bk]; return faces
def orient(faces, centre):
    out = []
    for f in faces:
        P = np.array(f, float); n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) < 1e-9: n = np.cross(P[2] - P[0], P[3] - P[0])
        n /= np.linalg.norm(n)
        if n @ (P.mean(0) - centre) < 0: P = P[::-1]; n = -n
        out.append((P, n))
    return out
def build(part):
    lo, hi = np.array(part['boundsMin'], float), np.array(part['boundsMax'], float); r = part['role']; pid = part['id']
    if r == 'column': return prism(lo, hi, 2, [GEO['columnChamferCm']] * 4)
    if pid in ('wpart_00658', 'wpart_00664'): return prism(lo, hi, 2, [GEO['jambChamferCm'], GEO['jambChamferCm'], 0, 0])          # corners at y0 (hangar side)
    if pid == 'wpart_00670': return prism(lo, hi, 0, [GEO['lintelChamferCm'], 0, 0, GEO['lintelChamferCm']])                          # (y, z) section corners (y0,z0) (y1,z0) (y1,z1) (y0,z1): chamfer the y0 pair
    if r == 'protectivePanel': return front_bevel(lo, hi, GEO['panelBevelCm'])
    if pid == 'wpart_00673': return front_bevel(lo, hi, GEO['headerBevelCm'])
    return prism(lo, hi, 2, [0, 0, 0, 0])
# ---------------- UV0 rules (trim page) ----------------
def px(col, row): return np.array([col / N, 1.0 - row / N])
def swatch(name, P):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = P - P.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]
    return np.array([px(s + 0.02 * q[a[0]], r0 + 0.02 * q[a[1]]) for q in d])                                                              # tiny, non-degenerate patch
def strip_along(P, n, key, length_axis, lmin, zero_at_max=False):
    rows = ST[key]['rows']; h = rows[1] - rows[0]; L = ST[key]['lengthCm']; across = [k for k in range(3) if k != length_axis and abs(n[k]) < 0.5]
    ax = across[0] if across else [k for k in range(3) if k != length_axis][0]; a0, a1 = P[:, ax].min(), P[:, ax].max(); t = (P[:, ax] - a0) / max(a1 - a0, 1e-6)
    u = ((P[:, length_axis] - lmin) if not zero_at_max else (lmin - P[:, length_axis])) / L
    return np.array([[uu, 1.0 - (rows[0] + 0.5 + tt * (h - 1)) / N] for uu, tt in zip(u, t)])
def uv0(part, P, n, tag):
    r = part['role']; pid = part['id']; lo, hi = np.array(part['boundsMin']), np.array(part['boundsMax'])
    if r == 'wall':
        if tag == 'front':
            W = ST['W']; sh = W.get('uShiftCm', {}).get(pid, 0.0)                                   # 00355 (above the door) is shifted half a bay: no column back plate at x = 0
            return np.array([[(W['uOriginXCm'] + sh - q[0]) / W['periodCm'], 1.0 - (W['rows'][0] + (W['zTopCm'] - q[2]) / W['cmPerPxV']) / N] for q in P])
        return swatch('wallplain' if tag == 'side' else 'wallback', P)
    if r == 'protectivePanel':
        if tag == 'front':
            Pp = ST['P']; return np.array([[(hi[0] - q[0]) / 1700.0 * (1700.0 / (hi[0] - lo[0])), 1.0 - (Pp['rows'][0] + (Pp['zTopCm'] - q[2]) / Pp['cmPerPxV']) / N] for q in P])
        return swatch('paneback' if tag == 'back' else 'paneledge', P)
    if r == 'column':
        if tag == 'cap': return swatch('steel', P)
        return strip_along(P, n, 'E' if tag == 'chamfer' else 'S', 2, lo[2])
    if pid == 'wpart_00670':
        if tag == 'side': return swatch('steel', P)
        return strip_along(P, n, 'E' if tag == 'chamfer' else 'S', 0, hi[0], zero_at_max=True)
    if pid in ('wpart_00658', 'wpart_00664', 'wpart_00676', 'wpart_00679'):
        if tag == 'cap': return swatch('metal', P)
        return strip_along(P, n, 'E' if tag == 'chamfer' else 'F', 2, lo[2])
    if pid == 'wpart_00682':
        if tag == 'side': return swatch('metal', P)
        return strip_along(P, n, 'F', 0, hi[0], zero_at_max=True)
    if pid == 'wpart_00673':
        if tag == 'front':
            Kk = ST['K']; return np.array([[(Kk['cols'][0] + (hi[0] - q[0]) / Kk['widthCm'] * (Kk['cols'][1] - Kk['cols'][0] + 1)) / N, 1.0 - (Kk['rows'][0] + (Kk['zTopCm'] - q[2]) / Kk['cmPerPxV']) / N] for q in P])
        return swatch('wallback' if tag == 'back' else 'portalside', P)
    raise ValueError(pid)
def tag_of(n):
    if n[1] < -0.99: return 'front'
    if n[1] > 0.99: return 'back'
    if abs(n[0]) > 0.99: return 'side'
    if abs(n[2]) > 0.99: return 'cap'
    return 'chamfer'
# ---------------- FBX writing ----------------
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
def uniq(rows):
    tab, ix = {}, []
    for r_ in rows: k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
def tangent_frame(Pr, uv, nrm):
    e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; det = d1[0] * d2[1] - d2[0] * d1[1]
    if abs(det) < 1e-14: T = np.cross(nrm, [0, 0, 1.0]) if abs(nrm[2]) < .9 else np.cross(nrm, [1.0, 0, 0]); B = np.cross(nrm, T)
    else: T = (e1 * d2[1] - e2 * d1[1]) / det; B = (e2 * d1[0] - e1 * d2[0]) / det
    T = T - nrm * (T @ nrm); T /= np.linalg.norm(T); B = B - nrm * (B @ nrm) - T * (B @ T); B /= np.linalg.norm(B); return T, B
REP = {'schema': 'h8-build/1', 'contract': sha(CON), 'layout': sha(os.path.join(HERE, 'h8_layout.json')), 'parts': {}, 'render': {}}
render_tris, render_uv, render_own = [], [], []
for part in CT['main']['parts']:
    doc, ids, mid, rel, keep = node(part); pid = part['id']; o = np.array(part['origin']); lo, hi = np.array(part['boundsMin']), np.array(part['boundsMax'])
    g0 = [ids[k] for k in keep if ids[k].name == 'Geometry'][0]; V0 = K.value(g0.one('Vertices').props[0]).reshape(-1, 3); P0 = K.value(g0.one('PolygonVertexIndex').props[0]); c0 = np.where(P0 < 0, -P0 - 1, P0)
    sp0 = [L for L in g0.find('LayerElementUV') if K.value(L.one('Name').props[0]) == b'SourceProjection'][0]; SPc = K.value(sp0.one('UV').props[0]).reshape(-1, 2)[K.value(sp0.one('UVIndex').props[0])]
    T0 = c0.reshape(-1, 3); spmaps = []                                                                                                      # per-axis SourceProjection maps of the ORIGINAL faces
    for t in range(len(T0)):
        Pr = V0[T0[t]]; nr = np.cross(Pr[1] - Pr[0], Pr[2] - Pr[0]); nr /= np.linalg.norm(nr); M, *_ = np.linalg.lstsq(Pr, SPc[3 * t:3 * t + 3], rcond=None); spmaps.append((nr, M))
    faces = orient(build(part), (lo + hi) / 2)
    tris_raw, nrm_raw, uvA, uvB, tagsT, worldT = [], [], [], [], [], []
    for P, n in faces:
        tag = tag_of(n); U = uv0(part, P, n, tag); R_ = (P - o) @ np.linalg.inv(AX).T; nr = n * SG; nr /= np.linalg.norm(nr)
        M = max(spmaps, key=lambda s: s[0] @ nr)[1]; S2 = R_ @ M
        for k in range(1, len(P) - 1):
            ix = [0, k, k + 1]; tr = R_[ix]
            if np.cross(tr[1] - tr[0], tr[2] - tr[0]) @ nr < 0: ix = [0, k + 1, k]; tr = R_[ix]
            tris_raw.append(tr); nrm_raw.append(nr); uvA.append(U[ix]); uvB.append(S2[ix]); tagsT.append(tag); worldT.append(P[ix])
    TR = np.array(tris_raw); NR = np.array(nrm_raw); UA = np.array(uvA); UB = np.array(uvB); nT = len(TR)
    Wv = o + TR.reshape(-1, 3) @ AX.T; viol = float(max(0, (lo - Wv).max(), (Wv - hi).max()))
    Vt, vi = uniq(TR.reshape(-1, 3).round(9)); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1
    seen, edges = set(), []
    for f in range(nT):
        for i in range(3):
            a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); k = (min(a, b), max(a, b))
            if k not in seen: seen.add(k); edges.append(3 * f + i)
    Nt, ni = uniq(np.repeat(NR, 3, 0).round(9)); U0, u0i = uniq(UA.reshape(-1, 2)); U1, u1i = uniq(UB.reshape(-1, 2))
    TA, BA, TB, BB = [], [], [], []
    for f in range(nT):
        t, b = tangent_frame(TR[f], UA[f], NR[f]); TA += [t] * 3; BA += [b] * 3; t, b = tangent_frame(TR[f], UB[f], NR[f]); TB += [t] * 3; BB += [b] * 3
    new = {'version': doc['version'], 'top': [], 'footId': doc['footId']}
    for nd in doc['top']:
        if nd.name == 'Objects': c = K.clone(nd); c.kids = [K.clone(x) for x in nd.kids if K.value(x.props[0]) in keep]; new['top'].append(c)
        elif nd.name == 'Connections': c = K.clone(nd); c.kids = [K.clone(x) for x in rel]; new['top'].append(c)
        elif nd.name == 'Definitions':
            c = K.clone(nd)
            for ot in c.kids:
                if ot.name == 'ObjectType' and K.value(ot.props[0]) in (b'Geometry', b'Model', b'Material'): ot.one('Count').props[0] = K.scalar('I', 1)
                if ot.name == 'Count': ot.props[0] = K.scalar('I', 4)
            new['top'].append(c)
        else: new['top'].append(K.clone(nd))
    g = [x for x in [nd for nd in new['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    put(g.one('Vertices'), 'd', Vt); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', np.array(edges, np.int32))
    ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
    for L in g.find('LayerElementUV'):
        if K.value(L.one('Name').props[0]) == b'UVMap': put(L.one('UV'), 'd', U0); put(L.one('UVIndex'), 'i', u0i)
        else: put(L.one('UV'), 'd', U1); put(L.one('UVIndex'), 'i', u1i)
    for L in g.find('LayerElementTangent'): put(L.one('Tangents'), 'd', np.array(TA if K.value(L.one('Name').props[0]) == b'UVMap' else TB))
    for L in g.find('LayerElementBinormal'): put(L.one('Binormals'), 'd', np.array(BA if K.value(L.one('Name').props[0]) == b'UVMap' else BB))
    assert K.value(g.one('LayerElementMaterial').one('MappingInformationType').props[0]) == b'AllSame'
    batch = part['fbx'].replace('.fbx', ''); dst = os.path.join(OUT, 'fbx', '%s_%s.fbx' % (batch, pid)); out = K.write_bytes(new); open(dst, 'wb').write(out)
    R2 = K.read(dst); g2 = [x for x in [nd for nd in R2['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V2 = K.value(g2.one('Vertices').props[0]).reshape(-1, 3); Pv2 = K.value(g2.one('PolygonVertexIndex').props[0]); W2 = o + V2 @ AX.T
    bErr = float(max(np.abs(W2.min(0) - lo).max(), np.abs(W2.max(0) - hi).max()))
    mdl = [x for x in [nd for nd in R2['top'] if nd.name == 'Objects'][0].kids if x.name == 'Model'][0]; mat = [x for x in [nd for nd in R2['top'] if nd.name == 'Objects'][0].kids if x.name == 'Material'][0]
    REP['parts'][pid] = {'role': part['role'], 'fbx': 'fbx/%s_%s.fbx' % (batch, pid), 'sha256': hashlib.sha256(out).hexdigest(), 'sourceFbx': part['sourceFbx'], 'nativeAsset': part['nativeAsset'],
                         'trianglesBefore': part['triangles'], 'trianglesAfter': int((Pv2 < 0).sum()), 'faceTags': {t: tagsT.count(t) for t in sorted(set(tagsT))},
                         'insideOriginalBoxMaxViolationCm': round(viol, 6), 'outerBoundsErrCm': round(bErr, 5), 'node': K.value(mdl.props[1]).split(b'\x00')[0].decode(), 'slot': K.value(mat.props[1]).split(b'\x00')[0].decode(),
                         'uv0Range': [UA.reshape(-1, 2).min(0).round(4).tolist(), UA.reshape(-1, 2).max(0).round(4).tolist()]}
    render_tris.append(np.array(worldT)); render_uv.append(UA); render_own += [pid] * nT
REP['totals'] = {'trianglesBefore': sum(p['trianglesBefore'] for p in REP['parts'].values()), 'trianglesAfter': sum(p['trianglesAfter'] for p in REP['parts'].values())}
REP['totals']['netAdded'] = REP['totals']['trianglesAfter'] - REP['totals']['trianglesBefore']; assert REP['totals']['netAdded'] <= CT['main']['budget']['maxAddedTrianglesLOD0']
assert all(p['insideOriginalBoxMaxViolationCm'] < 1e-3 and p['outerBoundsErrCm'] < 1e-2 for p in REP['parts'].values())
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(render_tris), uv=np.concatenate(render_uv), owner=np.array(render_own))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['parts'].items(): print(k, v['role'], v['trianglesBefore'], '->', v['trianglesAfter'], v['faceTags'], 'viol', v['insideOriginalBoxMaxViolationCm'], 'bErr', v['outerBoundsErrCm'], v['uv0Range'])
print('TOTAL', REP['totals'])
