# ART-OPT-02 candidate-p1 (Claude): review board - A same-camera CPU stills before / after (1080), C 2x crops of both struts with the change
# range drawn on the after still (removed strips red, new struts cyan), B the section as built (cyan) over the approved C numbers (amber,
# dashed) with the reason for the change, D the check summary from data/checks.json and data/raycast.json. Review board, not a player image.
# Usage: python c1_board.py <游戏 root> <candidate dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, C = sys.argv[1:3]
K = json.load(open(os.path.join(C, 'data', 'checks.json'), encoding='utf-8')); G = json.load(open(os.path.join(C, 'data', 'candidate-geometry.json'), encoding='utf-8'))
RC = json.load(open(os.path.join(C, 'data', 'raycast.json'), encoding='utf-8'))['summary']      # this candidate; approved-C evidence probe read below
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
F = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, RED, OK, AMB = (14, 18, 22), (232, 238, 236), (176, 190, 190), (112, 128, 132), (94, 211, 197), (255, 80, 70), (126, 200, 120), (230, 176, 80)
BW = 2200; im = Image.new('RGB', (BW, 2800), BG); d = ImageDraw.Draw(im)
def T(xy, s, w='Regular', px=17, col=INK): d.text(xy, s, font=F(w, px), fill=col)
T((40, 26), 'ART-OPT-02 候选 P1 · 驾驶座两根窗柱换成有深度的窗柱（CPU 候选，未安装；验证标记 false）', 'Medium', 28)
T((40, 68), '只替换 batch_010.fbx / part_01838 的左柱 70–71、右柱 68–69 四面（按顶点位置核对）；其余 102 面、主框、密封条、玻璃、原点、单位、单槽、投影、无碰撞不变。', 'Regular', 17, SUB)
P = lambda n: os.path.join(C, 'previews', n)
b10, a10 = Image.open(P('seat_before_1080.png')).convert('RGB'), Image.open(P('seat_after_1080.png')).convert('RGB')
y = 110
T((40, y), 'A  同机位 CPU 静帧（驾驶座 UE (725, 0, 187)、俯仰 0、水平视角 76°，1920 × 1080；v132 场景，非 Unreal 实机）', 'Medium', 19); y += 34
T((40, y), '换前', 'Medium', 16, DIM); T((1120, y), '换后', 'Medium', 16, ACC); y += 26
im.paste(b10.resize((1040, 585), Image.LANCZOS), (40, y)); im.paste(a10.resize((1040, 585), Image.LANCZOS), (1120, y)); y += 600
EYE = np.array([725.0, 0.0, 187.0]); f = 960 / math.tan(math.radians(38))
def pr(p): return (960 + (p[1] - EYE[1]) / (p[0] - EYE[0]) * f, 540 - (p[2] - EYE[2]) / (p[0] - EYE[0]) * f)
crops = {'left': (150, 360, 470, 790), 'right': (1450, 360, 1770, 790)}
T((40, y), 'C  左右柱 2 倍：换前 / 换后 / 换后加线框（红 = 去掉的平面条，青 = 新柱）', 'Medium', 19); y += 34
TO = np.array([100.0, -100.0, 100.0]); OV = np.array(G['original']['vertices']) * TO; NV = np.array(G['candidate']['vertices']) * TO
x = 40
for side in ('left', 'right'):
    cr = crops[side]; wire = a10.copy(); dw = ImageDraw.Draw(wire)
    for i in G['struts'][side]['removedRawFaces']:
        q = [pr(OV[j]) for j in G['original']['polygons'][i]]; dw.line(q + [q[0]], fill=RED, width=2)
    sgn = -1 if side == 'left' else 1
    for p in G['candidate']['polygons'][102:]:
        tri = NV[p]
        if np.sign(tri[:, 1].mean()) != sgn: continue
        q = [pr(v) for v in tri]; dw.line(q + [q[0]], fill=ACC, width=1)
    for k, src in enumerate((b10, a10, wire)):
        im.paste(src.crop(cr).resize((320, 430), Image.LANCZOS), (x + k * 330, y))
    T((x, y + 436), '%s柱：换前 / 换后 / 线框' % ('左' if side == 'left' else '右'), 'Regular', 15, SUB); x += 1080
