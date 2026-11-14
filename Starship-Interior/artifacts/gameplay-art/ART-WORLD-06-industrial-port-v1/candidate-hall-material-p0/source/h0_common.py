# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498): shared reader. Geometry = WORLD-05 SM_W05_Floor_Interior (candidate-material-p1,
# geometry and normals byte-equal to the installed staging-p0 floor) and SM_W05_Hall_Walls (staging-p0); used only for the industrial port rows
# industrial_exchange/interior/001 (floor) and /006 (hall walls). Station FBX convention: piece-local UE = (raw.y, raw.x, raw.z).
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
W5 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1')
SRC = {'SM_W05_Floor_Interior': (os.path.join(W5, 'candidate-material-p1', 'fbx', 'SM_W05_Floor_Interior.fbx'), 'acb104387e7c08b3373a4de2a4d0e4cace25b63fc6c7b1dbdafb741e0218c8a3'),
       'SM_W05_Hall_Walls': (os.path.join(W5, 'staging-p0', 'fbx', 'SM_W05_Hall_Walls.fbx'), 'cecc669cfdcee184c16d5a87f8efc2f6476eef3cccaa2346e273f89c8d700928')}
INSTALLED_SRC = {'SM_W05_Floor_Interior': (os.path.join(W5, 'staging-p0', 'fbx', 'SM_W05_Floor_Interior.fbx'), '4a2b8584749120e25e65e16c44f3b4375f7ab227f73d785e34547edaf57fde35'),
                 'SM_W05_Hall_Walls': (os.path.join(W5, 'staging-p0', 'fbx', 'SM_W05_Hall_Walls.fbx'), 'cecc669cfdcee184c16d5a87f8efc2f6476eef3cccaa2346e273f89c8d700928')}
ROWS = {'SM_W05_Floor_Interior': 'industrial_exchange/interior/001', 'SM_W05_Hall_Walls': 'industrial_exchange/interior/006'}
VARIANT = {'SM_W05_Floor_Interior': 'SM_W06I_HallFloor', 'SM_W05_Hall_Walls': 'SM_W06I_HallWalls'}
IND = os.path.join(W6, 'candidate-exterior-p0'); IND_SUMS = '3a2bfdb93fd7f951d4165011687bebc7117332febedcbfcc67c3319934f4dcef'; ATLAS = {k: os.path.join(IND, 'textures', 'T_W06_Industrial_%s.png' % k) for k in ('BC', 'N', 'ORM')}
CTR = os.path.join(W6, 'candidate-counter-material-p0'); CTR_SUMS = 'c71490e1aa4d2380fbdb3f115e34d47f2cb3a6d9a0fa41de25f33fb4a4a56b8b'
IP = os.path.join(W6, 'interior-proposal-p0'); IP_SUMS = '3ed4b9d6'
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-06-hall-main498.json'); CONTRACT_SHA = 'a29dad42fd6ecc80d42e4fe1ff3e4076f1789ddba0a0ef8e200df5feb3049126'
TEXRES = 1024
def load(name, path=None):
    path = path or SRC[name][0]
    if path == SRC[name][0]: assert sha(path) == SRC[name][1], name + ' source changed'
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; assert (np.diff(np.r_[-1, ends]) == 3).all()
    lm = g.one('LayerElementMaterial'); MI = K.value(lm.one('Materials').props[0]).astype(int)
    if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame': MI = np.zeros(len(ends), int)
    objs = [n for n in d['top'] if n.name == 'Objects'][0]; mats = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')]
    L = g.one('LayerElementUV'); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NN = K.value(ln.one('Normals').props[0]).reshape(-1, 3)
    NC = NN[K.value(ln.one('NormalsIndex').props[0])] if any(k.name == 'NormalsIndex' for k in ln.kids) else NN
    assert len(NC) == len(corner)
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
PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'; FLATN = '/Engine/EngineMaterials/FlatNormal'
TARGET_SRGB = {'attempt-1': {'MI_W06I_HallFloor': ((104, 104, 100), 1.00), 'MI_W06I_HallWall': ((170, 166, 156), 0.78)}}   # (sRGB 255 plate colour, RoughnessScale)
def instances(work, tag):
    """private instances used by the hall: two new (tile set) + the reused MAIN495 frame instance; also feeds the CPU preview (file paths)"""
    plate = 210.0 / 255; out = {}
    for name, (col, rs) in TARGET_SRGB[tag].items():
        tint = (srgb2lin(np.array(col) / 255) / srgb2lin(plate)).round(4).tolist()
        out[name] = {'new': True, 'parent': PARENT, 'textures': {'BaseColor': 'T_W06I_Hall_BC', 'Normal': FLATN, 'ORM': 'T_W06I_Hall_ORM'}, 'Tint': tint, 'plateSrgb255': list(col), 'RoughnessScale': rs, 'MetallicScale': 0.0, 'NormalStrength': 1.0,
                     'BC': os.path.join(work, 'textures', 'T_W06I_Hall_BC.png'), 'ORM': os.path.join(work, 'textures', 'T_W06I_Hall_ORM.png'), 'N': None}
    for name in ('MI_W06_Industrial_Frame', 'MI_W06_Industrial_Hull'):
        out[name] = {'new': False, 'parent': PARENT, 'textures': {'BaseColor': 'T_W06_Industrial_BC', 'Normal': 'T_W06_Industrial_N', 'ORM': 'T_W06_Industrial_ORM'}, 'Tint': [1.0, 1.0, 1.0], 'RoughnessScale': 1.0, 'MetallicScale': 0.0, 'NormalStrength': 1.0,
                     'BC': ATLAS['BC'], 'ORM': ATLAS['ORM'], 'N': ATLAS['N'], 'frozen': 'candidate-exterior-p0 (MAIN495)'}
    return out
srgb2lin = lambda c: np.where(np.asarray(c, float) <= 0.04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + 0.055) / 1.055) ** 2.4)
