# MAIN643-request (user, 2026-11-18): plan-only check whether 雪鸮 C-03 can load / unload at 石脊 02 inside the existing fence.
# Inputs (read only): frozen candidate-yard-markings-p0 (FBX polygons + data/c03-footprint.json), installed AGP005B source FBX (02 markings),
# Content/Vessels/C03/bindings.json (heights of belly, open doors, lift, gear pads). Site frame = mine_surface root, UE metres, x = ship nose,
# +y = cargo-strip side; plan drawn with x to the right and +y down (UE top view). "East fence" = the +x fence (right on the plan) - assumption.
# Usage: python b1_route.py <out dir>
import os, sys, json, math, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
OUT = sys.argv[1]; ar = lambda nd: K.value(nd.props[0]); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); CAND = os.path.join(GA, 'ART-LAYOUT-634-port-berths', 'candidate-yard-markings-p0')
assert sha(os.path.join(CAND, 'SHA256SUMS.txt')).startswith('305a31afccb3')
SRC = os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData', 'SurfacePorts162', 'AGP005B', 'fbx'); BIND = os.path.join(GAME, 'Starship-Unreal-Lab', 'Content', 'Vessels', 'C03', 'bindings.json')
C3 = json.load(open(os.path.join(CAND, 'data', 'c03-footprint.json'), encoding='utf-8')); BR = json.load(open(os.path.join(CAND, 'data', 'build-report.json'), encoding='utf-8'))
SC = json.load(open(BIND, encoding='utf-8'))['scene']; SK = np.array(SC['outerSkin']['vertices'], float); MECH = {m['id']: m for m in SC['mechanisms']}
G0 = -260.0                                                                                       # ship-local ground (cm): lift platform / ramps / gear pads rest on it
HEIGHTS = {'bellyAboveGroundM': round((SK[:, 2].min() - G0) / 100, 2), 'openCargoDoorsLowestAboveGroundM': round((min(MECH[k]['bounds'][p]['endBounds']['min'][2] for k, p in (('cargo_door_aft', 'SM_C03_CargoDoor_Aft'), ('cargo_door_fore', 'SM_C03_CargoDoor_Fore'))) - G0) / 100, 2),
           'liftPlatformTopAboveGroundM': round((MECH['cargo_lift']['bounds']['SM_C03_CargoLift_Platform']['endBounds']['max'][2] - G0) / 100, 2)}
PADS = {}
for p in ('SM_C03_Gear_Nose_Pad', 'SM_C03_Gear_MainRight_Pad', 'SM_C03_Gear_MainLeft_Pad'):
    V = np.vstack([np.array(c['vertices'], float) for c in SC['convex'] if c.get('part') == p]); assert abs(V[:, 2].min() - G0) < 1e-6   # rest pose = gear down on the ground
    PADS[p] = [round(V[:, 0].min() / 100, 2), round(V[:, 0].max() / 100, 2), round(V[:, 1].min() / 100, 2), round(V[:, 1].max() / 100, 2)]
