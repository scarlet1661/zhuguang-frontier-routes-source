# supplies_S1_secured parts in prototype-local UE cm (cg_render convention: raw * (100, -100, 100) + origin): shell edge profile at the strap,
# strap boxes, their UV0 / UV1 (SourceProjection) values, and normals; saves an npz of all parts for later fitting / checks.
# Usage: python s2_inspect.py <out npz>
import sys, os, json
import numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-FLIGHT-01-flight-visuals-v1\source'); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
RC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\RuntimeCargo'; M = json.load(open(os.path.join(RC, 'import-manifest.json'), encoding='utf-8')); P = {p['id']: p for p in M['parts']}
out = {}
for i in range(463, 476):
    pid = 'cpart_%05d' % i; p = P[pid]; mm = model_mesh(os.path.join(RC, 'FBX', p['fbx']), pid)
    V = np.array(mm['vertices'], float) * [100.0, -100.0, 100.0] + np.array(p['origin'], float); F = np.array(mm['polygons']); out[pid + '_V'] = V; out[pid + '_F'] = F
    uv0 = np.array(mm['uvs']['UVMap']); uv1 = np.array(mm['uvs']['SourceProjection']); out[pid + '_UV0'] = uv0; out[pid + '_UV1'] = uv1
    print(pid, p['slots'], 'verts', len(V), 'tris', len(F), 'origin', np.round(p['origin'], 2).tolist(), 'uv0 range', uv0.min(0).round(3).tolist(), uv0.max(0).round(3).tolist(), 'uv1 range', uv1.min(0).round(3).tolist(), uv1.max(0).round(3).tolist())
V = out['cpart_00463_V']; ys = np.unique(np.round(V[:, 1], 2)); zs = np.unique(np.round(V[:, 2], 2)); xs = np.unique(np.round(V[:, 0], 2))
print('shell unique x', xs.tolist()); print('shell unique y', ys.tolist()); print('shell unique z', zs.tolist())
S = out['cpart_00472_V']; print('strap 00472 verts', np.round(S, 2).tolist()); print('uv1 00472', np.round(out['cpart_00472_UV1'], 4).tolist())
print('rim 00465 verts', np.unique(np.round(out['cpart_00465_V'], 2), axis=0).tolist())
np.savez(sys.argv[1], **out)
