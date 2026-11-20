# MAIN704 (Claude): read the installed crusher display FBX (candidate-connections-p1 SM_W04_Mine_Crusher.fbx, f7a2a120), map raw -> site
# (location (0, 11700, -205) cm + (raw.y, raw.x, raw.z)), check against site.npz 002, and list the body faces on x = 12.5 m with their layers.
# Usage: python a1_face.py <out json>
import sys, os, json, hashlib
import numpy as np
OUT = sys.argv[1]; sys.dont_write_bytecode = True
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; sys.path.insert(1, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
SRC = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'candidate-connections-p1', 'fbx', 'SM_W04_Mine_Crusher.fbx'); sha = hashlib.sha256(open(SRC, 'rb').read()).hexdigest(); assert sha.startswith('f7a2a120'), sha
doc = K.read(SRC); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; g = [n for n in objs.kids if n.name == 'Geometry'][0]; ar = lambda nd: K.value(nd.props[0])
VR = np.asarray(ar(g.one('Vertices'))).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))).copy(); tri = np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
LOC = np.array([0.0, 11700.0, -205.0]); V = (LOC + VR[:, [1, 0, 2]]) / 100.0; PT = V[T]
S = np.load(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Mouth620\bench\site.npz')['002']
lay = {c.name: (ar(c.one('MappingInformationType')) if any(k.name == 'MappingInformationType' for k in c.kids) else None) for c in g.kids if c.name.startswith('LayerElement')}
mats = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))); NT = np.asarray(ar(g.one('LayerElementNormal').one('Normals'))).reshape(-1, 3)
east = [i for i in range(len(T)) if np.allclose(PT[i][:, 0], 12.5, atol=1e-3)]
models = [K.value(n.props[1]) for n in objs.kids if n.name == 'Model']; matn = [K.value(n.props[1]) for n in objs.kids if n.name == 'Material']
rep = {'sha256': sha, 'triangles': int(len(T)), 'allTriangles': bool(tri), 'npzMaxDiffM': float(np.abs(S - PT).max()), 'layers': {k: (v.decode() if isinstance(v, bytes) else v) for k, v in lay.items()},
       'materials': [m.decode(errors='replace') for m in matn], 'models': [m.decode(errors='replace') for m in models], 'eastFaceTris': east,
       'eastFace': [{'i': i, 'mat': int(mats[i]) if len(mats) > 1 else int(mats[0]), 'pts': PT[i].round(3).tolist()} for i in east]}
json.dump(rep, open(OUT, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k != 'eastFace'}, indent=0)[:1500]); [print(e) for e in rep['eastFace']]
