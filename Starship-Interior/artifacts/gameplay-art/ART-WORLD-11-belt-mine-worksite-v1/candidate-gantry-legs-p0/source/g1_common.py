# ART-WORLD-11 candidate-gantry-legs-p0 (Claude, MAIN618, contract ART-WORLD-11-loader-gantry-main618.json): shared paths, source reader, frames,
# and the UV0 rules of the MAIN563 worksite page for machine shells (taken from candidate-main-p0/source/m1_build.py and m1_layout.json).
# Frames of the loader gantry (row belt_mine/000)
#   raw   FBX vertex table, cm
#   UE    asset-local cm:  UE = (raw.y, raw.x, raw.z)
#   site  belt_mine:  site cm = UE + (0, 7500, -205) (identity axes), site metres = site cm / 100. The UE -> raw swap mirrors, so new faces are
#         wound in RAW against their raw normal, as the source mesh is.
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1'); W13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1'); W02 = os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); M563 = os.path.join(W11, 'candidate-main-p0')
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); gp = lambda rel: os.path.join(GAME, *rel.replace('\\', '/').split('/')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-loader-gantry-main618.json'); CON = jl(CONP); SRCS = {os.path.basename(s['path']): s for s in CON['sources']}
for s_ in CON['sources']: assert sha(gp(s_['path'])) == s_['sha256'], s_['path']
SRC = gp(SRCS['SM_W04_Mine_LoaderGantry.fbx']['path']); SCOPE = jl(gp(SRCS['scope.json']['path'])); LEGS = [list(l) for l in CON['scope']]; assert LEGS == SCOPE['legTriangles'] == [list(range(0, 28)), list(range(28, 56))] and SCOPE['sha256'] == sha(SRC)
ASMP = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'); ASM = jl(ASMP); ROW = [r for r in ASM['pieces'] if r['id'] == CON['site']][0]; assert ROW['xAxisUe'] == [1.0, 0.0, 0.0] and ROW['yAxisUe'] == [0.0, 1.0, 0.0] and ROW['scale'] == 1.0; LOC = np.array(ROW['locationUeCm'], float)
raw2site = lambda r: np.asarray(r, float)[..., [1, 0, 2]] + LOC                          # site cm
site2raw = lambda p: (np.asarray(p, float) - LOC)[..., [1, 0, 2]]
swapd = lambda d: np.asarray(d, float)[..., [1, 0, 2]]                                    # directions: site <-> raw
DECK_TOP_CM = -205.0
ar = lambda nd: K.value(nd.props[0])
def geometry(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
class Mesh:
    """one triangle mesh of an FBX written by the worksite builder (or by g1_build): raw tables and per-corner layers"""
    def __init__(self, path):
        self.path = path; self.doc = K.read(path); g = self.g = geometry(self.doc); self.VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; self.TRI = P.reshape(-1, 3)
        ln = g.one('LayerElementNormal'); self.NT = ar(ln.one('Normals')).reshape(-1, 3); self.NI = ar(ln.one('NormalsIndex')).reshape(-1, 3); lu = g.one('LayerElementUV'); self.UT = ar(lu.one('UV')).reshape(-1, 2); self.UI = ar(lu.one('UVIndex')).reshape(-1, 3)
        self.TAN = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); self.BIN = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3); self.MAT = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); self.SMO = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))); self.EDG = np.asarray(ar(g.one('Edges')))
        self.R = self.VR[self.TRI]; self.N = self.NT[self.NI]; self.UV = self.UT[self.UI]; self.S = raw2site(self.R)        # per corner: raw position, normal, UV0, site cm
        objs = [n for n in self.doc['top'] if n.name == 'Objects'][0].kids; self.slots = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Material']; self.model = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Model'][0]
# ---------------------------------------------------------------- UV0 of machine shells on the MAIN563 page (site cm)
LAY = jl(os.path.join(M563, 'source', 'm1_layout.json')); NPAGE = LAY['page']; ST = LAY['strips']
def _px(col, row): return np.array([col / NPAGE, 1.0 - row / NPAGE])
def uv_side(Ps, n, z0, z1):
    """strip S: u along the horizontal tangent with a 40 m period, v from the bottom of the component (taller faces scaled to fit)"""
    t = np.array([-n[1], n[0], 0.0]); t = t / max(np.linalg.norm(t), 1e-9); S = ST['S']; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], z1 - z0) / h
    return np.array([[(p @ t) / S['periodCm'], 1.0 - (S['rows'][1] + 1 - (p[2] - z0) / cpx) / NPAGE] for p in Ps])
def uv_up(Ps, y0, y1):
    S = ST['U']; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], y1 - y0) / h; return np.array([[p[0] / S['periodCm'], 1.0 - (S['rows'][0] + (p[1] - y0) / cpx) / NPAGE] for p in Ps])
def uv_swatch(name, Ploc):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = Ploc - Ploc.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]; return np.array([_px(s + 0.002 * q[a[0]], r0 + 0.002 * q[a[1]]) for q in d])
def uv_shell(Ps, n, comp):
    """the MAIN563 rule for a face of a machine shell: sides on strip S, up-facing on strip U, down-facing on the plain swatch. Ps = site cm, comp = (z0, z1, y0, y1) of the component"""
    z0, z1, y0, y1 = comp; return uv_side(Ps, n, z0, z1) if abs(n[2]) < 0.7 else uv_up(Ps, y0, y1) if n[2] > 0.7 else uv_swatch('shellplain', Ps - LOC)
