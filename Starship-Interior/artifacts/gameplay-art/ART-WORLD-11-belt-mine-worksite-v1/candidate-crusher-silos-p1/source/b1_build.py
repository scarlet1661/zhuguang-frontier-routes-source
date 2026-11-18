# ART-WORLD-11 candidate-crusher-silos-p1 (Claude, MAIN635 return item E631-05 under contract MAIN631): as P0 except the brace of each silo that
# faces the berth camera (the 315 deg one): it now runs round the cone, its head 35 deg to one side of the camera direction and its foot 15 deg to
# the other side on the front of the base, so from the berth it crosses the light cone as a slanted dark line down to the base. (P0 header:)
# ART-WORLD-11 candidate-crusher-silos-p0 (Claude, MAIN631, contract ART-WORLD-11-crusher-silo-main631.json): one independent display mesh of
# belt_mine/002 (SM_W04_Mine_Crusher, source f7a2a120 = candidate-connections-p1) with the lower part of both buffer silos rebuilt inside their
# original envelope (12-sided barrel, radius 6.5 m, site z 3 .. 27 m):
#   barrel   the 24 side triangles are cut at site z 12.8 m; the part above keeps its planes, columns, UV0 and radial normals (the bottom ring
#            vertices of the old barrel are moved up to become that cut ring, so no vertex is left unused); the top cap and the roof are untouched
#   cone     12.8 m -> 5.0 m, radius 6.5 -> 2.6 m (half-angle 26.6 deg), slot 0 with the barrel's own strip (u per column, v by height)
#   outlet   radius 2.6 m, 5.0 -> 3.0 m, slot 1 (dark strip of the base); its bottom cap sits 0.2 m inside the base (top at 3.2 m), as the old barrel did
#   braces   four 1.0 m square struts, slot 1, from under the barrel ring (r 5.6 m at z 12.6 m, at 45 / 135 / 225 / 315 deg) down to the base
#            corners (r 4.6 m, i.e. 3.25 m off both axes, foot centre at z 3.06 m so the tilted section stays at or above the old envelope floor (3.0 m),
#            0.14 m inside the base)
# Everything else: every array entry copied bit for bit. Same model, geometry and material nodes, same pivot. Raw = UE local (y, x, z) cm;
# site = (raw.y, raw.x + 11700, raw.z - 205) cm.
# Usage: python b1_build.py <out dir>
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0]); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-crusher-silo-main631.json'); CON = jl(CONP); SRC = os.path.join(GAME, *CON['source'].split('/')); assert sha(SRC) == CON['sha256']
PAR = {'cutZ': 12.8, 'outletTopZ': 5.0, 'outletBottomZ': 3.0, 'barrelRadius': 6.5, 'outletRadius': 2.6, 'brace': {'width': 1.0, 'topR': 5.6, 'topZ': 12.6, 'bottomOffset': 3.25, 'bottomZ': 3.06, 'anglesDeg': [45, 135, 225, 315]},
       'frontBrace': {'replaces': 315, 'cameraEyeSiteM': [109.82372, -109.82372, 39.4383], 'perSilo': {'-21': {'headAzFromCameraDeg': 20.0, 'footAzDeg': -45.0, 'footR': 4.8}, '21': {'headAzFromCameraDeg': 30.0, 'footAzDeg': -45.0, 'footR': 4.8}}, 'chosenBy': 'b3/b4 scene search (berth camera, engineering scene): longest stretch of the brace seen in front of the cone, outside share >= 0.6; a 4.8 m foot fits the 8 x 8 base only at its corners. For +21 the search best on the lit part of the shipped capture (head -60, foot -135) lands beside the unchanged 225-degree brace and was rejected on the frame', 'omit': False},
       'uvStripS': {'vAtZ3': 0.5, 'vPerMetre': 0.46875 / 24.0}, 'uvStripD': {'u0': 0.75, 'uPerMetre': 1.0 / 16.0, 'v0': 0.3669, 'vPerMetre': -0.0302 / 5.19}}
