# MAIN711 (Claude): occlusion scene per the engineering receipt Bench706/north-wall710-review.json (E711-01): Mouth620 site.npz with
# foundation574/rock00 replaced by Foreground660 SM_MineRock_Foreground.fbx (ca628594) and belt_mine/north-wall624 SM_NorthMouthGallery.fbx
# (7bd62f66) added; raw cm [y, x, z] / 100 = site m (identity row, origin 0). Polygons fan-triangulated. Usage: python a0_scene.py <site.npz> <out npz>
import sys, os, json, hashlib
import numpy as np
NPZ, OUT = sys.argv[1:3]; sys.dont_write_bytecode = True
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; sys.path.insert(1, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
RV = json.load(open(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Bench706\north-wall710-review.json', encoding='utf-8'))['basis']
def load(path, sha):
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest(); assert h == sha, (path, h)
    d = K.read(path); objs = [n for n in d['top'] if n.name == 'Objects'][0]; out = []
    for g in [n for n in objs.kids if n.name == 'Geometry']:
        V = np.asarray(K.value(g.one('Vertices').props[0])).reshape(-1, 3); P = np.asarray(K.value(g.one('PolygonVertexIndex').props[0])); poly = []
        for i in P:
            if i < 0: poly.append(-i - 1); out.extend([[poly[0], poly[k], poly[k + 1]] for k in range(1, len(poly) - 1)] and [V[[poly[0], poly[k], poly[k + 1]]] for k in range(1, len(poly) - 1)]); poly = []
            else: poly.append(i)
    T = np.array(out, float); return T[..., [1, 0, 2]] / 100.0
S = np.load(NPZ); parts = {k: S[k].astype(float) for k in S.keys() if k != 'foundation574/rock00'}
parts['foundation574/rock00'] = load(RV['foundation574/rock00']['file'], RV['foundation574/rock00']['sha256'])
parts['north-wall624'] = load(RV['north-wall624']['file'], RV['north-wall624']['sha256'])
np.savez_compressed(OUT, **parts); print('SCENE_OK', {k: (len(v), v.reshape(-1, 3).min(0).round(1).tolist(), v.reshape(-1, 3).max(0).round(1).tolist()) for k, v in parts.items() if k in ('foundation574/rock00', 'north-wall624')})
