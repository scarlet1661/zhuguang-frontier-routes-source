# MAIN711 central berth floor panels (Claude): design-berth-floor-panels-p0.building (README written separately is kept) + sources + per-line
# visible pixel counts + SHA256SUMS. Usage: python d1_package.py <work dir> <pkg.building dir> <baseline png> <W10 BC> <W10 ORM> <bridge obj> <site npz>
import sys, os, shutil, hashlib, json, math
import numpy as np
sys.dont_write_bytecode = True
WK, PK, BASE, BC, ORM, BOBJ, SITE = sys.argv[1:8]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'o\design-720.png', r'views\design-720.png'); cp('plan.png', r'views\layout-plan.png')
cp('layout.json', r'data\layout.json'); cp('dimensions.json', r'data\dimensions.json'); cp(r'o\floor.json', r'data\floor-report.json'); cp('check.json', r'data\read-check.json')
for f in ('a0_scene.py', 'a2_seams.py', 'b1_floor_bl.py', 'c1_check.py', 'c2_plan.py', 'd1_package.py'): cp(f, 'source\\' + f)
# visible pixels per new line family (full pad pixels whose centre lies within 0.15 m of the line)
LAY = json.load(open(os.path.join(WK, 'layout.json'), encoding='utf-8')); M = np.load(os.path.join(WK, 'o', 'maps.npz')); full = (M['cnt'] >= 16) & ~M['masked']
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ys, xs = np.nonzero(full)
d = F_[None] + R_[None] * ((xs + .5 - 640) / f)[:, None] - U_[None] * ((ys + .5 - 360) / f)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]
t = (-1.65 - E[2]) / d[:, 2]; x = E[0] + d[:, 0] * t; y = E[1] + d[:, 1] * t; YB = LAY['service']['innerEdgeY']; sp = LAY['splice']; br = np.abs(y) < YB; sv = ~br
fam = {'bearingCrossJoints_x+-31.6_+-63.2': br & (np.min(np.abs(x[:, None] - np.array([-63.2, -31.6, 31.6, 63.2])[None]), 1) < 0.15),
       'bearingLongJoint_y0': br & (np.abs(y) < 0.15), 'serviceInnerEdge_y+-47.5': np.abs(np.abs(y) - YB) < 0.15,
       'serviceFrameJoints': sv & (np.min(np.abs(x[:, None] - np.array(LAY['service']['xJoints'])[None]), 1) < 0.15),
       'spliceStrapEdges_x+-0.6': np.min(np.abs(x[:, None] - np.array([sp['x'] - sp['halfWidth'], sp['x'] + sp['halfWidth']])[None]), 1) < 0.15}
vis = {k: {'px': int(m.sum()), 'screenBox': [int(xs[m].min()), int(ys[m].min()), int(xs[m].max()), int(ys[m].max())] if m.any() else None} for k, m in fam.items()}
src = {'baseline720': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Bench706/baseline/720/berth-wide.png', 'sha256': sha(BASE)},
       'w10DeckBC': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1/candidate-decks-p0/textures/T_W10_Deck_BC.png', 'sha256': sha(BC)},
       'w10DeckORM': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1/candidate-decks-p0/textures/T_W10_Deck_ORM.png', 'sha256': sha(ORM)},
       'bridgeOBJ': {'path': 'Starship-Unreal-Lab/Automation/Evidence/BinBridge637/ore-bin-bridge.obj', 'sha256': sha(BOBJ)},
       'siteNpz': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Mouth620/bench/site.npz', 'sha256': sha(SITE)},
       'padMaterialScript': 'Starship-Unreal-Lab/Tools/Surface577/native_pad_material.py (M_W14_Berth: Engine Cube top UV x (140/24, 120/24), W10 BC / ORM, Tint 0.5)',
       'padRuntime': 'Plugins/WayfarerRuntime/.../WayfarerOuterPorts.cpp: Pad visual = Engine Cube 14000 x 12000 x 50 cm at z -190; MI_W14_Berth only for belt_mine; markings y +-5700 cm, 13600 x 70 x 2 cm, slot 3',
       'supports': 'site.npz pad577/baseN|S: |y| 47.5-58.5, |x| <= 64.5, frames 1.2 m wide at x 0, +-15.8, +-31.6, +-47.4, +-63.2'}
json.dump({'visibleLinePixels': vis, 'sources': src}, open(os.path.join(PK, 'data', 'sources-and-visibility.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for fn in fs:
        if fn != 'SHA256SUMS.txt': p = os.path.join(r, fn); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), json.dumps(vis))
