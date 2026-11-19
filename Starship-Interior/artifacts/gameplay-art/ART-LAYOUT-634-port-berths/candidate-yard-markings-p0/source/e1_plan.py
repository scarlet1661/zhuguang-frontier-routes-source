# MAIN640 plan view (top-down, mine_surface root, UE metres): installed markings (source FBX), the new marking FBX, the MAIN634 photo camera's view
# wedge (why 03 is not in the photo) and - backup - the installed 雪鸮 C-03 footprints from Content/Vessels/C03/bindings.json:
#   parked  = outerSkin (hull) outline;  loading = parked + cargo doors (t1) + cargo lift carriage / platform (t1) + the three lift ramp flaps
#   (platform t1 @ ramp key t1) + airlock stair (t1, listed separately: boarding, not cargo).
# Ship placement: ship origin = mine_surface root origin, yaw 0 (nose +x) - the surface port puts the pad contact at the root (WayfarerSurfacePort.cpp
# ConfigureSurfaceHull) and the docked flight state has yaw 0 (Session373 seed: flight.dock mine_surface, yaw 0). Stated, not engine-verified.
# Usage: python e1_plan.py <work dir>
import os, sys, json, math, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
WD = sys.argv[1]; ar = lambda nd: K.value(nd.props[0]); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; SRC = os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData', 'SurfacePorts162', 'AGP005B', 'fbx'); BIND = os.path.join(GAME, 'Starship-Unreal-Lab', 'Content', 'Vessels', 'C03', 'bindings.json')
PKG = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-LAYOUT-634-port-berths', 'discussion-p0'); POSE = json.load(open(os.path.join(PKG, 'data', 'pose.json')))
REP = json.load(open(os.path.join(WD, 'data', 'build-report.json'), encoding='utf-8')); FB = os.path.join(WD, 'fbx', REP['fbx']['name'] + '.fbx')
def load(p):
    d = K.read(p); g = [x for x in [t for t in d['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3) * np.array([1, -1, 1.0]); Pv = ar(g.one('PolygonVertexIndex')); M = ar(g.one('LayerElementMaterial').one('Materials')); polys = []; cur = []
    for i in Pv:
        if i < 0: cur.append(-i - 1); polys.append(cur); cur = []
        else: cur.append(int(i))
    return V, polys, M
def hull2d(pts):
    pts = sorted(set((round(float(x), 3), round(float(y), 3)) for x, y in pts))
    if len(pts) < 3: return pts
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
# ---------------------------------------------------------------- C-03 footprints (ship-local cm -> site m, yaw 0, origin at the root)
B = json.load(open(BIND, encoding='utf-8')); SC = B['scene']; assert SC['vessel'] == 'snowowl_c03'
SK = np.array(SC['outerSkin']['vertices'], float); HULL = hull2d(SK[:, :2] / 100.0)
mech = {m['id']: m for m in SC['mechanisms']}; joint = {j['id']: j for j in SC['jointMechanisms']}
def T(m): return np.array(m, float)
def conv(part): return [np.array(c['vertices'], float) for c in SC['convex'] if c.get('part') == part]
def xf(Mx, P): return (np.c_[P, np.ones(len(P))] @ Mx.T)[:, :3]
FOOT = {}
for door, mid in (('SM_C03_CargoDoor_Aft', 'cargo_door_aft'), ('SM_C03_CargoDoor_Fore', 'cargo_door_fore')):
    Mx = T(mech[mid]['partTransforms'][door]['t1']); FOOT[door] = hull2d(np.vstack([xf(Mx, c) for c in conv(door)])[:, :2] / 100.0)
L = mech['cargo_lift']['partTransforms']; Mp = T(L['SM_C03_CargoLift_Platform']['t1']); Mc = T(L['SM_C03_CargoLift_Carriage']['t1'])
FOOT['SM_C03_CargoLift_Carriage'] = hull2d(np.vstack([xf(Mc, c) for c in conv('SM_C03_CargoLift_Carriage')])[:, :2] / 100.0)
plat = np.vstack([xf(Mp, c) for c in conv('SM_C03_CargoLift_Platform')]); FOOT['SM_C03_CargoLift_Platform'] = hull2d(plat[:, :2] / 100.0)
RAMPZ = {}
for jid, part in (('lift_ramp_fore', 'SM_C03_CargoLift_RampFore'), ('lift_ramp_aft', 'SM_C03_CargoLift_RampAft'), ('lift_ramp_ground', 'SM_C03_CargoLift_RampGround')):
    keys = joint[jid]['parts'][0]['keys']; k1 = [k for k in keys if abs(k['t'] - 1.0) < 1e-9][0]; Mr = Mp @ T(k1['matrix'])
    P = np.vstack([xf(Mr, c) for c in conv(part)]); FOOT[part] = hull2d(P[:, :2] / 100.0); RAMPZ[part] = [round(float(P[:, 2].min()), 1), round(float(P[:, 2].max()), 1)]
for part in ('SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'):
    Mx = T(mech['airlock_stair']['partTransforms'][part]['t1']); FOOT[part] = hull2d(np.vstack([xf(Mx, c) for c in conv(part)])[:, :2] / 100.0)
SANITY = {'hullLengthM': round(float(SK[:, 0].max() - SK[:, 0].min()) / 100, 3), 'hullWidthM': round(float(SK[:, 1].max() - SK[:, 1].min()) / 100, 3), 'hullXRangeM': [round(float(SK[:, 0].min()) / 100, 3), round(float(SK[:, 0].max()) / 100, 3)],
          'hullYRangeM': [round(float(SK[:, 1].min()) / 100, 3), round(float(SK[:, 1].max()) / 100, 3)], 'platformT1ZcmRange': [round(float(plat[:, 2].min()), 1), round(float(plat[:, 2].max()), 1)], 'rampT1ZcmRange': RAMPZ, 'shipGroundZcm': -260}
LOAD = [p for k in FOOT if not k.startswith('SM_C03_AirlockStair') for p in FOOT[k]]; LOADHULL = hull2d(list(HULL) + LOAD)
ext = lambda poly_: [round(min(p[0] for p in poly_), 2), round(max(p[0] for p in poly_), 2), round(min(p[1] for p in poly_), 2), round(max(p[1] for p in poly_), 2)]
# ---------------------------------------------------------------- plan
S = 5.0; X0, X1, Y0, Y1 = -76, 76, -40, 66; W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (W, H), (70, 71, 73)); d = ImageDraw.Draw(im, 'RGBA'); P_ = lambda x, y: ((x - X0) * S, (y - Y0) * S)
EX = {0: (226, 172, 32), 1: (230, 230, 222), 2: (255, 150, 40)}
d.rectangle([P_(-70.23, -60.23), P_(70.23, 60.23)], outline=(205, 205, 205), width=3)
for n in ('PadMarkings', 'CargoGuide', 'WalkGuide'):
    V, polys, M = load(os.path.join(SRC, 'SM_AGP005B_%s.fbx' % n)); mats = {'CargoGuide': {0: (226, 172, 32), 1: (34, 34, 33), 2: (230, 230, 222)}, 'WalkGuide': {0: (40, 182, 170), 1: (230, 230, 222)}}.get(n, EX)
    for q, m in zip(polys, M): d.polygon([P_(*V[i][:2]) for i in q], fill=mats[int(m)])
V, polys, M = load(FB)
for q, m in zip(polys, M): d.polygon([P_(*V[i][:2]) for i in q], fill=EX[int(m)])
d.ellipse([P_(5.2 - 0.6, 12.0 - 0.6), P_(5.2 + 0.6, 12.0 + 0.6)], fill=(226, 172, 32))
# photo camera wedge (ground intersection of the horizontal FOV, 0..90 m)
par = np.array(POSE['fixedEye']['par']); eye = par[3:6]; yaw = par[0]
for a in (-26, 26):
    th = yaw + math.radians(a); d.line([P_(eye[0], eye[1]), P_(eye[0] + 95 * math.cos(th), eye[1] + 95 * math.sin(th))], fill=(255, 255, 255, 140), width=2)
d.ellipse([P_(eye[0] - 0.8, eye[1] - 0.8), P_(eye[0] + 0.8, eye[1] + 0.8)], fill=(255, 255, 255))
# C-03 footprints
def dashed_poly(pts, col, w=3, on=9, off=6):
    pts = [P_(*p) for p in pts] + [P_(*pts[0])]
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i + 1]); Ln = np.linalg.norm(b - a); t = 0.0
        while t < Ln: s_, e_ = t, min(t + on, Ln); d.line([tuple(a + (b - a) * s_ / Ln), tuple(a + (b - a) * e_ / Ln)], fill=col, width=w); t += on + off