doc = K.read(SRC); new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in [n for n in new['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
VR = ar(g.one('Vertices')).reshape(-1, 3).copy(); PV = ar(g.one('PolygonVertexIndex')).copy(); PV[2::3] = -PV[2::3] - 1; T0 = PV.reshape(-1, 3).copy(); NF0, NV0 = len(T0), len(VR)
ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV'); NT = [tuple(x) for x in ar(ln.one('Normals')).reshape(-1, 3)]; NI0 = ar(ln.one('NormalsIndex')).reshape(-1, 3).copy(); UT = [tuple(x) for x in ar(lu.one('UV')).reshape(-1, 2)]; UI0 = ar(lu.one('UVIndex')).reshape(-1, 3).copy()
TAN0 = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3).copy(); BIN0 = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3).copy(); MAT0 = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))).copy(); SMO0 = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))).copy()
site = lambda r: np.c_[r[:, 1] / 100.0, r[:, 0] / 100.0 + 117.0, r[:, 2] / 100.0 - 2.05]; raw = lambda s: np.array([(s[1] - 117.0) * 100.0, s[0] * 100.0, (s[2] + 2.05) * 100.0]); rawd = lambda d: np.array([d[1], d[0], d[2]])
S = site(VR); CN0 = ar(ln.one('Normals')).reshape(-1, 3)[NI0]
# ---------------------------------------------------------------- find each barrel (12-gon prism) and its parts
REP = {'task': 'MAIN631', 'source': {'path': rel(SRC), 'sha256': sha(SRC), 'triangles': NF0, 'vertices': NV0}, 'parameters': PAR, 'silos': []}
TRI = [tuple(int(v) for v in t) for t in T0]; MAT = list(MAT0); SMO = list(SMO0); VS = [tuple(p) for p in S]; NI = [list(x) for x in NI0]; UI = [list(x) for x in UI0]; TAN = list(TAN0); BIN = list(BIN0)
NEWF = []                                                                    # (ordinal, slot, corner normals (site), corner uvs)
def add_vertex(p): VS.append(tuple(p)); return len(VS) - 1
for cx in (-21.0, 21.0):
    c = np.array([cx, 112.0]); fs = [f for f in range(NF0) if (np.linalg.norm(S[T0[f]][:, :2] - c, axis=1) <= 6.51).all() and (S[T0[f]][:, 2] >= 2.99).all() and (S[T0[f]][:, 2] <= 27.01).all() and MAT0[f] == 0]
    assert len(fs) == 48, (cx, len(fs))
    side = [f for f in fs if np.ptp(S[T0[f]][:, 2]) > 20]; bottom = [f for f in fs if (np.abs(S[T0[f]][:, 2] - 3.0) < 1e-6).all()]; topc = [f for f in fs if (np.abs(S[T0[f]][:, 2] - 27.0) < 1e-6).all()]
    assert len(side) == 24 and len(bottom) == 12 and len(topc) == 12
    ring_b = sorted({int(v) for f in side for v in T0[f] if abs(S[v][2] - 3.0) < 1e-6}, key=lambda v: math.atan2(S[v][1] - c[1], S[v][0] - c[0])); ring_t = {int(v) for f in side for v in T0[f] if abs(S[v][2] - 27.0) < 1e-6}
    cen_b = [int(v) for f in bottom for v in T0[f] if np.linalg.norm(S[v][:2] - c) < 1e-6]; assert len(set(cen_b)) == 1 and len(ring_b) == 12; cen_b = cen_b[0]
    ang = lambda v: math.degrees(math.atan2(S[v][1] - c[1], S[v][0] - c[0]))
    # uv per (side face, corner) and normals, to reuse column-wise; winding of the side faces as stored
    col = {}                                                                 # bottom ring vertex -> its top partner (same column)
    for v in ring_b:
        tops = [t for t in ring_t if np.linalg.norm(S[t][:2] - S[v][:2]) < 1e-6]; assert len(tops) == 1; col[v] = tops[0]
    # orientation reference: a stored side triangle (a, b, c); outward = radial
    f0 = side[0]; P = S[T0[f0]]; n0 = np.cross(P[1] - P[0], P[2] - P[0]); outward_sign = np.sign(n0[:2] @ (P.mean(0)[:2] - c))       # +1: stored winding gives outward with right-hand rule in site axes
    def oriented(t, out_dir):
        P_ = np.array([VS[k] for k in t]); n = np.cross(P_[1] - P_[0], P_[2] - P_[0]); return t if np.sign(n @ out_dir) == outward_sign else (t[0], t[2], t[1])
    # strip S of this barrel: u per bottom ring vertex as used by the side faces (a column can carry two u values at the seam; key by face)
    def side_uv(f, v): q = list(T0[f]).index(v); return UT[UI0[f][q]]
    zc = PAR['cutZ']; vS = lambda z: PAR['uvStripS']['vAtZ3'] + (z - 3.0) * PAR['uvStripS']['vPerMetre']
    # move the old bottom ring up to the cut (exact interpolation of the column), centre to the outlet bottom
    for v in ring_b: t = col[v]; a = (zc - 3.0) / 24.0; VS[v] = tuple(np.array(VS[v]) * (1 - a) + np.array(VS[t]) * a)
    VS[cen_b] = (cx, 112.0, PAR['outletBottomZ'])
    r_cone = PAR['outletRadius']; ringC = {}; ringO = {}
    for v in ring_b:
        th = math.atan2(S[v][1] - c[1], S[v][0] - c[0]); ringC[v] = add_vertex((cx + r_cone * math.cos(th), 112.0 + r_cone * math.sin(th), PAR['outletTopZ'])); ringO[v] = add_vertex((cx + r_cone * math.cos(th), 112.0 + r_cone * math.sin(th), PAR['outletBottomZ']))
    # side faces: the same triangles, now spanning cut -> 27; UV of the moved corners = the column's u, v at the cut
    upper = []
    for f in side:
        uvs = [list(UT[UI0[f][q]]) for q in range(3)]
        for q, v in enumerate(T0[f]):
            if int(v) in col: uvs[q][1] = vS(zc)
        NEWF.append((f, 0, [tuple(CN0[f][q][[1, 0, 2]]) for q in range(3)], uvs)); upper.append(f)
    # cone, outlet, bottom cap: one quad per column pair, columns in angle order; u taken from the side face that uses that column pair
    cone_n = math.atan2(PAR['barrelRadius'] - r_cone, zc - PAR['outletTopZ'])          # tilt of the cone normal below horizontal
    pairs = []
    for f in side:
        bs = [int(v) for v in T0[f] if int(v) in col]
        if len(bs) == 2: pairs.append((f, bs))
    for f, (a, b) in pairs:
        ua, ub = side_uv(f, a)[0], side_uv(f, b)[0]; tha, thb = math.atan2(S[a][1] - c[1], S[a][0] - c[0]), math.atan2(S[b][1] - c[1], S[b][0] - c[0]); mid = (np.array([math.cos(tha), math.sin(tha)]) + np.array([math.cos(thb), math.sin(thb)])); mid = mid / np.linalg.norm(mid)
        nr = lambda th: (math.cos(th) * math.cos(cone_n), math.sin(th) * math.cos(cone_n), -math.sin(cone_n)); nrad = lambda th: (math.cos(th), math.sin(th), 0.0)
        out3 = np.array([mid[0], mid[1], -0.4])
        for tri, uv, nn in (((a, b, ringC[b]), [(ua, vS(zc)), (ub, vS(zc)), (ub, vS(PAR['outletTopZ']))], [nr(tha), nr(thb), nr(thb)]),
                            ((a, ringC[b], ringC[a]), [(ua, vS(zc)), (ub, vS(PAR['outletTopZ'])), (ua, vS(PAR['outletTopZ']))], [nr(tha), nr(thb), nr(tha)])):
            t = oriented(tri, out3); m = {tri[k]: (uv[k], nn[k]) for k in range(3)}; NEWF.append((None, 0, [m[k][1] for k in t], [m[k][0] for k in t], t))
        D = PAR['uvStripD']; arc = lambda th: (th % (2 * math.pi)) * r_cone
        ua2, ub2 = D['u0'] + arc(tha) * D['uPerMetre'], D['u0'] + arc(thb) * D['uPerMetre']
        if abs(ub2 - ua2) > 0.5: ub2 = ua2 + (2 * math.pi / 12) * r_cone * D['uPerMetre'] * np.sign(ub2 - ua2) * -1
        vt, vb = D['v0'], D['v0'] + (PAR['outletTopZ'] - PAR['outletBottomZ']) * D['vPerMetre']
        out2 = np.array([mid[0], mid[1], 0.0])
        for tri, uv, nn in (((ringC[a], ringC[b], ringO[b]), [(ua2, vt), (ub2, vt), (ub2, vb)], [nrad(tha), nrad(thb), nrad(thb)]), ((ringC[a], ringO[b], ringO[a]), [(ua2, vt), (ub2, vb), (ua2, vb)], [nrad(tha), nrad(thb), nrad(tha)])):
            t = oriented(tri, out2); m = {tri[k]: (uv[k], nn[k]) for k in range(3)}; NEWF.append((None, 1, [m[k][1] for k in t], [m[k][0] for k in t], t))
        tri = (cen_b, ringO[a], ringO[b]); uvm = lambda v: (D['u0'] + (VS[v][0] - cx + 2.6) * D['uPerMetre'], D['v0'] + (VS[v][1] - 112.0) * D['vPerMetre'] * 0.5)
        t = oriented(tri, np.array([0, 0, -1.0])); NEWF.append((None, 1, [(0.0, 0.0, -1.0)] * 3, [uvm(k) for k in t], t))
    # the 12 old bottom-cap triangles become 12 of the new ones (ordinals reused); braces appended
    B = PAR['brace']; hw = B['width'] / 2
    for k, adeg in enumerate(B['anglesDeg']):
        th = math.radians(adeg); top = np.array([cx + B['topR'] * math.cos(th), 112.0 + B['topR'] * math.sin(th), B['topZ']]); bot = np.array([cx + B['bottomOffset'] * np.sign(math.cos(th)), 112.0 + B['bottomOffset'] * np.sign(math.sin(th)), B['bottomZ']])
        FB = PAR['frontBrace']
        if adeg == FB['replaces']:
            phi = math.atan2(FB['cameraEyeSiteM'][1] - 112.0, FB['cameraEyeSiteM'][0] - cx); PS = FB['perSilo']['%d' % round(cx)]; th_h = phi + math.radians(PS['headAzFromCameraDeg']); th_f = math.radians(PS['footAzDeg'])
            top = np.array([cx + B['topR'] * math.cos(th_h), 112.0 + B['topR'] * math.sin(th_h), B['topZ']]); bot = np.array([cx + PS['footR'] * math.cos(th_f), 112.0 + PS['footR'] * math.sin(th_f), B['bottomZ']])
            REP.setdefault('frontBraces', []).append({'silo': cx, 'cameraAzimuthDeg': round(math.degrees(phi), 2), 'headSiteM': top.round(3).tolist(), 'footSiteM': bot.round(3).tolist()})
        ax = top - bot; L = np.linalg.norm(ax); ax = ax / L; e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        if adeg == FB['replaces'] and FB.get('omit'): continue                # (search builds only)
        if adeg == FB['replaces']:                                         # front brace: its two ends cut level (foot at bottomZ, head at topZ) so no corner dips below the envelope floor
            lvl = lambda c0, z: c0 + ax * ((z - c0[2]) / ax[2])
            vb = [add_vertex(lvl(bot + hw * (a_ * e1 + b_ * e2), B['bottomZ'])) for a_, b_ in corners]; vt_ = [add_vertex(lvl(top + hw * (a_ * e1 + b_ * e2), B['topZ'])) for a_, b_ in corners]
        else:
            vb = [add_vertex(bot + hw * (a_ * e1 + b_ * e2)) for a_, b_ in corners]; vt_ = [add_vertex(top + hw * (a_ * e1 + b_ * e2)) for a_, b_ in corners]
        D = PAR['uvStripD']
        for i in range(4):
            j = (i + 1) % 4; nside = np.array(corners[i]) + np.array(corners[j]); nrm = nside[0] * e1 + nside[1] * e2; nrm /= np.linalg.norm(nrm)
            quad = [(vb[i], vb[j], vt_[j]), (vb[i], vt_[j], vt_[i])]; uvq = {vb[i]: (D['u0'], D['v0']), vb[j]: (D['u0'], D['v0'] + B['width'] * D['vPerMetre']), vt_[j]: (D['u0'] + L * D['uPerMetre'], D['v0'] + B['width'] * D['vPerMetre']), vt_[i]: (D['u0'] + L * D['uPerMetre'], D['v0'])}
            for tri in quad: t = oriented(tri, nrm); NEWF.append((None, 1, [tuple(nrm)] * 3, [uvq[x] for x in t], t))
        for ring, nrm in ((vb, -ax if adeg != FB['replaces'] else np.array([0, 0, -1.0])), (vt_, ax if adeg != FB['replaces'] else np.array([0, 0, 1.0]))):
            for tri in ((ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])):
                t = oriented(tri, nrm); NEWF.append((None, 1, [tuple(nrm)] * 3, [(D['u0'] + 0.01 * i_, D['v0']) for i_ in range(3)], t))
    REP['silos'].append({'centreSiteM': [cx, 112.0], 'sideTriangles': side, 'bottomCapTriangles': bottom, 'topCapTriangles (unchanged)': topc, 'movedVerticesBottomRingToCut': ring_b, 'movedCentreToOutletBottom': cen_b})
    REP['silos'][-1]['_bottom'] = bottom