y += 480
# ---- B section ----
T((40, y), 'B  截面（从导出的 FBX 量得，单位 cm；上方为挡风玻璃一侧，下方朝驾驶员）', 'Medium', 19); y += 44
E = K['E_newStruts']; sec = G['section_cm']; apr = G['approvedC_cm']; SC = 52.0; cx = 270; cy = y + 50
d.line((cx - 190, cy - 0.4 * SC, cx + 190, cy - 0.4 * SC), fill=(90, 140, 170), width=2); T((cx + 96, cy - 0.4 * SC - 24), '玻璃平面', 'Regular', 13, (120, 160, 190))
d.polygon([(cx + u * SC, cy + v * SC) for u, v in sec], outline=ACC, fill=(30, 44, 48))
ap = [(cx + u * SC, cy + v * SC) for u, v in apr]
for i in range(len(ap)):                                                # approved C outline, dashed
    p0, p1 = np.array(ap[i]), np.array(ap[(i + 1) % len(ap)]); L = np.linalg.norm(p1 - p0); n_ = max(int(L / 9), 1)
    for k in range(0, n_, 2): d.line([tuple(p0 + (p1 - p0) * k / n_), tuple(p0 + (p1 - p0) * min(k + 1, n_) / n_)], fill=AMB, width=2)
d.line((cx - 2.25 * SC, cy, cx + 2.25 * SC, cy), fill=DIM, width=2)
T((cx - 190, cy + 1.25 * SC), '青 = 本候选　虚线 = 批准的 C（背 3.7）　灰 = 原平面条 4.5', 'Regular', 13, SUB)
s = E['left']['section_cm']; Fi = K['F_interference']; k02460 = [k for k in Fi['newStruts'] if k.startswith('part_02460')][0]
nearG = Fi['newStruts'][[k for k in Fi['newStruts'] if k.startswith('part_01822')][0]]['nearestVertexFace_cm']
AC = json.load(open(os.path.join(C, 'data', 'raycast-approvedC.json'), encoding='utf-8'))['summary']; byrow = {}
for sd, at, s_, b_, a_ in AC['objectChanges']:
    r_ = byrow.setdefault((sd, at), [0, 0])
    if b_ == 'part_01838' and a_ == 'part_02460': r_[0] += 1
    elif a_ == 'part_01838': r_[1] += 1
assert len(byrow) == 6 and not AC['pass']; seam = [v[0] for v in byrow.values()]; outw = [v[1] for v in byrow.values()]
lines = [('背宽 %.2f（压在原平面条上）、深 %.2f（朝驾驶员）、折点在 %.2f 处宽 %.2f、前面宽 %.2f；两端封口' % (s['backWidth'], s['depth'], s['breakAt'], s['breakWidth'], s['frontWidth']), INK),
         ('背面在原平面上：到挡风玻璃平面 %.2f（原条 %.2f），到最近玻璃面 %.2f（同原条）' % (E['left']['gapToGlass_cm'][0], E['left']['originalGapToGlass_cm'][0], nearG), INK),
         ('与批准的 C 不同：按批准尺寸原样（背 3.7 居中）做的证据件，每根柱靠中线一侧每行 %d–%d 个 0.5 px 采样从柱面变成 part_02460 的背向面' % (min(seam), max(seam)), AMB),
         ('（单面材质下等于看穿，约 %.1f–%.1f px 露缝），外侧每行 %d–%d 个采样越出原条（data/raycast-approvedC.json）。所以背宽保持 4.5 盖住槽口、两侧内收。' % (
             min(seam) * 0.5, max(seam) * 0.5, min(outw), max(outw)), AMB),
         ('每根 20 个三角形，封闭（欧拉数 2、绕向一致、体积为正、法线全部朝外），长 %.1f；端盖最小面 %.2f cm²；全件 102 + 40 = 142（上限 150）' % (E['left']['length_cm'], E['left']['minArea_cm2']), SUB)]