d.polygon([P_(*p) for p in LOADHULL], fill=(255, 120, 60, 45)); dashed_poly(LOADHULL, (255, 140, 80), 3)
for k, poly_ in FOOT.items():
    if not k.startswith('SM_C03_AirlockStair'): d.polygon([P_(*p) for p in poly_], fill=(255, 120, 60, 150))
for k in ('SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'): d.polygon([P_(*p) for p in FOOT[k]], fill=(170, 140, 255, 150))
d.polygon([P_(*p) for p in HULL], fill=(80, 220, 255, 55), outline=(80, 220, 255)); d.line([P_(*p) for p in HULL] + [P_(*HULL[0])], fill=(80, 220, 255), width=3)
f13, f15, f18 = F(13), F(15), F(18)
d.text(P_(-50.0, -12.5), '01 他船装卸位（新）', font=f18, fill=(240, 240, 240)); d.text(P_(-8.5, -12.5), '02 你的泊位（现装）', font=f18, fill=(255, 210, 90)); d.text(P_(33.0, -12.5), '03 装卸位（新）', font=f18, fill=(240, 240, 240))
d.text(P_(-40.0, 39.5), '共用车道 8 m（新）', font=f15, fill=(240, 240, 240)); d.text(P_(4.6, 50.0), '支路 → 护栏 +y 侧（作业场）', font=f15, fill=(240, 240, 240))
d.text(P_(25.5, -25.0), '原图相机', font=f13, fill=(255, 255, 255)); d.text(P_(42.0, -36.5), '03 在原图视野外', font=f13, fill=(255, 255, 255))
d.text(P_(-74, -39), '港坪护栏（实测）', font=f13, fill=(215, 215, 215))
for x in range(-70, 71, 10): d.text(P_(x - 1, Y1 - 3.2), str(x), font=f13, fill=(200, 200, 200))
for m in range(0, 30, 10): d.line([P_(X0 + 4 + m, Y1 - 6), P_(X0 + 14 + m, Y1 - 6)], fill=(255, 255, 255) if m % 20 == 0 else (130, 130, 130), width=5)
d.text(P_(X0 + 4, Y1 - 11), '0        10       20       30 m', font=f13, fill=(255, 255, 255))
SW = W + 30 + 640; sh = Image.new('RGB', (SW, H + 120), (18, 24, 28)); e = ImageDraw.Draw(sh)
e.text((20, 14), '石脊矿港地面标线样段 · 俯视（站点根，UE 米，x 向右 = 船首，向下 = +y 货运侧）', font=F(24), fill=(240, 240, 240))
e.text((20, 52), '黄 = 现装 02 黄线与引导条；白 / 黄虚线 / 琥珀点 = 本版新标线（01、03、车道、支路）；白线楔形 = MAIN634 原图相机视野', font=F(15), fill=(170, 180, 186))
sh.paste(im, (20, 84)); x0 = W + 50; y = 96
def para(t, col=(206, 212, 216), size=15):
    global y
    line = ''
    for ch in t:
        line += ch
        if e.textlength(line, font=F(size)) > 600: e.text((x0, y), line, font=F(size), fill=col); y += size + 8; line = ''
    if line: e.text((x0, y), line, font=F(size), fill=col); y += size + 8
    y += 6
