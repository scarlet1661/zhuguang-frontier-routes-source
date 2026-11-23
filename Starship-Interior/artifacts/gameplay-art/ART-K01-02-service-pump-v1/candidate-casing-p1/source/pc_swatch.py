# pump casing p1: pick uniform swatches in the installed MAIN590 pump atlas (T_K0102_Pump_BC / ORM) for paint / dark steel / machined metal,
# from the UV0 of the installed casing (part_01700) and body (part_01693) LOD0, so the new casing reuses MI_K0102_Pump unchanged.
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fbx_raw import model_mesh
P0 = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-K01-02-service-pump-v1\candidate-p0'
BC = np.asarray(Image.open(os.path.join(P0, 'textures', 'T_K0102_Pump_BC.png')).convert('RGB')).astype(float)
ORM = np.asarray(Image.open(os.path.join(P0, 'textures', 'T_K0102_Pump_ORM.png')).convert('RGB')).astype(float)
H, W = BC.shape[:2]
def faces(name):
    m = model_mesh(os.path.join(P0, 'fbx', name + '.fbx'), name); uv = np.array(m['uvs']['UVMap']); k = 0; out = []
    for f in m['polygons']: out.append(uv[k:k + len(f)].mean(0)); k += len(f)
    return np.array(out)
cand = {}
for nm in ('SM_K0102_ServiceMesh_1697_PumpCasing_LOD0', 'SM_K0102_ServiceMesh_1690_PumpBody_LOD0'):
    try: cand[nm] = faces(nm)
    except Exception as e: print('skip', nm, e)
def px(u, v): return int(min(W - 1, max(0, u * W))), int(min(H - 1, max(0, (1 - v) * H)))
rows = []
for nm, C in cand.items():
    for u, v in C:
        x, y = px(u, v); r = 4
        win = BC[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3); wo = ORM[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3)
        rows.append({'part': nm, 'uv': [float(u), float(v)], 'xy': [x, y], 'bc': win.mean(0).round(1).tolist(), 'std': float(win.std(0).max()), 'orm': wo.mean(0).round(1).tolist(), 'ormStd': float(wo.std(0).max())})
def pick(test):
    good = [r for r in rows if test(r) and r['std'] < 1.5 and r['ormStd'] < 3]
    good.sort(key=lambda r: (r['std'] + r['ormStd'], -r['orm'][0])); return good[0] if good else None
lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
paint = pick(lambda r: 'Casing' in r['part'] and r['bc'][1] > r['bc'][0] + 8 and r['orm'][2] < 40 and r['orm'][0] > 200)
dark = pick(lambda r: lum(r['bc']) < 60 and r['orm'][0] > 120)
print('dark candidates', sorted([(round(r['orm'][0]), r['bc'], round(r['std'],1), r['part'][17:31]) for r in rows if lum(r['bc']) < 70], key=lambda q: -q[0])[:8])
metal = pick(lambda r: 'Body' in r['part'] and r['orm'][2] > 150 and r['orm'][0] > 200)
res = {'paint': paint, 'darkSteel': dark, 'machined': metal, 'atlas': [W, H]}
json.dump(res, open(os.path.join(HERE, 'swatches.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
