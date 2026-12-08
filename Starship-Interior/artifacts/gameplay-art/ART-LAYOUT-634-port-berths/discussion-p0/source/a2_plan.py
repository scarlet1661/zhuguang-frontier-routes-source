# MAIN634 measured plan of the installed 石脊 pad (AGP005B source FBX, SourceData/SurfacePorts162): FBX raw metres = (UE.X, -UE.Y, UE.Z) / 100.
# Writes per-material triangles in UE metres (x = UE X = ship nose, y = UE Y = boarding side) to geom.npz and a top-down plan.
import sys, os, json, hashlib, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\SurfacePorts162\AGP005B\fbx'; OUT = sys.argv[1]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
G = {}; SRC = {}
for n in ('PadMarkings', 'CargoGuide', 'WalkGuide', 'Fence', 'ServiceDesk', 'VistaYard'):
    p = os.path.join(D, 'SM_AGP005B_%s.fbx' % n); SRC[n] = sha(p); d = K.read(p); objs = [x for x in d['top'] if x.name == 'Objects'][0]
    g = [x for x in objs.kids if x.name == 'Geometry'][0]; V = ar(g.one('Vertices')).reshape(-1, 3) * np.array([1, -1, 1.0]); P = ar(g.one('PolygonVertexIndex'))
    polys = []; cur = []
    for i in P:
        if i < 0: cur.append(-i - 1); polys.append(cur); cur = []
        else: cur.append(i)
    M = np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
    mats = [str(K.value(m.props[1])).split('\\x00')[0].replace("b'", '') for m in objs.kids if m.name == 'Material']
    if n == 'ServiceDesk': V = V + np.array([5.2, 12.0, -1.655])
    G[n] = {'V': V, 'polys': polys, 'mat': M, 'mats': mats}
np.save(os.path.join(OUT, 'geom.npy'), np.array([G, SRC], dtype=object), allow_pickle=True)
# plan: 6 px / m, x (nose) to the right, y (boarding) down
S = 6.0; X0, X1, Y0, Y1 = -78, 78, -68, 68; W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (W, H), (70, 70, 72)); dr = ImageDraw.Draw(im); px = lambda x, y: ((x - X0) * S, (y - Y0) * S)
COL = {'PaintYellow': (226, 172, 32), 'PaintWhite': (222, 222, 214), 'PaintBlack': (34, 34, 33), 'PaintTeal': (40, 182, 170), 'LampAmber': (255, 140, 20), 'Concrete': (120, 118, 112), 'SteelGalv': (150, 152, 154), 'HazardYellow': (222, 166, 30)}
for n in ('Fence', 'PadMarkings', 'CargoGuide', 'WalkGuide', 'ServiceDesk'):
    g = G[n]
    for k, poly in enumerate(g['polys']):
        mn = g['mats'][g['mat'][k] if len(g['mat']) > 1 else g['mat'][0]]; c = next((v for kk, v in COL.items() if kk in mn), (200, 60, 200))
        if n == 'Fence' and g['V'][poly][:, 2].max() < -1.6 and 'Concrete' in mn: continue
        dr.polygon([px(*g['V'][i][:2]) for i in poly], fill=c)
for x in range(-70, 71, 10): dr.line([px(x, Y0), px(x, Y0 + 1.5)], fill=(255, 255, 255)); dr.text(px(x - 1, Y0 + 2), str(x), fill=(255, 255, 255))
for y in range(-60, 61, 10): dr.line([px(X0, y), px(X0 + 1.5, y)], fill=(255, 255, 255)); dr.text(px(X0 + 2, y - 1), str(y), fill=(255, 255, 255))
im.save(os.path.join(OUT, 'plan_measured.png')); print('plan', W, H, json.dumps({k: v[:12] for k, v in SRC.items()}))
for n in ('PadMarkings', 'CargoGuide'):
    g = G[n]; print(n, 'mats', g['mats'])