para('备用 · 雪鸮 C-03 占地（已装数据）', (240, 240, 240), 19)
para('青线 = 停妥：船壳外皮俯视轮廓，长 %.2f m、宽 %.2f m（x %.2f…%.2f，y %.2f…%.2f）。02 黄线长 25.71 m，两者不能互作净空依据。' % (SANITY['hullLengthM'], SANITY['hullWidthM'], *SANITY['hullXRangeM'], *SANITY['hullYRangeM']), (120, 225, 255))
para('橙色 = 装卸展开：两扇货门全开（t1）+ 货梯滑出并落地（t1）+ 三块货梯翻板（平台 t1 × 翻板关键帧 t1）。橙虚线 = 停妥与展开的总外包，范围 x %.2f…%.2f、y %.2f…%.2f。' % tuple(ext(LOADHULL)), (255, 160, 110))
para('紫色 = 登船梯展开（t1），属登船不属货运，单列。', (190, 170, 255))
para('发现：雪鸮的货门和货梯在左舷（−y），现装 02 的货运引导条与本版车道在 +y。按偏航 0 停在 02 时，货梯落在开阔的 −y 侧，离引导条最远。这是给工程的停向问题，本版不改。', (255, 220, 150))
para('另：船壳尾部 x −16.85，比 02 黄框尾线（x −13.73）多出 3.12 m，压到现装进近箭头末端（x −16.75）；装卸展开最远到 y −7.48，仍在 02 黄框（y ±7.72）以内。01 / 03 编号朝 −y 开阔侧书写，俯视里看是倒字。', (255, 220, 150))
para('停船位姿按现装地表港：船体原点 = 站点根原点、偏航 0（WayfarerSurfacePort.cpp 的落坪接触在根下；Session373 停靠状态 yaw 0）。未在引擎内实拍核对。起落架脚垫在船壳轮廓以内，未单列。', (170, 180, 186), 14)
para('来源：Content/Vessels/C03/bindings.json（%s…）scene.outerSkin / convex / mechanisms / jointMechanisms。' % sha(BIND)[:12], (150, 160, 166), 13)
sh.save(os.path.join(WD, 'plan_top_720.png'))
OUT = {'task': 'MAIN640 plan + backup', 'shipPlacement': {'originSiteM': [0, 0], 'yawDeg': 0, 'basis': 'WayfarerSurfacePort.cpp ConfigureSurfaceHull (pad contact under the root); Session373 seed flight {dock mine_surface, yaw 0}; not engine-verified'},
       'source': {'path': 'Starship-Unreal-Lab/Content/Vessels/C03/bindings.json', 'sha256': sha(BIND), 'fields': ['scene.outerSkin', 'scene.convex', 'scene.mechanisms (cargo_door_aft / cargo_door_fore / cargo_lift / airlock_stair partTransforms t1)', 'scene.jointMechanisms (lift_ramp_* keys t1, parented to the platform)']},
       'sanity': SANITY, 'parkedHullOutlineSiteM': HULL, 'parkedExtentSiteM': ext(HULL), 'loadingEnvelopeSiteM': LOADHULL, 'loadingExtentSiteM': ext(LOADHULL),
       'loadingPartsSiteM': {k: {'extent': ext(v), 'outline': v} for k, v in FOOT.items()}, 'paintedBox02LengthM': 25.71,
       'notIncluded': ['gear pads (inside the hull outline)', 'swept volumes during motion (only end states)', 'any other ship type'], 'photoCamera': {'eyeSiteM': eye.tolist(), 'yawDeg': round(math.degrees(yaw), 2), 'hFovDeg': 52}}
json.dump(OUT, open(os.path.join(WD, 'data', 'c03-footprint.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({'sanity': SANITY, 'parked': ext(HULL), 'loading': ext(LOADHULL), 'parts': {k: ext(v) for k, v in FOOT.items()}}, ensure_ascii=False))
