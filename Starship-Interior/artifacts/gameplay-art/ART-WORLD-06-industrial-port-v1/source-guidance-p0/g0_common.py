# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500): shared reader + sign layout. Geometry = WORLD-05 staging-p0 SM_W05_SignBlade (the installed
# /Game/Station434/Meshes/SM_W05_SignBlade, shared with North Star); two industrial-port private variants for rows interior/021 (泊位) and /022 (交易).
# Station FBX convention: piece-local UE = (raw.y, raw.x, raw.z); site placement UE = loc + [x y z axes] @ local.
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
W5 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1')
SRC = os.path.join(W5, 'staging-p0', 'fbx', 'SM_W05_SignBlade.fbx'); SRC_SHA = '27cf3f1afc8e7efa8971f29e93fae4954b533d1ca0ca79a45ffcf310136c50fc'
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-06-guidance-main500.json'); CONTRACT_SHA = 'c737bb042215dccd545a9402ec75825f95ab89fc2d5af09662d6e5f019c8b93f'
ASM = os.path.join(LAB, 'Content', 'Industrial495', 'Data', 'assembly.json')
FONT = os.path.join(GAME, 'Starship-Interior', 'Assets', 'fonts', 'NotoSansSC.ttf'); FONT_SHA = 'a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da'
IND = os.path.join(W6, 'candidate-exterior-p0'); IND_SUMS = '3a2bfdb93fd7f951d4165011687bebc7117332febedcbfcc67c3319934f4dcef'; ATLAS = {k: os.path.join(IND, 'textures', 'T_W06_Industrial_%s.png' % k) for k in ('BC', 'N', 'ORM')}
CTR = os.path.join(W6, 'candidate-counter-material-p0'); CTR_SUMS = 'c71490e1aa4d2380fbdb3f115e34d47f2cb3a6d9a0fa41de25f33fb4a4a56b8b'
HALL = os.path.join(W6, 'candidate-hall-material-p0'); HALL_SUMS = '855db2307305868acfb6e3f149767a0542d7fcbe330478b59169f48668790de7'
IP = os.path.join(W6, 'interior-proposal-p0'); PR = os.path.join(W6, 'props-p0')
SIGNS = {'industrial_exchange/interior/021': {'text': '泊位', 'variant': 'SM_W06I_SignBlade_Berth', 'row': 0},
         'industrial_exchange/interior/022': {'text': '交易', 'variant': 'SM_W06I_SignBlade_Trade', 'row': 1}}
TEX_W, TEX_H, ROW_H = 512, 256, 128                                                   # one 512 x 256 BC: two rows of 512 x 128
PANEL_PX = (50, 462)                                                                   # the 116 x 36 cm panel face -> 412 x 128 px (3.55 px / cm), centred in its row
BG_PX = (20, 64)                                                                       # plain background texel block for the panel's edges / buried face
PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'
SIGN_MI = {'parent': PARENT, 'textures': {'BaseColor': 'T_W06I_Signs_BC', 'Normal': '/Engine/EngineMaterials/FlatNormal', 'ORM': '/Engine/EngineResources/WhiteSquareTexture'},
           'Tint': [1.0, 1.0, 1.0], 'RoughnessScale': 0.6, 'MetallicScale': 0.0, 'NormalStrength': 1.0}
def load(path=SRC):
    if path == SRC: assert sha(path) == SRC_SHA, 'source changed'
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; assert (np.diff(np.r_[-1, ends]) == 3).all()
    MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0]).astype(int); objs = [n for n in d['top'] if n.name == 'Objects'][0]; mats = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')]
    L = g.one('LayerElementUV'); uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NN = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NC = NN[K.value(ln.one('NormalsIndex').props[0])] if any(k.name == 'NormalsIndex' for k in ln.kids) else NN
    return {'path': path, 'doc': d, 'V': V, 'UE': V[:, [1, 0, 2]], 'corner': corner, 'P': V[corner].reshape(-1, 3, 3), 'slot': MI, 'slots': mats, 'uv': uv, 'NC': NC}
def classify(m):
    """per triangle: 'frame' (GreyDark), 'panel' (the visible GreyAccent face: authored normal -Y local, outside the 6 cm blade), 'edge' (other GreyAccent faces)"""
    out = []; NCf = m['NC'].reshape(-1, 3, 3)
    for f in range(len(m['P'])):
        if m['slots'][m['slot'][f]] == 'MI_W05_GreyDark': out.append('frame'); continue
        n = np.round(NCf[f].mean(0)[[1, 0, 2]]); c = m['P'][f][:, [1, 0, 2]].mean(0)
        out.append('panel' if (n == [0, -1, 0]).all() and c[1] < -3.5 else 'edge')
    return out
def tangent_frame(V, corner, uv, NC):
    """copied unchanged from MAIN495 i6_common.tangent_frame (reproduces the frozen exporter's tangent / binormal layers from UV0)"""
    n = len(corner) // 3; P = V[corner].reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    N = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * N).sum(-1, keepdims=True) * N; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(N, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(N, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
