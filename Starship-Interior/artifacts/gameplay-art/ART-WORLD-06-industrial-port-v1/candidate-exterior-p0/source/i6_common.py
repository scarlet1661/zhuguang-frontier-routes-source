# ART-WORLD-06 industrial port (Claude, MAIN495 item 1): shared reader for the six hub modules the industrial port copies from 北辰.
# Sources = the author files the installed /Game/World428/Placed assets were imported from (WORLD-04 staging-p0; the industrial port keeps the
# window-less terminal: WayfarerStationInterior swaps only outer_hub/006 to the Station434 shell). Station FBX convention: piece-local
# UE = (raw.y, raw.x, raw.z); every polygon is a triangle; one UV layer "UV0" (IndexToDirect) with tangent / binormal layers that follow it.
import os, json, hashlib
import numpy as np
import k6_fbxio as K
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA)))
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); W4 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); rel = lambda p: os.path.relpath(p, GAME).replace('\\', '/')
PIECES = ['SM_W04_Hub_Tower', 'SM_W04_Hub_Spine', 'SM_W04_Hub_Terminal', 'SM_W04_Hub_CargoBay', 'SM_W04_Hub_SolarBoom', 'SM_W04_Hub_SupplyArm']
SRC = {p: os.path.join(W4, 'fbx', p + '.fbx') for p in PIECES}
SRC_SHA = {p: jl(os.path.join(W4, 'manifest.json'))['fbx'][p + '.fbx'] for p in PIECES}
NATIVE = {p: '/Game/World428/Placed/' + p for p in PIECES}
RECEIPT = os.path.join(LAB, 'Automation', 'Evidence', 'Planet428', 'outer-ready', 'receipt.json')
NATIVE_SHA = {p: jl(RECEIPT)['assets']['Content\\World428\\Placed\\%s.uasset' % p] for p in PIECES}
ASM_RUNTIME = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'); OUTER_ART = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerOuterArt.cpp')
ASM = jl(os.path.join(W4, 'data', 'assembly.json')); SITE = ASM['sites']['outer_hub']; SLOTS = {p['piece']: p['slots'] for p in SITE['pieces']}
GREY = SITE['greyPreviewColours']
PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'          # installed UV0 BC / DirectX N / ORM parent (P7), used unchanged
def load(name):
    """raw arrays of one piece: V raw, UE, corner, starts / ends, per-polygon slot index, uv0 per corner, normals per corner (raw), tangents / binormals per corner (raw)"""
    doc = K.read(SRC[name]); assert sha(SRC[name]) == SRC_SHA[name], name + ' source changed'
    g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    lm = g.one('LayerElementMaterial'); MI = K.value(lm.one('Materials').props[0]); mp = K.value(lm.one('MappingInformationType').props[0])
    MI = np.full(len(ends), int(MI[0])) if mp == b'AllSame' else MI; assert mp in (b'ByPolygon', b'AllSame') and len(MI) == len(ends)
    L = g.one('LayerElementUV'); assert K.value(L.one('Name').props[0]) == b'UV0'; uv0 = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    TG = K.value(g.one('LayerElementTangent').one('Tangents').props[0]).reshape(-1, 3); BN = K.value(g.one('LayerElementBinormal').one('Binormals').props[0]).reshape(-1, 3)
    assert ((ends - starts) == 2).all(), name + ': every polygon is a triangle'
    return {'name': name, 'doc': doc, 'V': V, 'UE': V[:, [1, 0, 2]], 'corner': corner, 'starts': starts, 'ends': ends, 'slot': MI.astype(int), 'uv0': uv0, 'NC': NC, 'TG': TG, 'BN': BN}
def site_tris():
    """every triangle of the 北辰 / industrial-port site in site UE cm (author pieces + reused WORLD-02 LOD2 units), with the piece name of each"""
    import fbx_raw
    def tris_of(path):
        top = fbx_raw.parse_fbx(path); g = fbx_raw.find(fbx_raw.find(top, 'Objects')[0][2], 'Geometry')[0]; V = np.array(fbx_raw.find(g[2], 'Vertices')[0][1][0]).reshape(-1, 3)[:, [1, 0, 2]]
        I = fbx_raw.find(g[2], 'PolygonVertexIndex')[0][1][0]; T = []; cur = []
        for k in I:
            if k < 0: cur.append(-k - 1); T += [(cur[0], cur[i], cur[i + 1]) for i in range(1, len(cur) - 1)]; cur = []
            else: cur.append(k)
        return V[np.array(T)]
    cache = {}; out = []; own = []
    for e in SITE['instances'] + SITE['reuse']:
        key = e.get('piece') or e['unit']; path = os.path.join(W4, e['fbx']) if 'piece' in e else os.path.join(GAME, e['fbx'])
        if key not in cache: cache[key] = tris_of(path)
        R = np.array([e['xAxisUe'], e['yAxisUe'], e['zAxisUe']], float).T * e.get('scale', 1.0); out.append(cache[key] @ R.T + np.array(e['locationUeCm'])); own += [(e['id'], key)] * len(cache[key])
    return np.concatenate(out), own
def tangent_frame(V, corner, uv, NC):
    """per-corner tangent / binormal (raw frame) of flat triangles from a UV layer: T = dP/du orthogonalised against the stored corner normal,
    B = sign * N x T with sign from the UV winding (reproduces the frozen exporter layers, checked in i6_fbx.py)"""
    n = len(corner) // 3; P = V[corner].reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    N = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * N).sum(-1, keepdims=True) * N; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(N, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(N, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
