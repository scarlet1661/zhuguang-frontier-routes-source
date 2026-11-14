# ART-WORLD-06 candidate-window-p1 (Claude, MAIN496): the private industrial open-window terminal as a raw edit of the WORLD-05 window shell
# (2c314b36, installed as Station434). Only UV0 (UV, UVIndex) and its tangent frame (Tangents, Binormals) change; every other node, i.e. vertices,
# polygon order, normals, smoothing, material layer, slot names / order, transform, settings, connections, is compared byte for byte.
# Usage: python w8_fbx.py <work dir>  -> <work>/fbx/SM_W06_Industrial_TerminalWindow.fbx, <work>/fbx-report.json
import sys, os, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K, w8_common as C
W = sys.argv[1]; NAME = 'SM_W06_Industrial_TerminalWindow'; os.makedirs(os.path.join(W, 'fbx'), exist_ok=True)
m = C.load(C.NEW); doc = m['doc']; assert K.write_bytes(doc) == doc['bytes']
g0 = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); TG0 = K.value(g0.one('LayerElementTangent').one('Tangents').props[0]).reshape(-1, 3); BN0 = K.value(g0.one('LayerElementBinormal').one('Binormals').props[0]).reshape(-1, 3)
T0, B0 = C.tangent_frame(m['V'], m['corner'], m['uv'], m['NC']); agree = [float(np.abs(T0 - TG0).max()), float(np.abs(B0 - BN0).max())]
uv = np.load(os.path.join(W, 'uv0_window.npy')); assert uv.shape == m['uv'].shape; Tn, Bn = C.tangent_frame(m['V'], m['corner'], uv, m['NC'])
new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
L = g.one('LayerElementUV'); vals, inv = np.unique(uv, axis=0, return_inverse=True); inv = inv.reshape(-1)
L.one('UV').props[0] = K.array(chr(L.one('UV').props[0][0]), vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(chr(L.one('UVIndex').props[0][0]), inv)
tg = g.one('LayerElementTangent').one('Tangents'); bn = g.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
out = K.write_bytes(new); dst = os.path.join(W, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(out)
a = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a['top'])); assert list(pa) == list(pb)
diff = sorted(p for p in pa if pa[p].props != pb[p].props); want = sorted(p for p in pa if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]'))
assert diff == want and len(want) == 4, (diff, want)
gb = [n for n in a['top'] if n.name == 'Objects'][0].one('Geometry'); Lb = gb.one('LayerElementUV'); assert np.array_equal(K.value(Lb.one('UV').props[0]).reshape(-1, 2)[K.value(Lb.one('UVIndex').props[0])], uv)
C.jd({'name': NAME, 'source': C.rel(C.NEW), 'sourceSha256': C.NEW_SHA, 'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out), 'changedProperties': want, 'unchangedNodes': len(pa) - 4,
      'tangentRuleAgreesWithSource': [round(x, 5) for x in agree], 'corners': len(uv), 'uvValues': len(vals)}, os.path.join(W, 'fbx-report.json'))
print('W8_FBX', NAME, hashlib.sha256(out).hexdigest()[:16], 'unchanged nodes', len(pa) - 4, 'tangent rule vs source', [round(x, 5) for x in agree])
