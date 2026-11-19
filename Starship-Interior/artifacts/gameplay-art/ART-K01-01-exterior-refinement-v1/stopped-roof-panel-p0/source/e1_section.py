# MAIN663 backup sheet: why the roof cover panel stops (the native 720p approach frame keeps only a thin outline). One section across the port lip and one
# across the front lip with the dimensions of the trial profile and the limits (max recess 4 cm, clearance behind), the projected size of 1 px at the
# panel (scope camera), and the CPU evidence: 1x crops before / after, a 4x crop, and the changed-pixel count. Review sheet (annotated), not a player image.
# Usage: python e1_section.py <build dir> <render dir> <survey dir> <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
BD, RN, SV, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
BR = json.load(open(os.path.join(BD, 'build-report.json'), encoding='utf-8')); CK = json.load(open(os.path.join(BD, 'check-report.json'), encoding='utf-8')); SVJ = json.load(open(os.path.join(SV, 'survey.json'), encoding='utf-8'))
G = r'C:\Users\A\Documents\ChatGPT\游戏'; SCOPE = json.load(open(os.path.join(G, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Roof663', 'scope.json'), encoding='utf-8'))
c = SCOPE['views']['720']['camera']; E = np.array([float(x.split('=')[1]) for x in c['eye'].split()]); Pd, Yd = [float(x.split('=')[1]) for x in c['rot'].split()[:2]]
FW = np.array([math.cos(math.radians(Pd)) * math.cos(math.radians(Yd)), math.cos(math.radians(Pd)) * math.sin(math.radians(Yd)), math.sin(math.radians(Pd))]); RT = np.array([-math.sin(math.radians(Yd)), math.cos(math.radians(Yd)), 0.0]); UP = np.cross(RT, FW); UP = UP if UP[2] > 0 else -UP
FPX = 640 / math.tan(math.radians(26)); proj = lambda p: np.array([640 + FPX * ((p - E) @ RT) / ((p - E) @ FW), 360 - FPX * ((p - E) @ UP) / ((p - E) @ FW)])
C0 = np.array([544.0, 0.0, 300.0]); N0 = np.array(BR['design']['recessAxis'])
px_y = np.linalg.norm(proj(C0 + [0, 10, 0]) - proj(C0)) / 10; px_x = np.linalg.norm(proj(C0 + [10, 0, -1.5]) - proj(C0)) / 10; px_n = np.linalg.norm(proj(C0 - N0 * 3.8) - proj(C0)) / 3.8
SCL = {'cmPerPxAcross(y)': round(1 / px_y, 2), 'cmPerPxAlongDepth(x)': round(1 / px_x, 2), 'pxPerRecess3.8cm': round(px_n * 3.8, 2)}
b = Image.open(os.path.join(RN, 'roof_approach_before_720.png')).convert('RGB'); a = Image.open(os.path.join(RN, 'roof_approach_after_720.png')).convert('RGB')
Bn, An = np.asarray(b, float), np.asarray(a, float); dd = np.abs(An - Bn).sum(2); MET = {'changedPxOver6': int((dd > 6).sum()), 'changedPxOver15': int((dd > 15).sum()), 'changedBox': [int(v) for v in (np.where(dd > 6)[1].min(), np.where(dd > 6)[0].min(), np.where(dd > 6)[1].max(), np.where(dd > 6)[0].max())]}
# section drawing (cm, x right = inward from the lip edge, z up = outward)
S = 22.0; W, H = 1100, 330
def section(title, lip, note):
    im = Image.new('RGB', (W, H), (24, 28, 32)); d = ImageDraw.Draw(im); X = lambda u: 60 + u * S; Z = lambda z: 120 - z * S
    prof = [(-6, 0), (0, 0), (lip, 0), (lip + 2.5, -3.8), (lip + 5, -3.8), (lip + 8, -1.8), (lip + 32, -1.8)]
    d.line([(X(u), Z(z)) for u, z in prof], fill=(235, 235, 235), width=4); d.line([(X(-6), Z(0)), (X(lip + 32), Z(0))], fill=(120, 120, 120), width=1)
    d.line([(X(-6), Z(-4)), (X(lip + 32), Z(-4))], fill=(255, 90, 90), width=1); d.text((X(lip + 22), Z(-4) + 4), '最大内凹 4 cm', font=F(14), fill=(255, 120, 120))
    d.text((X(0) + 4, Z(0) - 24), '船壳原面（周界锁定）', font=F(14), fill=(200, 200, 200)); d.text((X(lip * 0.2), Z(0) + 6), '压边 %d cm' % lip, font=F(14), fill=(255, 220, 140))
    d.text((X(lip + 0.3), Z(-3.8) + 6), '台阶 2.5 + 槽底 2.5 + 坡 3 cm', font=F(14), fill=(255, 220, 140)); d.text((X(lip + 12), Z(-1.8) - 22), '盖板面 −1.8 cm（沿原折面平移）', font=F(14), fill=(255, 220, 140))
    for u in (0, lip, lip + 2.5, lip + 5, lip + 8): d.line([(X(u), Z(1.2)), (X(u), Z(-5))], fill=(90, 90, 90), width=1)
    d.text((10, 8), title, font=F(18), fill=(240, 240, 240)); d.text((10, H - 70), note, font=F(15), fill=(150, 210, 255))
    d.text((10, H - 44), '背后净距：凹入区域最近 %.1f cm（%s），不是限制因素' % (CK['clearanceBehind']['minWhereRecessedCm'], CK['clearanceBehind']['byWhereRecessed']), font=F(15), fill=(200, 205, 210)); return im
s1 = section('剖面 A · 左舷压边（垂直于左舷斜边，单位 cm，竖向与横向同比例 1 cm = 22 px）', 16, '进港 720p：横向 1 px ≈ %.1f cm → 台阶 + 槽 ≈ %.1f px，压边 16 cm ≈ %.1f px（与周围同面，不显）' % (1 / px_y, 5 * px_y, 16 * px_y))
s2 = section('剖面 B · 前缘压边（垂直于风挡上沿）', 12, '进港 720p：沿进深 1 px ≈ %.1f cm → 台阶 + 槽 + 坡 8 cm ≈ %.1f px；3.8 cm 落差投影 ≈ %.1f px' % (1 / px_x, 8 * px_x, px_n * 3.8))
box = (520, 296, 720, 348); cb, ca = b.crop(box), a.crop(box); k4 = ca.resize(((box[2] - box[0]) * 4, (box[3] - box[1]) * 4), Image.NEAREST); k4b = cb.resize(k4.size, Image.NEAREST)
sh = Image.new('RGB', (W + 40, 120 + 2 * H + 40 + 260 + k4.size[1] * 2 + 120), (16, 20, 24)); g = ImageDraw.Draw(sh)
g.text((20, 12), 'MAIN663 红隼前顶盖板 · 收口说明：原大只剩一圈细线（审图标注，CPU 预览，非实拍）', font=F(24), fill=(240, 240, 240))
g.text((20, 50), '试做一版（周界 69 边锁定、最大内凹 3.8 cm、沿原折面）后，进港 720p 原机位前后只有 %d px 变化 > 6 级、%d px > 15 级，' % (MET['changedPxOver6'], MET['changedPxOver15']), font=F(15), fill=(255, 220, 150)); g.text((20, 72), '表现为 1 px 宽的轮廓线；板面与压边的高低关系看不出。', font=F(15), fill=(255, 220, 150))
g.text((20, 96), '限制在投影而不是净距：要让台阶 / 压边在原大占到约 3 px，落差或斜面宽度需要约 3 倍（约 12 cm 深或 25–30 cm 宽的斜面），', font=F(15), fill=(200, 205, 210)); g.text((20, 118), '超出 4 cm 内凹上限。按简报到此收口，不交 FBX。', font=F(15), fill=(200, 205, 210))
y = 150; sh.paste(s1, (20, y)); y += H + 10; sh.paste(s2, (20, y)); y += H + 20
g.text((20, y), 'CPU 证据（同机位、同光照、整船；1 倍原大裁切 %s，左：改前，右：试做）' % (list(box),), font=F(16), fill=(240, 240, 240)); y += 30
sh.paste(cb.resize((cb.size[0] * 2, cb.size[1] * 2), Image.NEAREST) if False else cb, (20, y)); sh.paste(ca, (40 + cb.size[0], y)); g.text((60 + 2 * cb.size[0], y + 10), '← 1 倍：几乎看不出变化', font=F(15), fill=(200, 205, 210)); y += cb.size[1] + 20
g.text((20, y), '同区域 4 倍放大（仅为说明，非验收尺度）：上 改前，下 试做——只有轮廓细线', font=F(16), fill=(240, 240, 240)); y += 28; sh.paste(k4b, (20, y)); y += k4.size[1] + 6; sh.paste(k4, (20, y))
sh = sh.crop((0, 0, sh.size[0], y + k4.size[1] + 20)); sh.save(os.path.join(OUT, 'roof-section-limit.png'))
json.dump({'scale': SCL, 'frame': MET, 'design': BR['design'], 'checks': {k: CK[k] for k in ('perimeter', 'recessCm', 'clearanceBehind', 'degenerate')}}, open(os.path.join(OUT, 'limit-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(SCL, MET)
