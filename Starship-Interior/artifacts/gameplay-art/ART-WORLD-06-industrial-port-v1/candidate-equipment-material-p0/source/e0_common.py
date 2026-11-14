# ART-WORLD-06 candidate-equipment-material-p0 (Claude, MAIN503): shared reader. Geometry = frozen props-p0 SM_W06_Prop_PartsRack /
# SM_W06_Prop_PowerCabinet LOD0-2 (installed as /Game/Industrial495/Props/*, rows industrial_exchange/interior/p03, p04). Appearance = flat patches of
# the frozen MAIN495 industrial atlas T_W06_Industrial (the same three patches the MAIN497 counter uses). FBX: piece-local UE = (raw.y, raw.x, raw.z);
# each LOD file has two UV layers (UV0 4 m box, UV1 metres for M_Industrial) with their own tangent / binormal layers - only the UV0 set changes.
import os, json, hashlib, math
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
PR = os.path.join(W6, 'props-p0'); PR_SUMS = '0d005c07'
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-06-equipment-main503.json'); CONTRACT_SHA = '3cf083b9e0a1c3c2f5ac03b30d344d2e5698820252b40bdf49e54bef13bfa743'
CON = None
def contract():
    global CON
    if CON is None: assert sha(CONTRACT) == CONTRACT_SHA, 'contract changed: read it again'; CON = jl(CONTRACT)
    return CON
IND = os.path.join(W6, 'candidate-exterior-p0'); IND_SUMS = '3a2bfdb93fd7f951d4165011687bebc7117332febedcbfcc67c3319934f4dcef'; ATLAS = {k: os.path.join(IND, 'textures', 'T_W06_Industrial_%s.png' % k) for k in ('BC', 'N', 'ORM')}
CTR = os.path.join(W6, 'candidate-counter-material-p0'); CTR_SUMS = 'c71490e1aa4d2380fbdb3f115e34d47f2cb3a6d9a0fa41de25f33fb4a4a56b8b'
ROWS = {'SM_W06_Prop_PartsRack': 'industrial_exchange/interior/p03', 'SM_W06_Prop_PowerCabinet': 'industrial_exchange/interior/p04'}
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_mat_0003']
BIND = {'MI_W04_GreyStructure': 'MI_W06_Industrial_Hull', 'MI_W04_GreyDark': 'MI_W06_Industrial_Frame', 'MI_mat_0003': 'MI_W06_Industrial_Hull'}
def src(name, lod):
    p = os.path.join(PR, 'fbx', '%s_LOD%d.fbx' % (name, lod)); assert sha(p) == contract()['sources'][name]['lods'][str(lod)]['sha256'], (name, lod); return p
def parts(name, lod):
    """regenerate the props-p0 part list (names, slots, vertices) from the frozen p2_build.py, without Blender; returns parts in RAW FBX coordinates"""
    code = open(os.path.join(PR, 'source', 'p2_build.py'), encoding='utf-8').read(); a = code.index('SLOTS = ['); b = code.index('PROPS = {'); ns = {'math': math}; exec(code[a:b], ns)
    fn = {'SM_W06_Prop_PowerCabinet': ns['cabinet'], 'SM_W06_Prop_PartsRack': ns['rack']}[name]
    k0 = ns['Kit'](); fn(k0, 0); A = np.array([v for p in k0.P for v in p['V']]); off = np.array([-(A[:, 0].min() + A[:, 0].max()) / 2, -(A[:, 1].min() + A[:, 1].max()) / 2, -A[:, 2].min()])
    k = ns['Kit'](); fn(k, lod)
    return [{'name': p['name'], 'slot': ns['SLOTS'][p['slot']], 'raw': (np.array(p['V']) + off)[:, [1, 0, 2]]} for p in k.P]
def uv0_nodes(geo):
    """the UV0 layer and its tangent / binormal layers (checked by name)"""
    L = [n for n in geo.find('LayerElementUV') if K.value(n.one('Name').props[0]) == b'UV0']; T = [n for n in geo.find('LayerElementTangent') if K.value(n.one('Name').props[0]) == b'UV0']
    B = [n for n in geo.find('LayerElementBinormal') if K.value(n.one('Name').props[0]) == b'UV0']; assert len(L) == len(T) == len(B) == 1; return L[0], T[0], B[0]
WANT = ('LayerElementUV[0]/UV[0]', 'LayerElementUV[0]/UVIndex[0]', 'LayerElementTangent[0]/Tangents[0]', 'LayerElementBinormal[0]/Binormals[0]')
def load(path):
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; assert (np.diff(np.r_[-1, ends]) == 3).all()
    MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0]).astype(int); objs = [n for n in d['top'] if n.name == 'Objects'][0]; mats = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')]
    L, T, B = uv0_nodes(g); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NN = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NC = NN[K.value(ln.one('NormalsIndex').props[0])] if any(k.name == 'NormalsIndex' for k in ln.kids) else NN
    return {'path': path, 'doc': d, 'V': V, 'corner': corner, 'P': V[corner].reshape(-1, 3, 3), 'slot': MI, 'slots': mats, 'uv': uv, 'NC': NC,
            'TG': K.value(T.one('Tangents').props[0]).reshape(-1, 3), 'BN': K.value(B.one('Binormals').props[0]).reshape(-1, 3)}
def assign(m, P):
    """triangle -> part: the part whose vertex set holds all three corners (parts never share vertex positions)"""
    keys = [{tuple(np.round(v, 2)) for v in p['raw']} for p in P]; out = []
    for f in range(len(m['P'])):
        tri = [tuple(np.round(v, 2)) for v in m['P'][f]]; hit = [i for i, s in enumerate(keys) if all(t in s for t in tri)]
        assert len(hit) == 1, (f, hit, tri); out.append(hit[0])
    return out
def tangent_frame(V, corner, uv, NC):
    """copied unchanged from MAIN495 i6_common.tangent_frame (reproduces the frozen exporter's tangent / binormal layers from UV0)"""
    n = len(corner) // 3; P = V[corner].reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    N = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * N).sum(-1, keepdims=True) * N; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(N, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(N, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
