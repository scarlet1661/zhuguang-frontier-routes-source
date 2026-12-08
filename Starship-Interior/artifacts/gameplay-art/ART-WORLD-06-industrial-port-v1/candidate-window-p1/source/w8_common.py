# ART-WORLD-06 candidate-window-p1 (Claude, MAIN496): shared reader. Geometry = WORLD-05 candidate-window-p1 SM_W04_Hub_Terminal.fbx (the open
# shell installed as Station434), appearance = the frozen MAIN495 industrial terminal (candidate-exterior-p0 SM_W06_Industrial_Terminal.fbx,
# whose geometry is the window-less WORLD-04 staging-p0 terminal). All work in the raw FBX frame (station convention: UE = raw.y, raw.x, raw.z).
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
NEW = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'candidate-window-p1', 'fbx', 'SM_W04_Hub_Terminal.fbx'); NEW_SHA = '2c314b36b506476acd1a1c8f4e04a1c06563ec4d7ef12c318270733fa7253cd9'
OLD = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx', 'SM_W04_Hub_Terminal.fbx'); OLD_SHA = 'd676f77372c2e6a2ea12a8d5de1a3418f12e86f2aa133e6b13c0dc5f14e09334'
IND = os.path.join(W6, 'candidate-exterior-p0'); IND_FBX = os.path.join(IND, 'fbx', 'SM_W06_Industrial_Terminal.fbx'); IND_SUMS = '3a2bfdb93fd7f951d4165011687bebc7117332febedcbfcc67c3319934f4dcef'
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_W04_GreyGlass']
def load(path):
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; assert (np.diff(np.r_[-1, ends]) == 3).all(), 'triangles only'
    lm = g.one('LayerElementMaterial'); MI = K.value(lm.one('Materials').props[0]).astype(int)
    L = g.one('LayerElementUV'); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    return {'doc': d, 'V': V, 'corner': corner, 'P': V[corner].reshape(-1, 3, 3), 'slot': MI, 'uv': uv, 'NC': NC}
def plane(P):
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); return n, (n * P[:, 0]).sum(1)
def affine(P, U):
    """per triangle: uv(p) = U0 + [a, b] . [U1 - U0, U2 - U0] with p - P0 = a e1 + b e2 + c n"""
    e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; n = np.cross(e1, e2); B = np.stack([e1, e2, n], 2); Bi = np.linalg.inv(B); return {'P0': P[:, 0], 'Bi': Bi, 'U0': U[:, 0], 'dU': np.stack([U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]], 1)}
def apply(A, i, p):
    c = A['Bi'][i] @ (p - A['P0'][i]); return A['U0'][i] + c[0] * A['dU'][i][0] + c[1] * A['dU'][i][1]
def inside(P, q, tol=0.01):
    """point q inside triangle P (3x3) within tol cm, assuming coplanar"""
    a, b, c = P; n = np.cross(b - a, c - a); ln = np.linalg.norm(n); n = n / ln
    if abs((q - a) @ n) > tol: return False
    for u, v in ((a, b), (b, c), (c, a)):
        e = v - u; m = np.cross(n, e); m /= np.linalg.norm(m)
        if (q - u) @ m < -tol: return False
    return True
def groups(P, slot):
    """triangle index -> list of the triangles of its coplanar connected same-slot group (a planar face / one UV island)"""
    n, d = plane(P); nt = len(P); par = list(range(nt))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    key = [{tuple(v) for v in np.round(P[i], 2)} for i in range(nt)]
    for a in range(nt):
        for b in range(a + 1, nt):
            if slot[a] == slot[b] and n[a] @ n[b] > 0.9999 and abs(d[a] - d[b]) < 0.01 and len(key[a] & key[b]) >= 2: par[root(a)] = root(b)
    out = {}
    for i in range(nt): out.setdefault(root(i), []).append(i)
    return {i: out[root(i)] for i in range(nt)}
def tangent_frame(V, corner, uv, NC):
    """copied unchanged from MAIN495 i6_common.tangent_frame (reproduces the frozen exporter's tangent / binormal layers from UV0)"""
    n = len(corner) // 3; P = V[corner].reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    N = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * N).sum(-1, keepdims=True) * N; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(N, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(N, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
