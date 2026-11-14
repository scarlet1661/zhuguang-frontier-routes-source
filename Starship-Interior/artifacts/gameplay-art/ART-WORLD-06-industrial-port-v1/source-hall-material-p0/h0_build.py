# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498): UV0 of the hall floor (interior/001) and hall walls (interior/006).
#   floor (GreyFloor slot)        -> new tile T_W06I_Hall at 240 cm per tile = 120 cm plates; seams on X = 0 and on the hall's south wall line (Y 9900)
#   wall panels (GreyWall slot)   -> same tile, 218 cm across x 456 cm high = 109 x 228 cm upright panels; vertical seams on the door jambs X = +-218,
#                                    horizontal seams at the floor line, 228 cm and the wall top
#   structural frame (GreyDark)   -> the window sills / heads: the same flat dark-structure patch of the frozen T_W06_Industrial atlas that the
#                                    MAIN497 counter frames use (MI_W06_Industrial_Frame), so hall frame = counter frame = exterior frame
# Only UV0 (UV, UVIndex) and its tangent frame (Tangents, Binormals) change in the raw FBX; every other node is byte-compared.
# Usage: python h0_build.py <work dir> <attempt tag>
import sys, os, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import h0_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(W, 'fbx'), exist_ok=True); ARES = 2048
assert C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS and C.sha(os.path.join(C.CTR, 'SHA256SUMS.txt')) == C.CTR_SUMS
DARK = C.jl(os.path.join(C.CTR, 'data', 'build-report.json'))['patches']['dark']; assert DARK['bcSrgb255'] == [41.0, 42.0, 43.0] and DARK['window'] == 15
PERIOD = {'attempt-1': {'floor': (240.0, 240.0), 'wall': (218.0, 456.0)}}[TAG]
FLOOR_V0 = 40.0                                                                      # floor-local Y of the hall south wall inner face (world Y 9900)
MAT = {'MI_W05_GreyFloor': 'MI_W06I_HallFloor', 'MI_W05_GreyWall': 'MI_W06I_HallWall', 'MI_W05_GreyDark': 'MI_W06_Industrial_Frame'}
CLS = {'MI_W05_GreyFloor': 'floor', 'MI_W05_GreyWall': 'wall', 'MI_W05_GreyDark': 'frame'}
REP = {'tag': TAG, 'periodCm': PERIOD, 'framePatch': {'texel': DARK['texel'], 'uv': DARK['uv'], 'bcSrgb255': DARK['bcSrgb255'], 'source': 'candidate-counter-material-p0 data/build-report.json patches.dark'}, 'pieces': {}}
for name in C.SRC:
    m = C.load(name); UE = m['P'][:, :, [1, 0, 2]]; nf = len(UE); lo, hi = m['UE'].min(0), m['UE'].max(0); ext = float((hi - lo).max()); uv = np.zeros((nf, 3, 2)); cls = []; dens = {}
    for f in range(nf):
        s = m['slots'][m['slot'][f]]; k = CLS[s]; cls.append(k); p = UE[f]
        n = np.cross(p[1] - p[0], p[2] - p[0]); ax = int(np.argmax(np.abs(n)))
        if k == 'frame':
            a, b = [j for j in range(3) if j != ax]; q = (p[:, [a, b]] - lo[[a, b]]) / ext * 2 - 1
            uv[f] = np.array(DARK['uv']) + q * DARK['spanTexels'] / ARES; continue
        pu, pv = PERIOD[k]
        if k == 'floor':
            if ax == 2: uv[f] = np.stack([p[:, 0] / pu, (p[:, 1] - FLOOR_V0) / pv], 1)
            elif ax == 0: uv[f] = np.stack([p[:, 1] / pu, p[:, 2] / pv], 1)
            else: uv[f] = np.stack([p[:, 0] / pu, p[:, 2] / pv], 1)
        else:
            if ax == 1: uv[f] = np.stack([p[:, 0] / pu, p[:, 2] / pv], 1)
            elif ax == 0: uv[f] = np.stack([p[:, 1] / pu, p[:, 2] / pv], 1)
            else: uv[f] = np.stack([p[:, 0] / pu, p[:, 1] / pu], 1)
        dens.setdefault(k, set()).add((round(pu / C.TEXRES, 4), round(pv / C.TEXRES, 4) if not (k == 'wall' and ax == 2) else round(pu / C.TEXRES, 4)))
    uv = uv.reshape(-1, 2); Tn, Bn = C.tangent_frame(m['V'], m['corner'], uv, m['NC'])
    doc = m['doc']; assert K.write_bytes(doc) == doc['bytes']; new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
    L = g.one('LayerElementUV'); vals, inv = np.unique(uv, axis=0, return_inverse=True); L.one('UV').props[0] = K.array(chr(L.one('UV').props[0][0]), vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(chr(L.one('UVIndex').props[0][0]), inv.reshape(-1))
    tg = g.one('LayerElementTangent').one('Tangents'); bn = g.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
    out = K.write_bytes(new); dst = os.path.join(W, 'fbx', C.VARIANT[name] + '.fbx'); open(dst, 'wb').write(out)
    a_ = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a_['top'])); assert list(pa) == list(pb)
    diff = sorted(p for p in pa if pa[p].props != pb[p].props); want = sorted(p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
    fr = [i for i, k in enumerate(cls) if k == 'frame']; off = 0.0
    if fr:
        t = uv.reshape(nf, 3, 2)[fr].reshape(-1, 2); texel = np.stack([t[:, 0] * ARES, (1 - t[:, 1]) * ARES], 1); off = float(np.abs(texel - [DARK['texel'][0] + .5, DARK['texel'][1] + .5]).max())
    REP['pieces'][name] = {'variant': C.VARIANT[name], 'row': C.ROWS[name], 'source': C.rel(m['path']), 'sourceSha256': C.sha(m['path']), 'sha256': hashlib.sha256(out).hexdigest(), 'changedProperties': want, 'unchangedNodes': len(pa) - 4,
                           'triangles': nf, 'slots': m['slots'], 'materials': [MAT[s] for s in m['slots']], 'facesByClass': {k: cls.count(k) for k in sorted(set(cls))},
                           'cmPerTexel': {k: sorted(v) for k, v in dens.items()}, 'frameMaxTexelOffsetFromPatchCentre': round(off, 3)}
C.jd(REP, os.path.join(W, 'build-report.json')); C.jd(C.instances(W, TAG), os.path.join(W, 'instances.json'))
for k, v in REP['pieces'].items(): print('H0_FBX', k, '->', v['variant'], v['sha256'][:16], v['facesByClass'], v['cmPerTexel'], 'frame offset', v['frameMaxTexelOffsetFromPatchCentre'])