def read_tris(path):
    """triangles (n, 3, 3) in UE asset metres, slot per triangle, [(material name, diffuse colour)], UV0 per corner or None; polygons are fan-triangulated"""
    d = K.read(path); objs = [n for n in d['top'] if n.name == 'Objects'][0].kids; g = [x for x in objs if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T = []; pol = []; CI = []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); pol.append(k); CI.append([s, j, j + 1])
    lm = g.one('LayerElementMaterial'); M = np.asarray(ar(lm.one('Materials'))) if lm is not None else np.zeros(1, int); M = M[np.array(pol)] if len(M) == len(ends) else np.zeros(len(T), int); mats = []; lu = g.one('LayerElementUV'); UV = None
    if lu is not None and K.value(lu.one('MappingInformationType').props[0]) == b'ByPolygonVertex': UT = ar(lu.one('UV')).reshape(-1, 2); UI = np.asarray(ar(lu.one('UVIndex'))); UV = UT[UI][np.array(CI)]
    for n in [x for x in objs if x.name == 'Material']:
        col = (0.5, 0.5, 0.5)
        for pr in n.one('Properties70').kids:
            if K.value(pr.props[0]) == b'DiffuseColor': col = tuple(float(K.value(x)) for x in pr.props[4:7])
        mats.append((K.value(n.props[1]).split(b'\x00')[0].decode(), col))
    return V[np.array(T)][:, :, [1, 0, 2]] / 100.0, M, mats or [('none', (0.5, 0.5, 0.5))], UV
def place(row, T): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return (T.reshape(-1, 3) @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm']) / 100.0).reshape(-1, 3, 3)
def cameras():
    """the two contract poses: berth-wide (OreBin611/scope.json camera) and approach-near (Scarp610/scope.json cameras[0]); eyes in site metres, basis in site axes"""
    o6 = jl(os.path.join(EV, 'OreBin611', 'scope.json'))['camera']; s6 = jl(os.path.join(EV, 'Scarp610', 'scope.json'))['cameras'][0]; b = np.array(s6['basis']); P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()])
    assert np.abs(P3(SCOPE['views']['berth-wide']['camera']) - np.array(o6['siteEyeCm'])).max() < 0.01 and np.abs(P3(SCOPE['views']['approach-near']['camera']) - np.array(s6['eyeCm'])).max() < 0.01
    return {'berth-wide': {'eye': np.array(o6['siteEyeCm']) / 100.0, 'fw': np.array(o6['siteForward']), 'rt': np.array(o6['siteRight']), 'up': np.array(o6['siteUp']), 'fov': float(o6['horizontalFov'])},
            'approach-near': {'eye': np.array(s6['eyeCm']) / 100.0, 'fw': b[0], 'rt': b[1], 'up': b[2], 'fov': float(s6['horizontalFov'])}}
def project(cam, P, w=1280, h=720):
    d = np.asarray(P) - cam['eye']; z = d @ cam['fw']; f = (w / 2) / math.tan(math.radians(cam['fov'] / 2)); return np.stack([w / 2 + f * (d @ cam['rt']) / z, h / 2 - f * (d @ cam['up']) / z], -1), z
if __name__ == '__main__':                                      # regression: the rule reproduces the stored UV0 of the 56 source leg triangles
    B = Mesh(SRC); worst = 0.0
    for leg in LEGS:
        S = B.S[leg]; comp = (S[..., 2].min(), S[..., 2].max(), S[..., 1].min(), S[..., 1].max())
        for i in leg:
            n = swapd(B.N[i][0]); uv = uv_shell(B.S[i], n, comp); uv[:, 0] -= math.floor(uv[:, 0].min()); worst = max(worst, float(np.abs(uv - B.UV[i]).max()))
    print('slots', B.slots, 'model', B.model, 'tris', len(B.TRI), 'UV rule against the stored leg UV0: worst difference', worst); cams = cameras()
    for k, c in cams.items(): px, z = project(c, B.S[sum(LEGS, [])].reshape(-1, 3) / 100.0); print(k, 'legs px box', px.min(0).round(0), px.max(0).round(0), 'distance', round(float(z.min())), round(float(z.max())))
    rest = np.array([i for i in range(len(B.TRI)) if i >= 56]); low = rest[B.S[rest][..., 2].max(1) < 0]; par = {}
    def find(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i in low:
        ks = [tuple(np.round(B.S[i][k], 2)) for k in range(3)]
        for k in ks[1:]: par[find(ks[0])] = find(k)
    comp = {}
    for i in low: comp.setdefault(find(tuple(np.round(B.S[i][0], 2))), []).append(int(i))
    for ii in comp.values(): Q = B.S[ii].reshape(-1, 3) / 100.0; print('  low piece tris %2d ordinals %d..%d slot %s box %s %s' % (len(ii), min(ii), max(ii), B.slots[B.MAT[ii[0]]], Q.min(0).round(3), Q.max(0).round(3)))
