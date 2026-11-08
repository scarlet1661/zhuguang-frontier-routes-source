# ART-GP-012 MAIN400 prep-mount (Claude): the three key images. pm-01 / pm-02 = the CPU Cycles renders from pm_check.py with a caption
# strip above (never over the render); pm-03 = top view drawn from pm_check's plan-data.json (UE cm; room view: wall at the top, UE -X to
# the right like standing in front of 供电 A / B). Usage: python pm_plan.py <work dir> <out dir>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
W, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
P = json.load(open(os.path.join(W, 'plan-data.json'), encoding='utf-8')); R = json.load(open(os.path.join(W, 'mount-check.json'), encoding='utf-8'))
FONT = r'C:\Windows\Fonts\msyh.ttc'; F = lambda s: ImageFont.truetype(FONT, s)
REC = 'B_front'; cr = R['candidates'][REC]; pz = cr['poseUE']
rays = sum(v['rays'] for s in cr['sightLines'].values() for v in s.values()); blk = sum(v['blockedByKit'] for s in cr['sightLines'].values() for v in s.values())
rob = min(v['exactMinToKitCm'] for v in cr['robotClips'].values())


def strip(src, dst, title, sub):
    im = Image.open(src).convert('RGB'); w, h = im.size; S = 64; bd = Image.new('RGB', (w, h + S), (24, 26, 29)); d = ImageDraw.Draw(bd)
    d.text((14, 6), title, font=F(22), fill=(236, 238, 240)); d.text((14, 36), sub, font=F(15), fill=(170, 176, 182)); bd.paste(im, (0, S)); bd.save(dst, optimize=True)
pose = 'UE (%.1f, %.1f, %.2f) · Yaw %.0f°' % (pz['x'], pz['y'], pz['z'], pz['yawDeg'])
strip(os.path.join(W, 'pm-01-closed.png'), os.path.join(OUT, 'pm-01-闭合位置.png'), 'ART-GP-012 诊断台放置候选 · 1 闭合（供电 B 前地面）',
      '工具盒底面中心 %s；机器人取 A_bench_normal 接触帧 240；诊断屏、A/B 检修面板视线 %d 条被工具盒挡住 %d 条（含开盖态）' % (pose, rays, blk))
lw = cr['lidSweep']['worst']; tl = cr['toolLift']['worst']
strip(os.path.join(W, 'pm-02-open.png'), os.path.join(OUT, 'pm-02-开盖取件.png'), 'ART-GP-012 诊断台放置候选 · 2 盖开 105° 且两件工具上提 12 cm',
      '盖扫掠 0–105°（0.5°步）与工位零相交，最近 %.2f cm（%s，%g°）；工具上提全程零相交，最近 %.2f cm；离机器人三套动作最近 %.1f cm' %
      (lw['minGapCm'], lw['nearest'].split('__')[0], lw['angleDeg'], tl['minGapCm'], rob))

# ------------------------------------------------------------------ pm-03 top view
X0, X1, Y0, Y1, S = -975.0, -760.0, 40.0, 262.0, 4.6
M, TOP = 30, 80; PW, PH = int((X1 - X0) * S), int((Y1 - Y0) * S); Wd, Hd = PW + 2 * M + 440, PH + TOP + M
img = Image.new('RGB', (Wd, Hd), (255, 255, 255)); plot = Image.new('RGB', (PW, PH), (250, 250, 248)); d = ImageDraw.Draw(plot, 'RGBA')
def tp(x, y): return ((X1 - x) * S, (Y1 - y) * S)                    # plot-local; anything outside the plot is clipped by the canvas
def poly(h, **kw): return d.polygon([tp(x, y) for x, y in h], **kw) if len(h) >= 3 else None
SHOW = [st for st in P['station'] if not (st['zmax'] < 5 or st['label'].startswith('text_') or st['label'].startswith('inset333:SM_ServiceCollision'))]
for st in SHOW:                                                       # 1) floor-level obstacles (z < 60) filled
    if st['zmin'] < 60: poly(st['hull'], fill=(196, 200, 204, 255), outline=(110, 116, 122, 255))
robot = Image.new('L', (PW, PH), 0); rd = ImageDraw.Draw(robot)        # 2) robot clips, every second frame, union of per-frame hulls
for an, fr in P['robot'].items():
    for e in fr: rd.polygon([tp(x, y) for x, y in e['hull']], fill=255)
plot.paste(Image.new('RGB', (PW, PH), (232, 150, 60)), (0, 0), robot.point(lambda v: 95 if v else 0)); d = ImageDraw.Draw(plot, 'RGBA')
for st in SHOW:                                                       # 3) overhead objects (z >= 60) as outlines on top
    if st['zmin'] >= 60: poly(st['hull'], outline=(70, 76, 82, 255))