# ---------------------------------------------------------------- assemble: side faces keep their ordinals (moved corners), bottom caps' ordinals reused, rest appended
reuse = [o for s in REP['silos'] for o in s.pop('_bottom')]; app = NF0; newT = []; slots = []; cns = []; uvs = []; ords = []
for e in NEWF:
    if e[0] is not None:
        ords.append(e[0]); newT.append(tuple(int(v) for v in T0[e[0]])); slots.append(e[1]); cns.append(e[2]); uvs.append(e[3])
    else:
        o = reuse.pop(0) if reuse else None
        if o is None: o = app; app += 1
        ords.append(o); newT.append(tuple(int(v) for v in e[4])); slots.append(e[1]); cns.append(e[2]); uvs.append(e[3])
assert not reuse
NF = max(app, NF0); TRI = TRI + [None] * (NF - NF0); MAT = MAT + [0] * (NF - NF0); SMO = SMO + [1] * (NF - NF0); NI = NI + [[0, 0, 0]] * (NF - NF0); UI = UI + [[0, 0, 0]] * (NF - NF0); TAN = TAN + [np.zeros((3, 3))] * (NF - NF0); BIN = BIN + [np.zeros((3, 3))] * (NF - NF0)
ntab = {k: i for i, k in enumerate(NT)}; utab = {k: i for i, k in enumerate(UT)}
def nidx(n):
    k = tuple(np.round(rawd(np.array(n) / np.linalg.norm(n)), 9) + 0.0)
    if k not in ntab: ntab[k] = len(NT); NT.append(k)
    return ntab[k]