for i, (line, col) in enumerate(lines): T((560, y + i * 30), line, 'Regular', 16, col)
y += 176
# ---- D checks ----
T((40, y), 'D  检查（data/checks.json、data/raycast.json；几何检查全部基于原始 FBX 数值）', 'Medium', 19); y += 36
A, Bc, Cc, D, Gs = K['A_pivotControl'], K['B_identity'], K['C_unchanged102'], K['D_removed'], K['G_seatView']
c2460 = Fi['newStruts'][k02460]; o2460 = Fi['originalStrips'][k02460]; FL = K['G_fullLengthInfo']['struts']; EO = K['G_eyeOffsetInfo']['newlyCoveredPx_bothStruts']
rows = [('枢轴对照', '原件按同一流程重导出，与 batch_010 原件逐角一致：位置差 %.0e cm、法线差 %.0e、UV 差 %.0e；Lcl / 单位 / 材质相同' % (A['maxPosDiff_cm'], A['maxNormalDiff'], max(A['maxUVDiff'].values())), A['pass']),
        ('身份', '单个网格模型 part_01838、材质 mat_0202、Lcl 旋转 (0, 0, 180)、单位 100、142 三角、两层 UV、无碰撞体', Bc['pass']),
        ('未改 102 面', '位置差 %.0e cm、法线差 %.0e、UV 差 %.0e（逐角）' % (Cc['maxPosDiff_cm'], Cc['maxNormalDiff'], max(Cc['maxUVDiff'].values())), Cc['pass']),
        ('改动范围', '去掉的正是原始第 68–71 面（先按柱角顶点位置找到，再对编号）', D['pass']),
        ('新柱', '左右各 20 面封闭、法线朝外（原始 FBX 坐标系下核对绕向与法线）；无退化面；截面与间隙如 B', E['left']['pass'] and E['right']['pass'] and E['normalsAgreeWithWinding_rawFrame']['pass']),
        ('穿插 / 共面', '同件 102 面及包围盒相交的 %d 个部件：穿插 0；与 part_02460 端片只在共用端边相接 %d 处（原条 %d 处），共面重叠 %.4f mm²（规则 1 mm²）' % (
            len(Fi['checkedParts']), c2460['touchingOnly'], o2460['touchingOnly'], c2460['coplanarOverlap_mm2']), Fi['pass']),
        ('射线探查', 'v132 场景驾驶座 1080p，%d 个柱面采样点：换前换后命中同一物体（无新遮挡、无透缝）；新柱命中面全部朝向眼点' % RC['strutHits']['after'], RC['pass']),
        ('驾驶座屏宽', '1080p 左 %s / 右 %s px，720p 左 %s / 右 %s px（原 → 新，25/50/75%%）；新增遮挡像素 0' % tuple(
            ' '.join('%.0f→%.0f' % (r['width_old'], r['width_new']) for r in Gs[res][sd]['rows']) for res in ('1080', '720') for sd in ('left', 'right')),
         all(Gs[r][s_]['pass'] for r in Gs for s_ in Gs[r])),
        ('整根柱（信息）', '不受画框和遮光罩限制：新增覆盖只在下端 0.5%% 长度内（左 %d / 右 %d px，屏幕 y≈%.0f，在遮光罩线 705 之下）；上端封口朝眼点、在原条轮廓内' % (
            FL['left']['newlyCovered'], FL['right']['newlyCovered'], FL['left']['endsOnScreen_px1080']['bottom'][1]), None),
        ('眼点偏移（信息）', '眼点前后 ±3 cm、左右 / 上下 ±2 cm：两柱两档新增遮挡最多 %d px' % max(max(v.values()) for v in EO.values()), None)]
for name, txt, ok in rows:
    T((60, y), name, 'Medium', 16); T((250, y), txt, 'Regular', 15, SUB)
    T((2080, y), '信息' if ok is None else ('通过' if ok else '未过'), 'Medium', 15, DIM if ok is None else (OK if ok else RED)); y += 30
y += 16
for s_ in ['· 未纳入：亮边 = 外部窗框件 part_02460（Codex MAIN379 显隐确认）。原生显隐差与场景射线都显示它在两柱靠画面中线一侧（左柱右上、右柱左上）；本候选不删、不隐藏、不改材质。',
           '· 限制：静帧是 v132 场景的 CPU 重建，不是 Unreal 实机；数学投影和 CPU 图都不算 GPU 通过。原生导入、抗锯齿 / mip、转头和外视由 Codex 在隔离副本验收。']:
    T((40, y), s_, 'Regular', 16, SUB); y += 28
im = im.crop((0, 0, BW, y + 24)); im.save(os.path.join(C, 'previews', 'c1-01-窗柱候选对照.png')); print('C1_BOARD_OK', im.size)
