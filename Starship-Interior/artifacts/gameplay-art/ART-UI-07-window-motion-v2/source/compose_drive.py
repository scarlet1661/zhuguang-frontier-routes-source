# ART-UI-07-WINDOW-DRIVE (Claude, MAIN307 + MAIN308): review images, the clips and the pixel check from drive_shots.js output.
#   drive-01-四个关键帧.png     seat and chase at frames 26 / 56 / 100 / 310, readings hidden (1080p tier, scaled)
#   drive-02-同向平移3-9.png    frames 3 and 9 (one heading): the near right beacon, the port and the stars, each measured in the frames
#   drive-03-事件时间线.png     the measured events in both views (the client frames as recorded), each frame's helm fields under it
#   drive-04-读数对照.png       the four keyframes: window only | the same frame with the readout (the helm's fields; empty where none)
#   drive-05-减少动态终态.png   the reduced-motion cuts, each shown from its own frame
#   drive-06-短片逐帧.png       clips/09-drive.mp4 picked frames; clips/10-first-switch-b.mp4 is the second clip
#   drive-07-首次切换与复飞.png the first V from the seat in re-flights A (frame 6) and B (frame 260), and A's right mouse / V / V / Home
#   shots/pixel-check.json      720p shots are the client PNG pixels outside the sample's own boxes; re-flight shots are their PNGs
# Usage: python compose_drive.py <work dir> <ffmpeg exe> <游戏 root>
import sys, os, glob, json, subprocess, shutil, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, FF, ROOT = sys.argv[1:4]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (18, 20, 22, 26, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM, TE = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71), (95, 211, 195)
run = json.load(open(os.path.join(W, 'run.json'), encoding='utf-8')); R = run['frames']; ms = json.load(open(os.path.join(W, 'measure.json'), encoding='utf-8'))
man = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8')); ref = json.load(open(os.path.join(W, 'reflight.json'), encoding='utf-8'))['flights']
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
orig = lambda v, n: Image.open(rp(man['views'][v]['frames'][n]['png'])).convert('RGB')
photo = lambda fl, n, res, hidden=False: Image.open(rp(next(p for p in ref[fl]['photos'] if p['n'] == n)['res'][str(res)]['hiddenPng' if hidden else 'png'])).convert('RGB')
kf = lambda r, k: Image.open(os.path.join(S, 'keyframes', r, k + '.png')).convert('RGB')
VN = {'seat': '驾驶座', 'chase': '追尾'}
gap, lab = 14, 74
# ---------- 01 the four keyframes ----------
KF = [('k1-yaw', 26, '偏航 · 第 26 帧 · 2.08 s', '左转后机头偏开，站口移到画面右侧'), ('k2-back', 56, '回正 · 第 56 帧 · 4.48 s', '站口回到中线附近，样板在此等 X'),
      ('k3-stopped', 100, '港外停稳 · 第 100 帧 · 8.00 s', '画面静止（第 79 帧起），样板等 C'), ('k4-docked', 310, '已停靠 · 第 310 帧 · 24.80 s', '导航掉头倒入机库后停靠')]
