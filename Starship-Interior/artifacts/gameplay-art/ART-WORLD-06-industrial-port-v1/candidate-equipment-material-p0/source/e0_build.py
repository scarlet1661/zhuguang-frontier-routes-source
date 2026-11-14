# ART-WORLD-06 candidate-equipment-material-p0 (Claude, MAIN503): UV0 of the parts rack and power cabinet, LOD0-2, on flat patches of the frozen
# industrial atlas (the MAIN497 counter's dark structure 41,42,43 / trim steel 65,65,62 / warm-grey plate 128,125,115; no ochre - that colour marks
# the trade counter, and these are not service points). Each part is found by matching its vertices to the frozen props-p0 part list, so a part keeps
# the same patch in every LOD.
#   parts rack     : frame (uprights, base plates, braces, ties, decks) dark | beams trim steel | stored goods (crates, bins, boxes, drum; LOD2 loads) plate
#   power cabinet  : shell (body sides / back / top, vent slats, conduits) trim steel | doors + raised panels plate | seams = the body's front face,
#                    seen in the 2 cm gap between the doors and the 4-5 cm margin round them, dark | plinth / roof / gland box / vent frames dark |
#                    handles / hinges trim steel
# Slots stay (3 per LOD); private binding: GreyStructure / mat_0003 -> MI_W06_Industrial_Hull, GreyDark -> MI_W06_Industrial_Frame (both MAIN495, same
# atlas, Tint 1). Only the UV0 layer (UV, UVIndex) and its tangent / binormal layer change; UV1 and every other node are byte-compared.
# Usage: python e0_build.py <work dir> <attempt tag>
import sys, os, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import e0_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(W, 'fbx'), exist_ok=True); ARES = 2048
assert C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS and C.sha(os.path.join(C.CTR, 'SHA256SUMS.txt')) == C.CTR_SUMS and C.sha(os.path.join(C.PR, 'SHA256SUMS.txt')).startswith(C.PR_SUMS)
PAT = C.jl(os.path.join(C.CTR, 'data', 'build-report.json'))['patches']; PATCH = {'dark': PAT['dark'], 'trim': PAT['top'], 'plate': PAT['plate']}
assert PATCH['dark']['bcSrgb255'] == [41.0, 42.0, 43.0] and PATCH['trim']['bcSrgb255'] == [65.0, 65.0, 62.0] and PATCH['plate']['bcSrgb255'] == [128.0, 125.0, 115.0]
def cls_of(name, part, n_ue):
    if name == 'SM_W06_Prop_PartsRack':
        if part.startswith(('upright', 'base_plate', 'brace', 'tie', 'deck')): return 'frame'
        if part.startswith('beam'): return 'beam'
        if part.startswith(('crate', 'bin', 'box', 'drum', 'load')): return 'stored'
    else:
        if part == 'body': return 'seam' if n_ue[0] > 0.9 else 'shell'
        if part.startswith(('vent_slat', 'conduit')): return 'shell'
        if part.startswith(('plinth', 'roof', 'gland_box', 'vent_frame')): return 'structure'
        if part.startswith(('door_panel', 'door_0', 'door_1')): return 'door'
        if part.startswith(('door_handle', 'hinge')): return 'hardware'
    raise ValueError((name, part))
TONE = {'attempt-1': {'frame': 'dark', 'beam': 'trim', 'stored': 'plate', 'shell': 'trim', 'seam': 'dark', 'structure': 'dark', 'door': 'plate', 'hardware': 'trim'}}[TAG]
REP = {'tag': TAG, 'patches': {k: {'texel': v['texel'], 'uv': v['uv'], 'bcSrgb255': v['bcSrgb255'], 'roughness': round(v['orm255'][1] / 255, 3)} for k, v in PATCH.items()}, 'tone': TONE, 'pieces': {}}
for name in C.ROWS:
    for lod in (0, 1, 2):
        path = C.src(name, lod); m = C.load(path); P = C.parts(name, lod); who = C.assign(m, P); NC = m['NC'].reshape(-1, 3, 3)[:, :, [1, 0, 2]]
        UE = m['P'][:, :, [1, 0, 2]]; nf = len(UE); lo, hi = UE.reshape(-1, 3).min(0), UE.reshape(-1, 3).max(0); ext = float((hi - lo).max()); uv = np.zeros((nf, 3, 2)); cls = []; slot_ok = []
        for f in range(nf):
            p = P[who[f]]; c = cls_of(name, p['name'], NC[f].mean(0)); cls.append(c); slot_ok.append(p['slot'] == m['slots'][m['slot'][f]])
            q = UE[f]; ax = int(np.argmax(np.abs(NC[f].mean(0)))); a, b = [j for j in range(3) if j != ax]
            pt = PATCH[TONE[c]]; uv[f] = np.array(pt['uv']) + ((q[:, [a, b]] - lo[[a, b]]) / ext * 2 - 1) * pt['spanTexels'] / ARES
        assert all(slot_ok), 'a part sits in a different slot than props-p0 says'
        uv = uv.reshape(-1, 2); Tn, Bn = C.tangent_frame(m['V'], m['corner'], uv, m['NC'])
        doc = m['doc']; assert K.write_bytes(doc) == doc['bytes']; new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
        L, T, B = C.uv0_nodes(g); vals, inv = np.unique(uv, axis=0, return_inverse=True)
        L.one('UV').props[0] = K.array(chr(L.one('UV').props[0][0]), vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(chr(L.one('UVIndex').props[0][0]), inv.reshape(-1))
        tg = T.one('Tangents'); bn = B.one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
        out = K.write_bytes(new); var = '%s_LOD%d' % (name.replace('SM_W06_Prop_', 'SM_W06I_Prop_'), lod); dst = os.path.join(W, 'fbx', var + '.fbx'); open(dst, 'wb').write(out)
        a_ = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a_['top'])); assert list(pa) == list(pb)
        diff = sorted(x for x in pa if pa[x].props != pb[x].props); want = sorted(x for x in pa if x.startswith('Objects[0]/Geometry[0]/') and any(x.endswith(w) for w in C.WANT)); assert diff == want and len(want) == 4, (diff, want)
        t0, b0 = C.tangent_frame(m['V'], m['corner'], m['uv'], m['NC'])                         # does the frozen UV0 tangent layer follow the same rule?
        byPart = {}
        for f, c in zip(who, cls): byPart.setdefault(P[f]['name'], set()).add(TONE[c])
        REP['pieces']['%s_LOD%d' % (name, lod)] = {'variant': var, 'row': C.ROWS[name], 'lod': lod, 'source': C.rel(path), 'sourceSha256': C.sha(path), 'sha256': hashlib.sha256(out).hexdigest(), 'changedProperties': want,
                                                    'unchangedNodes': len(pa) - 4, 'triangles': nf, 'slots': m['slots'], 'trianglesPerSlot': np.bincount(m['slot'], minlength=3).tolist(), 'facesByClass': {k: cls.count(k) for k in sorted(set(cls))},
                                                    'patchByPart': {k: sorted(v) for k, v in sorted(byPart.items())}, 'frozenTangentRuleMaxDev': round(float(max(np.abs(t0 - m['TG']).max(), np.abs(b0 - m['BN']).max())), 5)}
C.jd(REP, os.path.join(W, 'build-report.json'))
for k, v in REP['pieces'].items(): print('E0_FBX', k, '->', v['variant'], v['sha256'][:12], v['facesByClass'], 'rule dev', v['frozenTangentRuleMaxDev'])
