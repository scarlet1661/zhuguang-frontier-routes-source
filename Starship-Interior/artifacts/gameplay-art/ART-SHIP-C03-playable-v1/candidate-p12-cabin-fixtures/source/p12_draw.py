# ART-SHIP-C03 candidate-p12-cabin-fixtures (Claude): two plain drawings (PIL, no render).
#   fixtures.png  - both meshes: top view and section, dimensions, slots (housing / lens)
#   placement.png - plan of the cabin cut at Z 100 with every fixture footprint, its P11 light, and the position that cannot take one
# Usage: python p12_draw.py <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
FX = json.load(open(os.path.join(WORK, 'fixtures.json'), encoding='utf-8')); INS = json.load(open(os.path.join(WORK, 'instances.json'), encoding='utf-8')); LAY = json.load(open(os.path.join(SHIP, 'candidate-p11-cabin-lighting', 'data', 'lighting-layout.json'), encoding='utf-8'))
FONT = os.path.join(LAB, 'SourceData', 'RuntimeCabin', 'NotoSansSC.ttf'); f14 = ImageFont.truetype(FONT, 14); f16 = ImageFont.truetype(FONT, 16); f20 = ImageFont.truetype(FONT, 20)
HOUS, LENS = (150, 155, 150), (250, 215, 90)
# ------------------------------------------------------------------ 1 fixtures
im = Image.new('RGB', (1500, 860), (250, 250, 248)); dr = ImageDraw.Draw(im); S = 26
def draw_mesh(name, ox, oy, title):
    d = FX['meshes'][name]; V = np.array(d['V']); F = d['F']; Sl = d['slot']
    for f, s in sorted(zip(F, Sl), key=lambda t: t[1]):                                  # top view (looking at the lens, -Z), lens drawn last
        pts = [(ox + V[k][0] * S, oy - V[k][1] * S) for k in f]; n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        if n[2] > 1e-9: dr.polygon(pts, fill=LENS if s == 1 else HOUS, outline=(90, 90, 90))
    oy2 = oy + 400
    for f, s in zip(F, Sl):                                                               # section: side view (X horizontal, Z up), every edge
        pts = [(ox + V[k][0] * S, oy2 - V[k][2] * S * 2) for k in f]; dr.line(pts + [pts[0]], fill=(200, 160, 40) if s == 1 else (110, 110, 110), width=1)
    dr.line([(ox - 8 * S, oy2 + 6), (ox + 8 * S, oy2 + 6)], fill=(0, 0, 0)); dr.text((ox - 30, oy2 + 10), '16 cm', fill=(0, 0, 0), font=f14)
    dr.line([(ox + 8 * S + 8, oy - 5 * S), (ox + 8 * S + 8, oy + 5 * S)], fill=(0, 0, 0)); dr.text((ox + 8 * S + 12, oy - 8), '10 cm', fill=(0, 0, 0), font=f14)
    dr.text((ox - 8 * S, oy2 - 3 * S * 2 - 30), '侧剖（高度放大 2 倍）  厚 %.2f cm' % d['extentCm'][2], fill=(60, 60, 60), font=f14)
    dr.text((ox - 8 * S, oy - 5 * S - 56), title, fill=(0, 0, 0), font=f16); dr.text((ox - 8 * S, oy - 5 * S - 34), '%d 三角 · 透光面 %.0f cm² · 透光面倾角 %.1f°' % (d['triangles'], d['lensAreaCm2'], d['lensTiltDeg']), fill=(60, 60, 60), font=f14)