def load(p):
    d = K.read(p); g = [x for x in [t for t in d['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3) * np.array([1, -1, 1.0]); Pv = ar(g.one('PolygonVertexIndex')); M = ar(g.one('LayerElementMaterial').one('Materials')); polys = []; cur = []
    for i in Pv:
        if i < 0: cur.append(-i - 1); polys.append(cur); cur = []
        else: cur.append(int(i))
    return V, polys, M
# ---------------------------------------------------------------- facts (site m)
HULL = C3['parkedHullOutlineSiteM']; HX = C3['parkedExtentSiteM']; LP = C3['loadingPartsSiteM']
PLAT = LP['SM_C03_CargoLift_Platform']['extent']; RG = LP['SM_C03_CargoLift_RampGround']['extent']; RF = LP['SM_C03_CargoLift_RampFore']['extent']; RA = LP['SM_C03_CargoLift_RampAft']['extent']
LAY = BR['layoutUeM']; HL = LAY['bayHalfLength']; B01 = LAY['bayCentresX']['01'] + HL; B03 = LAY['bayCentresX']['03'] - HL; LANE = LAY['lane']; FENCE = (-70.23, 70.23, -60.23, 60.23)
AFT = (B01, HX[0]); BOW = (HX[1], B03); AFTW = round(AFT[1] - AFT[0], 2); BOWW = round(BOW[1] - BOW[0], 2)
xa, xb = (AFT[0] + AFT[1]) / 2, (BOW[0] + BOW[1]) / 2; liftx = (PLAT[0] + PLAT[1]) / 2; yS = round(RG[2] - 2.5, 2)          # run 2.5 m south of the ground ramp
ROUTE = [(0.0, LANE[2]), (0.0, 9.0), (xa, 9.0), (xa, yS), (liftx, yS), (liftx, RG[2]), (liftx, yS), (xb, yS), (xb, LANE[2])]
seg = lambda pts: sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
LEN = {'laneToLift': round(seg(ROUTE[:6]), 1), 'liftToLane': round(seg(ROUTE[5:]), 1)}
DIST = {'liftToEastFenceM': round(FENCE[1] - PLAT[1], 2), 'liftToSouthFenceM(-y)': round(RG[2] - FENCE[2], 2), 'bowRouteToEastFenceM': round(FENCE[1] - xb, 2), 'liftToLaneStraightM': round(LANE[2] - RG[2], 2),
        'stairFootIntoStripM': round(1.6 - C3['loadingPartsSiteM']['SM_C03_AirlockStair_Lower']['extent'][0], 2), 'routeTurnToStairFootM': round(9.0 - C3['loadingPartsSiteM']['SM_C03_AirlockStair_Lower']['extent'][3], 2)}
NARROW = [{'where': '货梯翻板（接口）', 'widthM': round(PLAT[1] - PLAT[0], 2), 'note': '着地翻板与平台同宽，搬运车宽度须小于它'},
          {'where': '02 货运引导条', 'widthM': 3.2, 'note': '路线从车道进 02 引导条口，单向使用；登船梯脚压进它 0.45 m'},
          {'where': '船尾 ↔ 01 框（尾侧通道）', 'widthM': AFTW, 'note': '船壳尾端 x %.2f 到 01 框东边 x %.2f' % (AFT[1], AFT[0])},
          {'where': '船首 ↔ 03 框（首侧通道）', 'widthM': BOWW, 'note': '船壳首端 x %.2f 到 03 框西边 x %.2f' % (BOW[0], BOW[1])}]
# ---------------------------------------------------------------- plan
S = 7.0; X0, X1, Y0, Y1 = -62, 76, -64, 64; W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (W, H), (70, 71, 73)); d = ImageDraw.Draw(im, 'RGBA'); P = lambda x, y: ((x - X0) * S, (y - Y0) * S)
d.rectangle([P(FENCE[0], FENCE[2]), P(FENCE[1], FENCE[3])], outline=(200, 200, 200), width=3); d.line([P(FENCE[1], FENCE[2]), P(FENCE[1], FENCE[3])], fill=(255, 90, 90), width=7)
EX = {0: (226, 172, 32), 1: (230, 230, 222), 2: (255, 150, 40)}
for n in ('PadMarkings', 'CargoGuide', 'WalkGuide'):
    V, polys, M = load(os.path.join(SRC, 'SM_AGP005B_%s.fbx' % n)); mats = {'CargoGuide': {0: (226, 172, 32), 1: (34, 34, 33), 2: (230, 230, 222)}, 'WalkGuide': {0: (40, 182, 170), 1: (230, 230, 222)}}.get(n, EX)
    for q, m in zip(polys, M): d.polygon([P(*V[i][:2]) for i in q], fill=mats[int(m)] + (150,))
V, polys, M = load(os.path.join(CAND, 'fbx', BR['fbx']['name'] + '.fbx'))
for q, m in zip(polys, M): d.polygon([P(*V[i][:2]) for i in q], fill=EX[int(m)] + (130,))
d.rectangle([P(5.2 - 0.35, 12.0 - 0.4), P(5.2 + 0.35, 12.0 + 0.4)], fill=(226, 172, 32))
d.polygon([P(*p) for p in HULL], fill=(80, 220, 255, 60)); d.line([P(*p) for p in HULL] + [P(*HULL[0])], fill=(80, 220, 255), width=3)
for k, e in PADS.items(): d.rectangle([P(e[0], e[2]), P(e[1], e[3])], fill=(20, 20, 20))
for k in ('SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore'): d.line([P(*p) for p in LP[k]['outline']] + [P(*LP[k]['outline'][0])], fill=(255, 160, 110), width=2)
for k in ('SM_C03_CargoLift_Platform', 'SM_C03_CargoLift_RampGround', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampAft'): d.polygon([P(*p) for p in LP[k]['outline']], fill=(255, 110, 40))
for k in ('SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'): d.polygon([P(*p) for p in LP[k]['outline']], fill=(170, 140, 255, 200))
# route
RT = [P(*p) for p in ROUTE]; d.line(RT, fill=(80, 235, 120), width=5, joint='curve')
def arrowhead(a, b, col=(80, 235, 120)):
    a, b = np.array(P(*a)), np.array(P(*b)); u = (b - a) / np.linalg.norm(b - a); m = (a + b) / 2; v = np.array([-u[1], u[0]])
    d.polygon([tuple(m + u * 10), tuple(m - u * 8 + v * 8), tuple(m - u * 8 - v * 8)], fill=col)
for i in range(len(ROUTE) - 1):
    if math.dist(ROUTE[i], ROUTE[i + 1]) > 6: arrowhead(ROUTE[i], ROUTE[i + 1])
f13, f15, f17 = F(14), F(16), F(18)
def dimx(x0, x1, y, txt, col=(255, 255, 255), dy=-24):
    d.line([P(x0, y), P(x1, y)], fill=col, width=2)
    for x in (x0, x1): d.line([P(x, y - 1.2), P(x, y + 1.2)], fill=col, width=2)
    w = d.textlength(txt, font=f15); cx = (P(x0, y)[0] + P(x1, y)[0]) / 2; d.rectangle([cx - w / 2 - 4, P(0, y)[1] + dy - 2, cx + w / 2 + 4, P(0, y)[1] + dy + 20], fill=(18, 24, 28, 220)); d.text((cx - w / 2, P(0, y)[1] + dy), txt, font=f15, fill=col)
def dimy(x, y0, y1, txt, col=(255, 255, 255)):
    d.line([P(x, y0), P(x, y1)], fill=col, width=2)
    for y in (y0, y1): d.line([P(x - 1.2, y), P(x + 1.2, y)], fill=col, width=2)
    d.text((P(x, 0)[0] + 8, (P(0, y0)[1] + P(0, y1)[1]) / 2 - 10), txt, font=f15, fill=col)
dimx(AFT[0], AFT[1], -20.0, '尾侧通道 %.2f m' % AFTW, (120, 255, 160)); dimx(BOW[0], BOW[1], -20.0, '首侧通道 %.2f m' % BOWW, (120, 255, 160))
dimx(PLAT[0], PLAT[1], RG[2] - 5.5, '货梯落点（平台 + 三块翻板着地）· 接口 %.1f m（最窄）' % (PLAT[1] - PLAT[0]), (255, 170, 120), -24)
dimy(-36.0, LANE[2], LANE[3], '车道 8 m', (240, 240, 240)); dimx(xb + 2, FENCE[1], 44.0, '首侧路线 → 东侧护栏 %.1f m' % DIST['bowRouteToEastFenceM'], (255, 140, 140))
dimy(liftx - 3.0, FENCE[2], RG[2] - 14.0, '货梯 → −y 护栏 %.1f m' % DIST['liftToSouthFenceM(-y)'], (220, 220, 220))
d.text(P(-15.5, -1.2), '雪鸮停妥 28.85 × 11.84 m', font=f15, fill=(150, 235, 255)); d.text(P(-58, 39.0), '共用车道（本版标线）', font=f15, fill=(240, 240, 240))
d.text(P(-46, -13.0), '01', font=F(26), fill=(255, 255, 255)); d.text(P(38, -13.0), '03', font=F(26), fill=(255, 255, 255)); d.text(P(FENCE[1] - 12.5, -40), '东侧护栏', font=f17, fill=(255, 120, 120))
d.text(P(xa - 6.0, 16.0), '去：车道 → 02 引导条 →\n船尾 → 货梯', font=f13, fill=(120, 255, 160)); d.text(P(xb + 1.5, 16.0), '回：货梯 → 船首 → 车道', font=f13, fill=(120, 255, 160))
for m in range(0, 30, 10): d.line([P(X0 + 3 + m, Y1 - 3), P(X0 + 13 + m, Y1 - 3)], fill=(255, 255, 255) if m % 20 == 0 else (130, 130, 130), width=6)
d.text(P(X0 + 3, Y1 - 7.5), '0          10          20          30 m', font=f13, fill=(255, 255, 255))
# sheet
SW = W + 40 + 700; SH = max(H, 900) + 110; sh = Image.new('RGB', (SW, SH), (18, 24, 28)); e = ImageDraw.Draw(sh)
e.text((20, 14), '石脊 02 · 雪鸮 C-03 装卸平面判断（现有停向，护栏内）', font=F(26), fill=(240, 240, 240))
e.text((20, 54), '俯视，站点根 UE 米：x 向右 = 船首，向下 = +y（车道侧）；"东侧护栏" 按图右侧（+x）理解。只做平面分析，不改模型、标线、护栏、碰撞、停泊逻辑', font=F(15), fill=(170, 180, 186))
sh.paste(im, (20, 90)); x0 = W + 50; y = 100
def para(t, col=(206, 212, 216), size=16, gap=8):
    global y
    line = ''
    for ch in t:
        if ch == '\n': e.text((x0, y), line, font=F(size), fill=col); y += size + 8; line = ''; continue
        line += ch
        if e.textlength(line, font=F(size)) > 660: e.text((x0, y), line, font=F(size), fill=col); y += size + 8; line = ''
    if line: e.text((x0, y), line, font=F(size), fill=col); y += size + 8
    y += gap
para('建议：保留现有停向。', (120, 255, 160), 22, 4)
para('依据：按已装数据，搬运车可以从车道进 02 引导条，绕船尾（通道 %.2f m）到左舷货梯，再绕船首（通道 %.2f m）回车道。全程在护栏内，不进 01 / 03 框；最窄处是货梯接口 %.1f m。去程 %.1f m，回程 %.1f m。能否转过弯取决于搬运车尺寸和转弯半径，待工程确认。' % (AFTW, BOWW, PLAT[1] - PLAT[0], LEN['laneToLift'], LEN['liftToLane']), (230, 236, 240), 16, 14)
para('最窄处（由窄到宽）', (240, 240, 240), 18, 2)
for n in NARROW: para('· %s：%.2f m —— %s' % (n['where'], n['widthM'], n['note']), (206, 212, 216), 15, 0)
y += 12; para('地面上的障碍（来自 bindings.json）', (240, 240, 240), 18, 2)
para('· 船壳俯视轮廓按障碍处理：船腹最低处离地 %.2f m，搬运车不从船下穿。\n· 起落架三只脚垫落在船壳轮廓内（黑块）。\n· 两扇货门全开后在头顶，最低处离地 %.2f m，不占地面（橙线只示位置）。\n· 货梯平台与三块翻板着地，平台面离地 %.2f m；着地翻板朝 −y。\n· 登船梯（紫）落在 +y 侧，梯脚压进 02 引导条 %.2f m；路线在 y 9 处转向，离梯脚 %.2f m，与上下船的人共用这一段。' % (HEIGHTS['bellyAboveGroundM'], HEIGHTS['openCargoDoorsLowestAboveGroundM'], HEIGHTS['liftPlatformTopAboveGroundM'], DIST['stairFootIntoStripM'], DIST['routeTurnToStairFootM']), (206, 212, 216), 15, 12)
para('待工程确认', (255, 200, 120), 18, 2)
para('· 搬运车转弯半径（无实测值）：两条绕船通道 ≥ %.2f m，转弯直径不超过这个宽度就能绕过；车道 8 m 宽，车道与引导条、通道之间的转角也受它限制。\n· 搬运车宽 / 长（须小于货梯接口 %.1f m）。\n· 车道近边在船尾、船首通道口没有画开口；本版标线不改。\n· 停船位姿按站点原点、偏航 0 推定，未实拍核对。' % (AFTW, PLAT[1] - PLAT[0]), (230, 210, 170), 15, 12)
para('未比较反向停靠：现有停向在平面上走得通，按要求不展开备选。', (170, 180, 186), 14, 4)
para('数据：candidate-yard-markings-p0（305a31af…）的 c03-footprint.json 与标线 FBX；Content/Vessels/C03/bindings.json（%s…）；AGP005B 源 FBX。' % sha(BIND)[:12], (150, 160, 166), 13, 0)
sh.save(os.path.join(OUT, 'c03-loading-plan.png'))
REC = {'task': 'user request 2026-11-18 (after MAIN640): can C-03 load / unload at 石脊 02 inside the fence', 'heading': 'existing (yaw 0, nose +x), as in c03-footprint.json', 'recommendation': 'keep the existing heading',
       'sources': {'candidate': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-LAYOUT-634-port-berths/candidate-yard-markings-p0', 'sha256sums': sha(os.path.join(CAND, 'SHA256SUMS.txt'))}, 'bindings': {'path': 'Starship-Unreal-Lab/Content/Vessels/C03/bindings.json', 'sha256': sha(BIND)}},
       'heights': HEIGHTS, 'gearPadsSiteM': PADS, 'liftSiteM': {'platform': PLAT, 'rampGround': RG, 'rampFore': RF, 'rampAft': RA}, 'routeSiteM': ROUTE, 'routeLengthM': LEN, 'narrowest': NARROW, 'distancesM': DIST,
       'eastFence': 'x = +70.23 (right on the plan) - assumption, the site has no compass', 'pendingEngineering': ['cart turning radius (no measured value)', 'cart width / length (must be under the %.1f m lift interface)' % (PLAT[1] - PLAT[0]), 'no painted opening in the lane near edge at the two passages (markings not changed)', 'parking pose assumed (site origin, yaw 0), not captured'],
       'notDone': ['reverse heading not compared: the existing heading passes in plan', 'no model, marking, fence, collision or parking-logic change', 'no capture (Codex owns 720p / 1080p)']}
json.dump(REC, open(os.path.join(OUT, 'c03-loading-analysis.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({'heights': HEIGHTS, 'aft': AFTW, 'bow': BOWW, 'len': LEN, 'dist': DIST, 'lift': PLAT, 'rampG': RG, 'size': sh.size}, ensure_ascii=False))