cap = P['capsule']; (sx, sy), (rx, ry), r = cap['stop'], cap['root'], cap['radius']
ang = math.atan2(ry - sy, rx - sx); nx, ny = -math.sin(ang) * r, math.cos(ang) * r
for cx, cy in ((sx, sy), (rx, ry)):
    a, b = tp(cx - r, cy + r), tp(cx + r, cy - r); d.ellipse([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=(200, 90, 20, 255), width=2)
for s_ in (1, -1): d.line([tp(sx + s_ * nx, sy + s_ * ny), tp(rx + s_ * nx, ry + s_ * ny)], fill=(200, 90, 20, 255), width=2)
(ax0, ay0, _), (ax1, ay1, _) = cap['aabb']; a, b = tp(ax0, ay1), tp(ax1, ay0)
for i in range(0, int(b[0] - a[0]), 12): d.line([(a[0] + i, a[1]), (min(a[0] + i + 6, b[0]), a[1])], fill=(200, 90, 20, 200)); d.line([(a[0] + i, b[1]), (min(a[0] + i + 6, b[0]), b[1])], fill=(200, 90, 20, 200))
for i in range(0, int(b[1] - a[1]), 12): d.line([(a[0], a[1] + i), (a[0], min(a[1] + i + 6, b[1]))], fill=(200, 90, 20, 200)); d.line([(b[0], a[1] + i), (b[0], min(a[1] + i + 6, b[1]))], fill=(200, 90, 20, 200))
(lx0, ly0, _), (lx1, ly1, _) = P['lockerZone']; a, b = tp(lx1, ly1), tp(lx0, ly0)
d.rectangle([a[0], a[1], b[0], b[1]], fill=(70, 120, 200, 60), outline=(50, 100, 190, 255), width=2)
sc = P['screen']; d.line([tp(-858.4, 177.3), tp(-811.6, 177.3)], fill=(30, 30, 30, 255), width=5)
for x0, x1 in ((-848.5, -831.5), (-899.5, -882.5)): d.line([tp(x0, 185.7), tp(x1, 185.7)], fill=(30, 110, 60, 255), width=5)
cx_, cy_ = P['contact'][:2]; q = tp(cx_, cy_); d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=(200, 40, 30, 255))
for e in P['eyes']: q = tp(e[0], e[1]); d.ellipse([q[0] - 2, q[1] - 2, q[0] + 2, q[1] + 2], fill=(120, 60, 160, 160))
for k, c in P['candidates'].items():
    if k == REC: continue
    poly(c['closed'], outline=(120, 120, 120, 255)); q = tp(*min(c['closed'], key=lambda p: p[1])); d.text((q[0] - 30, q[1] + 2), k, font=F(13), fill=(90, 90, 90))
c = P['candidates'][REC]; poly(c['swept'], fill=(20, 150, 140, 60), outline=(20, 130, 120, 255)); poly(c['closed'], fill=(20, 150, 140, 170), outline=(10, 90, 80, 255))
lab = [('供电 A', -828.0, 214.0), ('供电 B', -879.0, 214.0), ('抽屉柜拉出区', -914.0, 150.0), ('诊断屏 z 169–201', -812.0, 174.0),
       ('探头接触点', cx_ + 30, cy_ + 4), ('建议位：盖朝墙开', -868.0, 152.0)]
for t, x, y in lab: q = tp(x, y); d.text((q[0], q[1] - 9), t, font=F(14), fill=(20, 20, 20))
q = tp(-815.0, 92.0); d.text((q[0], q[1]), '机器人等待点 → 作业根点', font=F(14), fill=(160, 70, 10))
img.paste(plot, (M, TOP)); d = ImageDraw.Draw(img, 'RGBA'); d.rectangle([M - 1, TOP - 1, M + PW, TOP + PH], outline=(120, 120, 120))
d.text((M, 10), 'ART-GP-012 诊断台放置候选 · 3 俯视（UE cm；墙在上，UE −X 向右，与站在供电 A/B 前看到的左右一致）', font=F(20), fill=(20, 20, 20))
d.text((M, 42), '建议位 %s；闭合脚印 35.0 × 23.9 cm，盖扫掠与取件区为浅色；路线胶囊外 %.1f cm、外包盒内 0 点；离抽屉拉出区 %.1f cm' %
       (pose, cr['routeCapsule']['clearanceCm'], cr['lockerZone']['minDistanceCm']), font=F(15), fill=(60, 60, 60))
L = Wd - 430; yy = TOP + 10
for col, t in (((196, 200, 204), '地面层障碍（z<60，实心；墙下长条为横栏 z 26–56）'), ((150, 156, 162), '架空件轮廓（z≥60，空心）'), ((232, 150, 60), '机器人三套动作逐帧扫掠'),
               ((200, 90, 20), '路线胶囊 r32（实线）/外包盒（虚线）'), ((50, 100, 190), 'GP-011 抽屉拉出区'), ((30, 30, 30), '诊断屏前沿'), ((30, 110, 60), 'A/B 检修面板'),
               ((20, 150, 140), '工具盒闭合 / 盖扫掠+取件'), ((120, 120, 120), '未选候选位'), ((120, 60, 160), '视线检查眼位（26）')):
    d.rectangle([L, yy, L + 22, yy + 14], fill=col); d.text((L + 30, yy - 3), t, font=F(14), fill=(30, 30, 30)); yy += 26
a, b = tp(-960.0, 50.0), tp(-910.0, 50.0); a, b = (a[0] + M, a[1] + TOP), (b[0] + M, b[1] + TOP)
d.line([a, b], fill=(20, 20, 20), width=3); d.text((a[0], a[1] - 22), '50 cm', font=F(14), fill=(20, 20, 20))
img.save(os.path.join(OUT, 'pm-03-俯视净空.png'), optimize=True)
print('PM_PLAN', os.listdir(OUT))
