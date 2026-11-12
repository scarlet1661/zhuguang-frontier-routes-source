# ART-WORLD-06 industrial port (Claude, MAIN495 item 1): the six private hub variants as raw edits of the frozen WORLD-04 staging-p0 FBX (no re-export).
# Only four arrays change: UV0 values + UVIndex, and the per-corner Tangents / Binormals that the frozen exporter derived from UV0 (recomputed with
# the same rule: i6_common.tangent_frame reproduces the frozen layers from the frozen UV0 - exact on five pieces, <= 0.07 on the tower's 24 smooth
# corners). Every other node - vertices, polygon order, normals, smoothing, material layer, slot names / order, model transform, settings,
# connections - is compared byte for byte with the source. The model / mesh names stay as the source; the variant is a new asset path.
# Usage: python i6_fbx.py <work dir>   -> <work>/fbx/SM_W06_Industrial_<module>.fbx, <work>/fbx-report.json
import sys, os, json, hashlib
import numpy as np
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K, i6_common as C
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); REP = {}
VARIANT = {p: 'SM_W06_Industrial_' + p.split('_')[-1] for p in C.PIECES}
for name in C.PIECES:
    m = C.load(name); doc = m['doc']; assert K.write_bytes(doc) == doc['bytes'], 'unedited round trip must be byte-identical'
    T0, B0 = C.tangent_frame(m['V'], m['corner'], m['uv0'], m['NC']); agree = [float(np.abs(T0 - m['TG']).max()), float(np.abs(B0 - m['BN']).max())]
    uv = np.load(os.path.join(WORK, 'uv0_%s.npy' % name)); assert uv.shape == m['uv0'].shape; Tn, Bn = C.tangent_frame(m['V'], m['corner'], uv, m['NC'])
    new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
    L = g.one('LayerElementUV'); vals, inv = np.unique(uv, axis=0, return_inverse=True); inv = inv.reshape(-1); tu, ti = chr(L.one('UV').props[0][0]), chr(L.one('UVIndex').props[0][0])
    L.one('UV').props[0] = K.array(tu, vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(ti, inv)
    tg = g.one('LayerElementTangent').one('Tangents'); bn = g.one('LayerElementBinormal').one('Binormals'); tt, tb = chr(tg.props[0][0]), chr(bn.props[0][0])
    tg.props[0] = K.array(tt, Tn.reshape(-1)); bn.props[0] = K.array(tb, Bn.reshape(-1))
    out = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', VARIANT[name] + '.fbx'); open(dst, 'wb').write(out)
    a = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a['top'])); assert list(pa) == list(pb), 'node structure changed'
    diff = sorted(p for p in pa if pa[p].props != pb[p].props); want = sorted(p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]'))
    assert diff == want and len(want) == 4, (name, diff, want)
    gb = [n for n in a['top'] if n.name == 'Objects'][0].one('Geometry'); Lb = gb.one('LayerElementUV'); back = K.value(Lb.one('UV').props[0]).reshape(-1, 2)[K.value(Lb.one('UVIndex').props[0])]; assert np.array_equal(back, uv)
    REP[name] = {'variant': VARIANT[name], 'source': C.rel(C.SRC[name]), 'sourceSha256': C.SRC_SHA[name], 'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out), 'changedProperties': want,
                 'unchangedNodes': len(pa) - 4, 'tangentRuleAgreesWithSource': [round(x, 5) for x in agree], 'corners': len(uv), 'uvValues': len(vals)}
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
for k, v in REP.items(): print('I6_FBX', k, '->', v['variant'], v['sha256'][:16], 'unchanged nodes', v['unchangedNodes'], 'tangent rule', v['tangentRuleAgreesWithSource'])
