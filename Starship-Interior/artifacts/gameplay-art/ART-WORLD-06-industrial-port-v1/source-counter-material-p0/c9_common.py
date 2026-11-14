# ART-WORLD-06 candidate-counter-material-p0 (Claude, MAIN497): shared reader. Geometry = WORLD-05 candidate-service-p1 SM_W05_Counter /
# SM_W05_CounterBackboard; appearance = the frozen MAIN495 industrial atlas T_W06_Industrial (BC / N / ORM, candidate-exterior-p0), reused, no
# new texture. Station FBX convention: piece-local UE = (raw.y, raw.x, raw.z).
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SVC = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'candidate-service-p1'); SVC_SUMS = '48f4f14a32b624eb44966e67fce4888d3f095bfe4c8cc9c5cc55a381d6de26cb'
SRC = {'SM_W05_Counter': (os.path.join(SVC, 'fbx', 'SM_W05_Counter.fbx'), 'e05eed52d46cc1a1'), 'SM_W05_CounterBackboard': (os.path.join(SVC, 'fbx', 'SM_W05_CounterBackboard.fbx'), '24e1d01d4c16e167')}
IND = os.path.join(W6, 'candidate-exterior-p0'); IND_SUMS = '3a2bfdb93fd7f951d4165011687bebc7117332febedcbfcc67c3319934f4dcef'; TEX = {k: os.path.join(IND, 'textures', 'T_W06_Industrial_%s.png' % k) for k in ('BC', 'N', 'ORM')}
VARIANT = {'SM_W05_Counter': 'SM_W06I_Counter', 'SM_W05_CounterBackboard': 'SM_W06I_CounterBackboard'}
def load(name):
    path, pre = SRC[name]; assert sha(path).startswith(pre), name + ' source changed'
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; assert (np.diff(np.r_[-1, ends]) == 3).all()
    MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0]).astype(int); objs = [n for n in d['top'] if n.name == 'Objects'][0]; mats = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')]
    L = g.one('LayerElementUV'); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    return {'name': name, 'path': path, 'doc': d, 'V': V, 'UE': V[:, [1, 0, 2]], 'corner': corner, 'P': V[corner].reshape(-1, 3, 3), 'slot': MI, 'slots': mats, 'uv': uv, 'NC': NC,
            'TG': K.value(g.one('LayerElementTangent').one('Tangents').props[0]).reshape(-1, 3), 'BN': K.value(g.one('LayerElementBinormal').one('Binormals').props[0]).reshape(-1, 3)}
def tangent_frame(V, corner, uv, NC):
    """copied unchanged from MAIN495 i6_common.tangent_frame (reproduces the frozen exporter's tangent / binormal layers from UV0)"""
    n = len(corner) // 3; P = V[corner].reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    N = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * N).sum(-1, keepdims=True) * N; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(N, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(N, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
