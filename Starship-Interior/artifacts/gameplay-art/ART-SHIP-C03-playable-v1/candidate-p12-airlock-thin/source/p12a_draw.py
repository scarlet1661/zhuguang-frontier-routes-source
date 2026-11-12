# ART-SHIP-C03 candidate-p12-airlock-thin (Claude): one low-cost view (PIL, no render) - cross-section X 160 through the airlock: liner / hull /
# stowed stair / inner door / deck cut lines, the thin fixture cut at the same plane, the P11 light and its direction, plus an enlarged inset.
# Each panel is drawn on its own canvas and pasted, so lines clip to the frame.  Usage: python p12a_draw.py <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
FX = json.load(open(os.path.join(WORK, 'fixtures.json'), encoding='utf-8')); INS = json.load(open(os.path.join(WORK, 'instances.json'), encoding='utf-8'))['instances'][0]
FONT = os.path.join(LAB, 'SourceData', 'RuntimeCabin', 'NotoSansSC.ttf'); f14 = ImageFont.truetype(FONT, 14); f16 = ImageFont.truetype(FONT, 16); f20 = ImageFont.truetype(FONT, 20)
X0 = INS['p11Light']['positionUECm'][0]; segs = []
def cut(V, tris, tag):
    for t in tris:
        t = V[list(t)]; dx = t[:, 0] - X0; pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (dx[a] < 0) != (dx[b] < 0): u = dx[a] / (dx[a] - dx[b]); pts.append(t[a] + u * (t[b] - t[a]))
        if len(pts) == 2: segs.append((pts[0], pts[1], tag))
for name, pkg in (('SM_C03_Interior', 'candidate-p5-window-liner'), ('SM_C03_Hull', 'candidate-p7-exterior-material'), ('SM_C03_AirlockStair', 'staging-p0'), ('SM_C03_AirlockInnerDoor', 'staging-p0'), ('SM_C03_Deck', 'staging-p0')):
    d = K.read(os.path.join(SHIP, pkg, 'fbx', name + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    cut(V, [(cor[s], cor[s + k], cor[s + k + 1]) for s, e in zip(starts, ends) for k in range(1, e - s)], name)
M = FX['meshes']['SM_C03_Fixture_PanelThin']; R = np.array(INS['rotationMatrixColumnsXYZ']).T; FV = (R @ np.array(M['V']).T).T + np.array(INS['locationUECm'])
for f, sl in zip(M['F'], M['slot']): cut(FV, [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)], 'lens' if sl == 1 else 'housing')
lp = np.array(INS['p11Light']['positionUECm']); dv = np.array(INS['p11Light']['directionUE'])
COL = {'SM_C03_Interior': (120, 110, 100), 'SM_C03_Hull': (160, 170, 180), 'SM_C03_AirlockStair': (60, 120, 170), 'SM_C03_AirlockInnerDoor': (120, 150, 90), 'SM_C03_Deck': (90, 95, 105), 'housing': (70, 70, 70), 'lens': (235, 170, 20)}
def panel(w, h, s, cy, cz, lw, ray):
    im = Image.new('RGB', (w, h), (250, 250, 248)); dr = ImageDraw.Draw(im); Q = lambda y, z: (w / 2 + (y - cy) * s, h / 2 - (z - cz) * s)
    for a, b, nm in segs: dr.line([Q(a[1], a[2]), Q(b[1], b[2])], fill=COL[nm], width=lw + (1 if nm in ('lens', 'housing') else 0))
    x, y = Q(lp[1], lp[2]); x2, y2 = Q(lp[1] + dv[1] * ray, lp[2] + dv[2] * ray); dr.line([(x, y), (x2, y2)], fill=(200, 60, 160), width=2); dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(0, 0, 0))
    return im, dr, Q
W, H = 1500, 860; out = Image.new('RGB', (W, H), (250, 250, 248)); D = ImageDraw.Draw(out)
im, dr, Q = panel(760, 760, 1.85, 300, 175, 2, 40)
dr.text(Q(212, 300), '气闸内衬（陡壁约 70°）', fill=(120, 110, 100), font=f14); dr.text(Q(440, 196), '登船梯（收起）', fill=(60, 120, 170), font=f14)
dr.text(Q(190, 120), '内门', fill=(120, 150, 90), font=f14); dr.text(Q(300, -2), '甲板', fill=(90, 95, 105), font=f14); x, y = Q(lp[1], lp[2]); dr.text((x + 10, y - 22), '气闸灯', fill=(0, 0, 0), font=f14)
out.paste(im, (10, 60)); D.rectangle([10, 60, 770, 820], outline=(190, 190, 190))
s2 = 34.0; im2, dr2, Q2 = panel(680, 640, s2, lp[1] - 1.5, lp[2] + 2.0, 1, 6)
x, y = Q2(lp[1], lp[2]); dr2.text((x - 230, y - 8), 'P11 光源（位置、方向不变）', fill=(0, 0, 0), font=f14); dr2.text((x - 230, y + 14), '光线方向 (0, 0, −1)', fill=(200, 60, 160), font=f14)
dr2.line([(20, 610), (20 + 2 * s2, 610)], fill=(0, 0, 0), width=2); dr2.text((20, 585), '2 cm', fill=(0, 0, 0), font=f14)
out.paste(im2, (800, 100)); D.rectangle([800, 100, 1480, 740], outline=(190, 190, 190))
D.text((800, 70), '局部放大（同一剖面）：深灰 灯壳 0.9 cm，黄 透光面，棕 气闸内衬', fill=(0, 0, 0), font=f16)
D.text((800, 752), '光源在透光面前 %.2f cm；贴合缝 %.3f–%.3f cm；射向舱内的光线被灯壳遮挡 %.1f%%；净空 %.1f cm' % (INS['lightInFrontOfLensCm'], INS['seatingGapCm'][0], INS['seatingGapCm'][1], INS['beam']['beamBlockedByHousingPct'], INS['clearance']['headroomCm']), fill=(40, 40, 40), font=f14)
D.text((20, 18), '雪鸮 C-03 气闸薄型灯具 · 剖面 X %.0f（向右为 +Y，向上为 +Z）' % X0, fill=(0, 0, 0), font=f20)
D.text((20, H - 32), '布置图，非渲染；亮度由工程实拍校准。坐标：船体厘米。', fill=(90, 90, 90), font=f14)
out.save(os.path.join(WORK, 'airlock-section.png'), optimize=True); print('P12A_DRAW ok')