draw_mesh('SM_C03_Fixture_Panel', 330, 230, 'A 型 SM_C03_Fixture_Panel（通道、通道头、驾驶台，共 7 处）')
draw_mesh('SM_C03_Fixture_Task', 1080, 230, 'B 型 SM_C03_Fixture_Task（两处制冷柜作业灯，低端朝向面板）')
dr.text((20, 12), '雪鸮 C-03 舱内薄型灯具 · 两种网格（顶视看透光面）', fill=(0, 0, 0), font=f20)
for i, (c, t) in enumerate(((HOUS, '灯壳：槽 0 mat_0004，现装灰白（驾驶台建议改深灰 MI_mat_0000）'), (LENS, '透光面：槽 1 C03_FixtureLens，发光由工程控制'))): dr.rectangle([20, 760 + i * 26, 38, 776 + i * 26], fill=c, outline=(80, 80, 80)); dr.text((46, 756 + i * 26), t, fill=(0, 0, 0), font=f16)
dr.text((20, 830), '安装：背面贴实测顶面（原点 = 背面中心，+Z 朝舱内，+X 长轴）；无贴图、无碰撞、无 LOD；布置图，非渲染。', fill=(90, 90, 90), font=f14)
im.save(os.path.join(WORK, 'fixtures.png'), optimize=True)
# ------------------------------------------------------------------ 2 placement plan
segs = []
for name, pkg in (('SM_C03_Interior', 'candidate-p5-window-liner'), ('SM_C03_Deck', 'staging-p0'), ('SM_C03_Cooling_A', 'staging-p0'), ('SM_C03_Cooling_B', 'staging-p0')):
    d = K.read(os.path.join(SHIP, pkg, 'fbx', name + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); Vr = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    for s, e in zip(starts, ends):
        cs = cor[s:e + 1]
        for k in range(1, len(cs) - 1):
            t = Vr[[cs[0], cs[k], cs[k + 1]]]; dz = t[:, 2] - 100.0; pts = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if (dz[a] < 0) != (dz[b] < 0): u = dz[a] / (dz[a] - dz[b]); pts.append(t[a] + u * (t[b] - t[a]))
            if len(pts) == 2: segs.append((pts[0], pts[1], name))
W, H = 1500, 820; S = 0.46; X0, Y0 = 760, 410; P = lambda x, y: (X0 + (x + 250) * S, Y0 - y * S); im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im)
for a, b, nm in segs: dr.line([P(a[0], a[1]), P(b[0], b[1])], fill=(40, 120, 160) if 'Cooling' in nm else (120, 110, 100), width=2)
Z = 9.0                                                                                # footprints drawn 9 x larger so a 16 x 10 cm fixture is visible at this scale
for i in INS['instances']:
    R = np.array(i['rotationMatrixColumnsXYZ']).T; c = np.array(i['locationUECm']); corners = [c + Z * (R @ np.array([x, y, 0])) for x, y in ((-8, -5), (8, -5), (8, 5), (-8, 5))]
    dr.polygon([P(p[0], p[1]) for p in corners], fill=(250, 215, 90) if i['mesh'].endswith('Panel') else (240, 150, 60), outline=(60, 60, 60))
    lp = i['p11Light']['positionUECm']; x, y = P(lp[0], lp[1]); dr.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(0, 0, 0)); dr.text((x + 10, y - 26), i['id'], fill=(20, 20, 20), font=f14)
for k, v in INS['notFitting'].items():
    l = next(x for x in LAY['lights'] if x['id'] == k); x, y = P(l['positionUECm'][0], l['positionUECm'][1]); dr.line([(x - 9, y - 9), (x + 9, y + 9)], fill=(210, 40, 40), width=3); dr.line([(x - 9, y + 9), (x + 9, y - 9)], fill=(210, 40, 40), width=3)
    dr.text((x + 12, y - 4), '%s：放不下（顶面倾斜 %.0f°）' % (k, v['surfaceTiltFromHorizontalDeg']), fill=(200, 30, 30), font=f14)
dr.text((20, 14), '雪鸮 C-03 舱内灯具实例 · 平面（Z 100 剖切，右为船首，上为右舷）', fill=(0, 0, 0), font=f20)
for i, (c, t) in enumerate((((250, 215, 90), 'A 型平板灯（7）'), ((240, 150, 60), 'B 型作业灯（2）'), ((210, 40, 40), '放不下的灯位（1，P11 光源保留）'))): dr.rectangle([20, 54 + i * 24, 36, 68 + i * 24], fill=c); dr.text((44, 50 + i * 24), t, fill=(0, 0, 0), font=f16)
dr.text((20, H - 50), '灯具轮廓放大 9 倍绘制，黑点为 P11 光源（位置与方向不变）。实例变换与净空见 data/instances.json。', fill=(90, 90, 90), font=f14)
dr.text((20, H - 28), '布置图，非渲染；亮度由工程实拍校准。坐标：船体厘米。', fill=(90, 90, 90), font=f14)
im.save(os.path.join(WORK, 'placement.png'), optimize=True); print('P12_DRAW ok')