cw, ch, top = 640, 360, 70
im = Image.new('RGB', (130 + 4 * (cw + gap) + gap, top + 2 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '偏航 → 回正 → 刹停 → 导航接管入泊：只看窗外（读数隐藏；MAIN307 r2 同一趟连续实拍，全部为客户端原图；1080p 档 = 720p 原图升采样）', font=F[34], fill=T1)
for i, v in enumerate(('seat', 'chase')):
    y = top + i * (lab + ch + gap); d.text((gap, y + lab + ch // 2 - 14), VN[v], font=FB, fill=T1)
    for j, (k, n, h, c) in enumerate(KF):
        x = 130 + gap + j * (cw + gap); d.text((x + 2, y + 4), h, font=FB, fill=TE); d.text((x + 2, y + 38), c, font=F[20], fill=T2)
        im.paste(kf('1080', '%s-%s' % (k, v)).resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'drive-01-四个关键帧.png')); print('01', im.size)
# ---------- 02 frames 3 -> 9 ----------
L3, L9 = ms['nearRightLamp']['frame3'], ms['nearRightLamp']['frame9']; P3, P9 = R[3]['port']['seat'], R[9]['port']['seat']; ST = ms['starsSeat']['stars']
fw, fh = 960, 540; im = Image.new('RGB', (2 * fw + 3 * gap, 70 + 50 + fh + 60 + 3 * (300 + 60) + 20), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '第 3 → 9 帧（0.48 s，机头朝向不变，驾驶座）：同一段平移，近航标、站口、星空各走多远', font=F[34], fill=T1)
for j, n in enumerate((3, 9)):
    x = gap + j * (fw + gap); y = 70 + 50; d.text((x, 76), '第 %d 帧 · %.2f s · 客户端原图（圈为测量位置，只画在本拼板上）' % (n, n * .08), font=F[22], fill=T2)
    fr = orig('seat', n); dd = ImageDraw.Draw(fr); L = L3 if n == 3 else L9; P = P3 if n == 3 else P9
    dd.ellipse((L[0] - 9, L[1] - 9, L[0] + 9, L[1] + 9), outline=TE, width=2); dd.ellipse((P['x'] - 9, P['y'] - 9, P['x'] + 9, P['y'] + 9), outline=AM, width=2)
    for sx, sy, _, _ in ST:
        dd.ellipse((sx - 8, sy - 8, sx + 8, sy + 8), outline=(170, 150, 255), width=2)
    im.paste(fr.resize((fw, fh), Image.LANCZOS), (x, y))
def crop_pair(y, box, k, title, note, col):
    d.text((gap, y), title, font=FB, fill=col); d.text((gap, y + 30), note, font=F[20], fill=T2)
    for j, n in enumerate((3, 9)):
        c = orig('seat', n).crop(box); c = c.resize((c.width * k, c.height * k), Image.NEAREST); x = gap + j * (fw + gap)
        im.paste(c, (x, y + 62)); d.text((x + c.width + 10, y + 62), '第 %d 帧\n放大 %d×' % (n, k), font=F[20], fill=T2, spacing=4)
y = 70 + 50 + fh + 40
crop_pair(y, (140, 318, 300, 392), 3, '近航标（第二道右）：图像中顶灯移 %.1f px（游戏标记 %.2f px）' % (ms['nearRightLamp']['shiftPx'], ms['markersPx']['relay/approach/2/right']),
          '它在站体左翼前面，第 9 帧已贴到左窗框；遮挡与出框都按原图', TE)
crop_pair(y + 360, (580, 300, 700, 392), 3, '远处站口（泊位中心）：游戏标记移 %.2f px' % ms['portPx'], '站体整体在放大（船在接近），但站口中心几乎不动', AM)
sx, sy = ST[0][0], ST[0][1]
crop_pair(y + 720, (int(sx) - 40, 0, int(sx) + 40, int(sy) + 30), 4, '远星：%d 颗测得 %.2f–%.2f px（图像质心）' % (len(ST), min(s[3] for s in ST), max(s[3] for s in ST)), '星空在无穷远，只随转向动；这一段朝向不变，所以不动', (170, 150, 255))
im.save(os.path.join(W, 'drive-02-同向平移3-9.png')); print('02', im.size)
# ---------- 03 the events, the helm's fields under each ----------
EVC = [(0, '进港', '导航接管中'), (10, '偏航开始', 'A 左转 + W 45%'), (27, '回正开始', 'D 摇杆回正'), (56, '回正完', '样板在此等 X'), (57, '按 X 当帧', '开始制动，未停稳'),
       (79, '停稳', '港外静止'), (105, '按 C 当帧', '导航接管，未到港'), (127, '自动停靠开始', '对位、掉头'), (310, '已停靠', '进近读数收起')]
tw, th = 400, 225; im = Image.new('RGB', (110 + len(EVC) * (tw + 10) + gap, 70 + 2 * (90 + th) + 110 + 20), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '实测事件（两条录像同一时刻；图为客户端原图，读数隐藏；图下为该帧现装驾驶仪字段，MAIN308 helm-fields）', font=F[34], fill=T1)
for i, v in enumerate(('seat', 'chase')):
    y = 70 + i * (90 + th); d.text((gap, y + 90 + th // 2 - 14), VN[v], font=FB, fill=T1)
    for j, (n, h, c) in enumerate(EVC):
        x = 110 + j * (tw + 10); hm = R[n]['helm']
        if i == 0:
            d.text((x + 2, y + 4), '%s · 第 %d 帧' % (h, n), font=FB, fill=TE if n not in (57, 105) else AM); d.text((x + 2, y + 40), c, font=F[20], fill=T2)
        im.paste(orig(v, n).resize((tw, th), Image.LANCZOS), (x, y + 90))
        if i == 1:
            vals = [hm['mode'], hm['readout'] if hm['readout'] != '—' else '', hm['trend'], hm['range'], hm['closing']]
            d.text((x + 2, y + 90 + th + 8), '%.2f s · 模式 %s\n%s' % (n * .08, hm['mode'], ' · '.join(s for s in vals[1:] if s) or '（进近读数收起）'), font=F[18], fill=T2, spacing=4)
im.save(os.path.join(W, 'drive-03-事件时间线.png')); print('03', im.size)
# ---------- 04 window only | with the readout ----------
cw, ch = 560, 315; im = Image.new('RGB', (190 + 4 * (cw + gap) + gap, 70 + 40 + 4 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '隐藏读数对照：先看只有窗外的一列，再看同一帧的读数（现装驾驶仪字段；该帧没有的留空，停靠后收起）', font=F[34], fill=T1)
for j, h in enumerate(('驾驶座 · 只看窗外', '驾驶座 · 带读数', '追尾 · 只看窗外', '追尾 · 带读数')):
    d.text((190 + gap + j * (cw + gap) + 2, 74), h, font=FB, fill=T1)
for i, (k, n, h, c) in enumerate(KF):
    y = 70 + 40 + i * (lab + ch + gap); d.text((gap, y + lab + ch // 2 - 14), h.split(' · ')[0], font=FB, fill=T1); d.text((gap, y + lab + ch // 2 + 18), '第 %d 帧' % n, font=F[20], fill=T2)
    for j, (v, withr) in enumerate((('seat', 0), ('seat', 1), ('chase', 0), ('chase', 1))):
        x = 190 + gap + j * (cw + gap); img = Image.open(os.path.join(S, 'readings', '1080', '%s-%s.png' % (k, v))) if withr else kf('1080', '%s-%s' % (k, v))
        im.paste(img.convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
    d.text((190 + gap + 2, y + 6), c, font=F[20], fill=T2)
im.save(os.path.join(W, 'drive-04-读数对照.png')); print('04', im.size)
# ---------- 05 reduced motion ----------
CUT = [(0, 'r0-approach', '进港'), (26, 'r1-yaw-end', '偏航终'), (56, 'r2-back-end', '回正终 · 等 X'), (57, 'r3-x', '按 X 当帧'), (79, 'r4-stopped', '停稳'),
       (105, 'r5-c', '按 C 当帧'), (127, 'r6-autodock', '自动停靠'), (310, 'r7-docked', '已停靠')]
tw, th = 384, 216; im = Image.new('RGB', (110 + len(CUT) * (tw + 10) + gap, 70 + 60 + 2 * (th + 20) + 70), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '减少动态效果：不播放连续画面，只在各段的实测帧切到该段终态并保持（720p 原图）', font=F[34], fill=T1)
for j, (n, k, h) in enumerate(CUT):
    x = 110 + j * (tw + 10); d.text((x + 2, 76), '%s · 第 %d 帧起' % (h, n), font=F[22], fill=AM if n in (57, 105) else TE)
    for i, v in enumerate(('seat', 'chase')):
        im.paste(Image.open(os.path.join(S, 'reduced', '720', '%s-%s.png' % (k, v))).convert('RGB').resize((tw, th), Image.LANCZOS), (x, 70 + 60 + i * (th + 20)))
for i, v in enumerate(('seat', 'chase')):
    d.text((gap, 70 + 60 + i * (th + 20) + th // 2 - 14), VN[v], font=FB, fill=T1)
d.text((gap, 70 + 60 + 2 * (th + 20) + 10), '按 X 当帧切到第 57 帧（仍在制动），停稳要到第 79 帧才切；按 C 当帧切到第 105 帧（导航接管），已停靠要到第 310 帧才切。', font=F[22], fill=T2)
im.save(os.path.join(W, 'drive-05-减少动态终态.png')); print('05', im.size)
# ---------- 07 the first switch and the re-flights ----------
cw, ch = 560, 315; im = Image.new('RGB', (150 + 4 * (cw + gap) + gap, 70 + 3 * (lab + 30 + ch + gap) + 60), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '第一次按 V：连续录像从未切换视角，首帧取 MAIN308 两次独立复飞（各自从驾驶座出发，与连续录像不是同一航次）', font=F[34], fill=T1)
for i, (fl, n) in enumerate((('A', 6), ('B', 260))):
    y = 70 + i * (lab + 30 + ch + gap); d.text((gap, y + lab + ch // 2), '复飞 ' + fl, font=FB, fill=AM)
    cols = [('firstswitch/1080/%s-f%d-0seat.png' % (fl, n), '按 V 前 · 驾驶座第 %d 帧' % n, 'MAIN307 r2 连续实拍', TE),
            ('firstswitch/1080/%s-f%d-1first-hidden.png' % (fl, n), '按 V 首帧 · 追尾第 %d 帧' % n, '复飞 %s 原图 · 读数遮盖（%s）' % (fl, '正向进港' if fl == 'A' else '倒车入泊'), AM),
            ('firstswitch/1080/%s-f%d-2first-readings.png' % (fl, n), '同一帧 · 现装读数', '复飞 %s 原图 1080p' % fl, AM),
            ('firstswitch/1080/%s-f%d-3continuous.png' % (fl, n + 1), '下一帧 · 追尾第 %d 帧' % (n + 1), '回到 MAIN307 r2 连续实拍（镜头位置不同）', TE)]
    for j, (f_, h, c, col) in enumerate(cols):
        x = 150 + gap + j * (cw + gap); d.text((x + 2, y + 4), h, font=FB, fill=col); d.text((x + 2, y + 38), c, font=F[20], fill=T2)
        im.paste(Image.open(os.path.join(S, *f_.split('/'))).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
y = 70 + 2 * (lab + 30 + ch + gap); d.text((gap, y + lab + ch // 2), '复飞 A\n观察', font=FB, fill=AM, spacing=6)
for j, (n, h) in enumerate(((267, '第 267 帧 · 右键观察'), (270, '第 270 帧 · V 回驾驶座'), (275, '第 275 帧 · V 回追尾，观察角度保留'), (278, '第 278 帧 · Home，此后回到追尾'))):
    x = 150 + gap + j * (cw + gap); d.text((x + 2, y + 4), h, font=FB, fill=AM); d.text((x + 2, y + 38), '复飞 A 原图 · 读数遮盖（复飞 B 同一组按键）', font=F[20], fill=T2)
    im.paste(photo('A', n, 1080, True).resize((cw, ch), Image.LANCZOS), (x, y + lab))
d.text((gap, y + lab + ch + 20), '连续录像没有手动观察的画面；样板里右键只记下状态（标签注明），实拍效果看复飞原图（F）。', font=F[22], fill=T2)
im.save(os.path.join(W, 'drive-07-首次切换与复飞.png')); print('07', im.size)
# ---------- pixel check ----------
boxes = json.load(open(os.path.join(S, 'overlay-boxes.json'), encoding='utf-8'))
def keep(rel, shape):
    m = np.ones(shape[:2], bool)
    for x0, y0, x1, y1 in boxes[rel]:
        m[max(0, y0 - 3):y1 + 3, max(0, x0 - 3):x1 + 3] = False
    return m
def diff(rel, ref_img):
    a = np.asarray(Image.open(os.path.join(S, *rel.split('/'))).convert('RGB'), dtype=np.int16); o = np.asarray(ref_img, dtype=np.int16); assert a.shape == o.shape, rel
    return int(np.abs(a - o)[keep(rel, a.shape)].max())
def psnr_down(rel, ref_img):
    a = Image.open(os.path.join(S, *rel.split('/'))).convert('RGB'); m = keep(rel, (1080, 1920))
    m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((1280, 720), Image.NEAREST)) > 0
    b = np.asarray(a.resize((1280, 720), Image.BOX), dtype=np.float64); o = np.asarray(ref_img, dtype=np.float64); mse = ((b - o) ** 2)[m].mean(); return round(10 * math.log10(255 ** 2 / mse), 2)
pc = {'720exact': {}, '1080psnr': {}, 'reflightExact': {}}
for k, n, _, _ in KF:
    for v in ('seat', 'chase'):
        pc['720exact']['keyframes/720/%s-%s' % (k, v)] = diff('keyframes/720/%s-%s.png' % (k, v), orig(v, n))
        pc['1080psnr']['keyframes/1080/%s-%s' % (k, v)] = psnr_down('keyframes/1080/%s-%s.png' % (k, v), orig(v, n))
for n, k, _ in CUT:
    for v in ('seat', 'chase'):
        pc['720exact']['reduced/720/%s-%s' % (k, v)] = diff('reduced/720/%s-%s.png' % (k, v), orig(v, n))
for fl, n in (('A', 6), ('B', 260)):
    pc['720exact']['firstswitch/720/%s-0seat' % fl] = diff('firstswitch/720/%s-f%d-0seat.png' % (fl, n), orig('seat', n))
    pc['720exact']['firstswitch/720/%s-3continuous' % fl] = diff('firstswitch/720/%s-f%d-3continuous.png' % (fl, n + 1), orig('chase', n + 1))
    for r in (720, 1080):
        pc['reflightExact']['firstswitch/%d/%s-hidden' % (r, fl)] = diff('firstswitch/%d/%s-f%d-1first-hidden.png' % (r, fl, n), photo(fl, n, r, True))
        pc['reflightExact']['firstswitch/%d/%s-readings' % (r, fl)] = diff('firstswitch/%d/%s-f%d-2first-readings.png' % (r, fl, n), photo(fl, n, r))
# the sample's own box never covers the installed chase plate of a re-flight frame shown as captured
pc['plateClear'] = {}
for fl, n in (('A', 6), ('B', 260)):
    for r in (720, 1080):
        pl = next(p for p in ref[fl]['photos'] if p['n'] == n)['res'][str(r)]['hiding']['blankPlate']
        pc['plateClear']['firstswitch/%d/%s' % (r, fl)] = all(b[2] < pl[0] or b[1] > pl[3] for b in boxes['firstswitch/%d/%s-f%d-2first-readings.png' % (r, fl, n)])
pix = {'passed': max(pc['720exact'].values()) <= 1 and max(pc['reflightExact'].values()) <= 1 and min(pc['1080psnr'].values()) >= 35 and all(pc['plateClear'].values()),
       'maxDiff720': max(pc['720exact'].values()), 'maxDiffReflight': max(pc['reflightExact'].values()), 'minPsnr1080DownToOriginal': min(pc['1080psnr'].values()), 'detail': pc,
       'playbackWebp': {v: {'minPsnr': min(r['psnr'] for r in man['views'][v]['frames']), 'meanPsnr': round(sum(r['psnr'] for r in man['views'][v]['frames']) / 311, 2)} for v in man['views']}}
json.dump(pix, open(os.path.join(S, 'pixel-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('pixel', json.dumps({k: v for k, v in pix.items() if k != 'detail'}))
# ---------- the clips ----------
NM = {' ': '空格 播放 / 暂停', 'ArrowLeft': '← 上一帧', 'ArrowRight': '→ 下一帧', 'x': 'X 制动（样板在第 56 帧等这一下）', 'c': 'C 交给导航（停稳时）', 'h': 'H 读数 显示 / 隐藏',
      'v': 'V 切换驾驶座 / 追尾（播放时刻不变）'}
KF_ = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 20); os.makedirs(os.path.join(W, 'clips'), exist_ok=True); counts = {}
for name in ('09-drive', '10-first-switch-b'):
    src = os.path.join(S, 'clips', name); frames = sorted(glob.glob(os.path.join(src, 'f*.png'))); keys = json.load(open(os.path.join(src, 'keys.json')))
    tmp = os.path.join(W, 'clipframes'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for n, fp in enumerate(frames):
        img = Image.open(fp).convert('RGB'); recent = [k for f, k in keys if 0 <= n - f < 25]
        if recent:
            dd = ImageDraw.Draw(img); t = '按键 · ' + NM.get(recent[-1], recent[-1]); w = dd.textlength(t, font=KF_); x0_, y0_ = 640 - (w + 28) / 2, 10; x1_, y1_ = x0_ + w + 28, y0_ + 36
            dd.rectangle((x0_, y0_, x1_, y1_), fill=(8, 12, 14), outline=(125, 145, 148), width=2); dd.text((x0_ + 14, y0_ + 5), t, font=KF_, fill=(233, 239, 237))
        img.save(os.path.join(tmp, 'f%03d.png' % n))
    subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(tmp, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart',
                    os.path.join(W, 'clips', name + '.mp4')], check=True)
    counts[name] = len(frames)
    if name == '09-drive':
        n_ = len(frames); pick = sorted(set(min(n_ - 1, max(0, round(n_ * f))) for f in (0, .04, .1, .17, .24, .31, .4, .5, .6, .7, .82, .97)))
        sw_, sh_ = 640, 360; im = Image.new('RGB', (3 * sw_ + 4 * 8, 70 + 30 + ((len(pick) + 2) // 3) * (sh_ + 34) + 8), BG); d = ImageDraw.Draw(im)
        d.text((8, 16), '短片 %.1f s（实时）：第 6 帧首次按 V（复飞 A 首帧）→ 读数开关 → 等 X → 停稳等 C → 逐帧 → 入泊' % (n_ * .04), font=F[34], fill=T1)
        for i, n in enumerate(pick):
            x = 8 + (i % 3) * (sw_ + 8); y = 70 + 30 + (i // 3) * (sh_ + 34)
            im.paste(Image.open(os.path.join(tmp, 'f%03d.png' % n)).convert('RGB').resize((sw_, sh_), Image.LANCZOS), (x, y)); d.text((x + 4, y + sh_ + 4), '%.2f s' % (n * .04), font=F[18], fill=T2)
        im.save(os.path.join(W, 'drive-06-短片逐帧.png')); print('06', im.size)
    shutil.rmtree(tmp)
print('clips', counts)