def uidx(u):
    k = tuple(np.round(np.array(u, float), 9) + 0.0)
    if k not in utab: utab[k] = len(UT); UT.append(k)
    return utab[k]
VRN = np.array([raw(np.array(p)) for p in VS]); keepv = [v for v in range(NV0) if np.allclose(VS[v], S[v], atol=0, rtol=0)]; VRN[keepv] = VR[keepv]
for o, t, s, cn, uv in zip(ords, newT, slots, cns, uvs):
    TRI[o] = t; MAT[o] = s; SMO[o] = 1; NI[o] = [nidx(n) for n in cn]; UI[o] = [uidx(u) for u in uv]
    RP = VRN[list(t)]; RN = np.array([NT[i] for i in NI[o]]); RUV = np.array([UT[i] for i in UI[o]]); e1_, e2_ = RP[1] - RP[0], RP[2] - RP[0]; d1, d2 = RUV[1] - RUV[0], RUV[2] - RUV[0]; det = d1[0] * d2[1] - d2[0] * d1[1]; det = det if abs(det) > 1e-20 else 1e-20
    Tt = (e1_ * d2[1] - e2_ * d1[1]) / det; Bt = (e2_ * d1[0] - e1_ * d2[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; Tc = Tc / np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20); s_ = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); s_[s_ == 0] = 1; TAN[o] = Tc; BIN[o] = np.cross(RN, Tc) * s_[:, None]
