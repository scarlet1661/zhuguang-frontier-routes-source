# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500): UV0 of the two private sign variants.
#   panel face (GreyAccent, the one visible 116 x 36 cm face, local -Y)  -> its row of T_W06I_Signs_BC, reading left-to-right for a viewer facing it
#                                                                          (in UE a viewer looking along +Y local has local -X on the right)
#   other GreyAccent faces (2 cm edges, the face buried in the blade)    -> a plain background block of the same row (1 px per 10 cm)
#   blade / frame (GreyDark)                                             -> the flat dark-structure patch of the frozen industrial atlas (MI_W06_Industrial_Frame)
# Only UV0 (UV, UVIndex) and its tangent frame (Tangents, Binormals) change in the raw FBX; every other node is byte-compared.
# Usage: python g0_build.py <work dir> <attempt tag>
import sys, os, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import g0_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(W, 'fbx'), exist_ok=True); ARES = 2048
assert C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS and C.sha(os.path.join(C.CTR, 'SHA256SUMS.txt')) == C.CTR_SUMS
DARK = C.jl(os.path.join(C.CTR, 'data', 'build-report.json'))['patches']['dark']; assert DARK['bcSrgb255'] == [41.0, 42.0, 43.0]
MAT = {'MI_W05_GreyDark': 'MI_W06_Industrial_Frame', 'MI_W05_GreyAccent': 'MI_W06I_Sign'}
REP = {'tag': TAG, 'framePatch': {'texel': DARK['texel'], 'uv': DARK['uv']}, 'pieces': {}}
for sid, s in C.SIGNS.items():
    m = C.load(); cls = C.classify(m); UE = m['P'][:, :, [1, 0, 2]]; nf = len(UE); lo, hi = m['UE'].min(0), m['UE'].max(0); ext = float((hi - lo).max())
    pan = UE[[f for f in range(nf) if cls[f] == 'panel']].reshape(-1, 3); px0, px1 = pan[:, 0].min(), pan[:, 0].max(); pz0, pz1 = pan[:, 2].min(), pan[:, 2].max()
    W_PX = C.PANEL_PX[1] - C.PANEL_PX[0]; y0 = s['row'] * C.ROW_H; uv = np.zeros((nf, 3, 2))
    for f in range(nf):
        p = UE[f]
        if cls[f] == 'panel':
            upx = C.PANEL_PX[0] + (px1 - p[:, 0]) / (px1 - px0) * W_PX; vpx = y0 + (pz1 - p[:, 2]) / (pz1 - pz0) * C.ROW_H
            uv[f] = np.stack([upx / C.TEX_W, 1 - vpx / C.TEX_H], 1); continue
        ax = int(np.argmax(np.abs(np.cross(p[1] - p[0], p[2] - p[0])))); a, b = [j for j in range(3) if j != ax]
        if cls[f] == 'edge':
            q = (p[:, [a, b]] - (lo[[a, b]] + hi[[a, b]]) / 2) / 10.0                 # 1 px per 10 cm round the background block
            uv[f] = np.stack([(C.BG_PX[0] + q[:, 0]) / C.TEX_W, 1 - (y0 + C.BG_PX[1] + q[:, 1]) / C.TEX_H], 1)
        else:
            q = (p[:, [a, b]] - lo[[a, b]]) / ext * 2 - 1; uv[f] = np.array(DARK['uv']) + q * DARK['spanTexels'] / ARES
    uv = uv.reshape(-1, 2); Tn, Bn = C.tangent_frame(m['V'], m['corner'], uv, m['NC'])
    doc = m['doc']; assert K.write_bytes(doc) == doc['bytes']; new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
    L = g.one('LayerElementUV'); vals, inv = np.unique(uv, axis=0, return_inverse=True); L.one('UV').props[0] = K.array(chr(L.one('UV').props[0][0]), vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(chr(L.one('UVIndex').props[0][0]), inv.reshape(-1))
    tg = g.one('LayerElementTangent').one('Tangents'); bn = g.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
    out = K.write_bytes(new); dst = os.path.join(W, 'fbx', s['variant'] + '.fbx'); open(dst, 'wb').write(out)
    a_ = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a_['top'])); assert list(pa) == list(pb)
    diff = sorted(p for p in pa if pa[p].props != pb[p].props); want = sorted(p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
    REP['pieces'][sid] = {'variant': s['variant'], 'text': s['text'], 'row': s['row'], 'source': C.rel(C.SRC), 'sourceSha256': C.SRC_SHA, 'sha256': hashlib.sha256(out).hexdigest(), 'changedProperties': want, 'unchangedNodes': len(pa) - 4,
                          'triangles': nf, 'slots': m['slots'], 'materials': [MAT[x] for x in m['slots']], 'facesByClass': {k: cls.count(k) for k in sorted(set(cls))},
                          'panelLocalCm': {'x': [round(float(px0), 2), round(float(px1), 2)], 'z': [round(float(pz0), 2), round(float(pz1), 2)], 'y': round(float(pan[:, 1].mean()), 2)}, 'readingDirectionLocal': '-X'}
C.jd(REP, os.path.join(W, 'build-report.json'))
for k, v in REP['pieces'].items(): print('G0_FBX', k, v['text'], '->', v['variant'], v['sha256'][:16], v['facesByClass'], v['panelLocalCm'])