TRI = np.array(TRI, np.int64)
def edges_of(tri):
    seen = set(); out = []
    for f in range(len(tri)):
        for j in range(3):
            e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
assert set(edges_of(T0).tolist()) == set(ar(g.one('Edges')).tolist())
put = lambda nd, t_, a: nd.props.__setitem__(0, K.array(t_, np.asarray(a).reshape(-1)))
pvi = TRI.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', VRN); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(TRI)); put(ln.one('Normals'), 'd', np.array(NT)); put(ln.one('NormalsIndex'), 'i', np.array(NI, np.int32))
put(lu.one('UV'), 'd', np.array(UT)); put(lu.one('UVIndex'), 'i', np.array(UI, np.int32)); put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TAN)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BIN))
put(g.one('LayerElementMaterial').one('Materials'), 'i', np.array(MAT, np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.array(SMO, np.int32))
FBXO = os.path.join(OUT, 'fbx', 'SM_W04_Mine_Crusher.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
changed = sorted(set(ords)); moved = [v for v in range(NV0) if v not in keepv]
REP.update({'candidate': {'fbx': 'fbx/SM_W04_Mine_Crusher.fbx', 'sha256': sha(FBXO), 'triangles': int(NF), 'vertices': int(len(VS))}, 'changedTriangles': {'count': len(changed), 'reusedOrdinals': [o for o in changed if o < NF0], 'appended': [NF0, NF - 1]},
            'movedVertices': moved, 'newVertices': [NV0, len(VS) - 1], 'bySlot': {'0': int(sum(1 for s in slots if s == 0)), '1': int(sum(1 for s in slots if s == 1))}})
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('B1_BUILD', REP['candidate']['sha256'][:12], 'tris', NF, 'verts', len(VS), 'changed', len(changed), 'moved', len(moved), 'slots', REP['bySlot'])
