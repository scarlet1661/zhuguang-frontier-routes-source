# ART-UI-07-WINDOW-MOTION (Claude, MAIN306): review images and the clip from window_shots.js output.
#   window-01-四个时刻.png       seat and chase at 0 s / 1.2 s / 2.2 s / 3.2 s, readings hidden (1080p scaled), real or illustrative marked
#   window-02-隐藏读数对照.png   per moment and view: window only | the same moment with readings (the client's own frame at the real
#                                instants, the sample readout at 2.2 s)
#   window-03-视差轨迹.png       the seat's screen x of 远望站, the four beacons and the stars over the run, the client's pixels as dots; under
#                                it the offset from the centreline - what the window has to tell
#   window-04-720p对照.png       720p (1:1) beside 1080p at 2.2 s, both views
#   window-05-短片逐帧.png, clips/08-window-motion.mp4 / .gif   both views side by side, keys in a dashed box
# Usage: python compose_window.py <work dir> <ffmpeg exe> <游戏 root>
import sys, os, glob, json, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont
W, FF, ROOT = sys.argv[1:4]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (18, 20, 22, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM, TE = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71), (95, 211, 195)
MOM = [('k1-0s', '0 s · 实拍', '在中心线上，机头对着机库口'), ('k2-1.2s', '1.2 s · 实拍', '左偏 8.5 m，机库口在右 30°'), ('k3-2.2s', '2.2 s · 示意', '回转中，横偏还在扩大到 13.9 m'),
       ('k4-3.2s', '3.2 s · 实拍', '回到中心线（横偏 1.0 m），机库口在左 2.6°')]
gap, lab, top = 14, 70, 70
kf = lambda r, k: Image.open(os.path.join(S, 'keyframes', r, k + '.png')).convert('RGB')
cw, ch = 640, 360; im = Image.new('RGB', (130 + 4 * (cw + gap) + gap, top + 2 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '横向掠过航标 → 回正泊位：只看窗外（读数隐藏；MAIN306 偏航实测，1080p 缩放；实拍 = 同一时刻客户端原图，示意 = 按实测航迹与游戏投影重建）', font=F[34], fill=T1)
for i, v in enumerate(('seat', 'chase')):
    y = top + i * (lab + ch + gap); d.text((gap, y + lab + ch // 2 - 14), '驾驶座' if v == 'seat' else '追尾', font=FB, fill=T1)
    for j, (k, h, n) in enumerate(MOM):
        x = 130 + gap + j * (cw + gap); d.text((x + 2, y + 4), h, font=FB, fill=TE if '实拍' in h else AM); d.text((x + 2, y + 36), n, font=F[20], fill=T2)
        im.paste(kf('1080', '%s-%s' % (k, v)).resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'window-01-四个时刻.png')); print('01', im.size)
# window only | with readings: the client frame as captured (installed instrument and plate) at the real instants, the readout at 2.2 s
fr = {f['event'] + '-' + f['view']: f for f in json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Helm306', 'r2', 'approach-frames.json'), encoding='utf-8'))['captures']['yaw1080']['frames']}
dirn = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Helm306', 'r2', 'approach-frames.json'), encoding='utf-8'))['captures']['yaw1080']['directory']
EVK = {'k1-0s': 'auto', 'k2-1.2s': 'off_axis', 'k4-3.2s': 'corrected'}; cw, ch = 560, 315
im = Image.new('RGB', (110 + 4 * (cw + gap) + gap, top + 40 + 4 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '隐藏读数对照：先看左列只有窗外，判断船往哪边走、何时回正；右列是同一时刻带读数的画面', font=F[34], fill=T1)
for j, h in enumerate(('驾驶座 · 只看窗外', '驾驶座 · 带读数', '追尾 · 只看窗外', '追尾 · 带读数')):
    d.text((110 + gap + j * (cw + gap) + 2, top + 4), h, font=FB, fill=T1)
for i, (k, h, n) in enumerate(MOM):
    y = top + 40 + i * (lab + ch + gap); d.text((gap, y + lab + ch // 2 - 14), h.split(' · ')[0], font=FB, fill=T1)
    for j, (v, withr) in enumerate((('seat', 0), ('seat', 1), ('chase', 0), ('chase', 1))):
        x = 110 + gap + j * (cw + gap)
        if withr and k in EVK:
            src = os.path.join(ROOT, 'Starship-Unreal-Lab', *dirn.split('/'), fr[EVK[k] + '-' + v]['file']); img = Image.open(src); t = '客户端原图（现装读数）'
        elif withr:
            img = Image.open(os.path.join(S, 'readings', '%s-%s.png' % (k, v))); t = '样板读数（示意时刻）'
        else:
            img = kf('1080', '%s-%s' % (k, v)); t = h
        d.text((x + 2, y + 4), t, font=F[20], fill=TE if ('实拍' in t or '原图' in t) else AM); d.text((x + 2, y + 34), n if j == 0 else '', font=F[18], fill=T2)
        im.paste(img.convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'window-02-隐藏读数对照.png')); print('02', im.size)
# the seat's screen tracks over the run
tr = json.load(open(os.path.join(S, 'tracks.json'), encoding='utf-8')); cams = json.load(open(os.path.join(W, 'cameras.json'), encoding='utf-8'))
PW_, PH_ = 1700, 520; im = Image.new('RGB', (PW_ + 560, top + PH_ + 60 + 260 + 60), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '驾驶座视差轨迹（0–3.2 s，每 0.04 s）：横轴时间，纵轴屏幕横坐标；空心圆 = 客户端实测航标像素', font=F[34], fill=T1)
x0, y0 = 200, top + 20; X = lambda t: x0 + t / 3.2 * PW_; Y = lambda u: y0 + PH_ * (1 - (u + 400) / 2720)
d.rectangle((x0, y0, x0 + PW_, y0 + PH_), outline=(60, 76, 80))
for u in (0, 960, 1920):
    d.line((x0, Y(u), x0 + PW_, Y(u)), fill=(40, 52, 56)); d.text((x0 - 60, Y(u) - 12), str(u), font=F[18], fill=T2)
d.text((x0 - 180, Y(960) - 40), '画面中线', font=F[18], fill=T2); d.text((x0 - 180, Y(0) - 12), '左缘', font=F[18], fill=T2); d.text((x0 - 180, Y(1920) - 12), '右缘', font=F[18], fill=T2)
for t in (0, 1.2, 2.2, 3.2):
    d.line((X(t), y0, X(t), y0 + PH_), fill=(52, 66, 70)); d.text((X(t) - 14, y0 + PH_ + 6), '%.1f s' % t, font=F[18], fill=T2)
COL = {'station': (233, 239, 237), '1-left': (255, 181, 71), '1-right': (255, 181, 71), '2-left': (95, 211, 195), '2-right': (95, 211, 195)}
NAME = {'station': '远望站（泊位外 46 m）', '1-left': '航标 1（泊位外 100 m）', '2-left': '航标 2（泊位外 200 m，最近）'}
for key, c in COL.items():
    pts = [(X(s['t']), Y(q['u'])) for s in tr for q in s['p'] if q['k'] == key and q['z'] > 4 and -400 < q['u'] < 2320]
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) < PW_ / 60:
            d.line((a, b), fill=c, width=4 if key == 'station' else 3)
f_ = cams['seat']['focal1080']; import math
star = [(X(s['t']), Y(960 + f_ * math.tan(max(-1.2, min(1.2, ((s['yaw'] - tr[0]['yaw'] + math.pi) % (2 * math.pi)) - math.pi))))) for s in tr]
for a, b in zip(star, star[1:]):
    d.line((a, b), fill=(140, 120, 200), width=2)
for o in cams['perPoint']:
    if o['view'] == 'seat' and o['event'] in ('auto', 'off_axis', 'corrected'):
        t = {'auto': 0, 'off_axis': 1.2, 'corrected': 3.2}[o['event']]; u = o['native'][0]
        if -400 < u < 2320:
            d.ellipse((X(t) - 9, Y(u) - 9, X(t) + 9, Y(u) + 9), outline=(255, 255, 255), width=2)
lx = x0 + PW_ + 20; ly = y0
for key, c in list(COL.items())[::2] + [('stars', (140, 120, 200))]:
    d.line((lx, ly + 12, lx + 30, ly + 12), fill=c, width=4); d.text((lx + 38, ly), NAME.get(key, '星空（无穷远）'), font=F[18], fill=T2); ly += 34
d.text((lx, ly + 10), '同色两条 = 左右一对', font=F[18], fill=T2)
d.text((lx, ly + 50), '站体与星空几乎同线：远处只随转向动；\n航标偏离星空的部分才是平移视差，\n近的一对 88°/s、远的 25°/s、站体 8°/s', font=F[18], fill=T2, spacing=6)
# under it: the offset from the centreline (what the window has to convey)
y1 = y0 + PH_ + 60; H2 = 200; d.rectangle((x0, y1, x0 + PW_, y1 + H2), outline=(60, 76, 80)); Yx = lambda v: y1 + H2 / 2 - v / 16 * H2 / 2
d.line((x0, Yx(0), x0 + PW_, Yx(0)), fill=(52, 66, 70)); d.text((x0 - 190, Yx(0) - 12), '中心线 0 m', font=F[18], fill=T2)
pts = [(X(s['t']), Yx(s['X'])) for s in tr]
for a, b in zip(pts, pts[1:]):
    d.line((a, b), fill=AM, width=3)
d.text((x0 - 190, y1 + 4), '横偏（左 +）', font=F[18], fill=AM); d.text((x0 + 8, y1 + H2 + 8), '读数参照：横偏 = 实测航迹（隐藏在画面里），越过 0 即回到中心线', font=F[20], fill=T2)
im.save(os.path.join(W, 'window-03-视差轨迹.png')); print('03', im.size)
cw, ch = 1280, 720; im = Image.new('RGB', (2 * cw + 3 * gap, top + 2 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '720p 原始像素（左，1:1）与 1080p 同一时刻（右，缩到同尺寸）：2.2 s', font=F[34], fill=T1)
for i, v in enumerate(('seat', 'chase')):
    y = top + i * (lab + ch + gap)
    for j, r in enumerate(('720', '1080')):
        x = gap + j * (cw + gap); d.text((x + 2, y + 18), '%s · %sp' % ('驾驶座' if v == 'seat' else '追尾', r), font=FB, fill=AM); im.paste(kf(r, 'k3-2.2s-' + v).resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'window-04-720p对照.png')); print('04', im.size)
src = os.path.join(S, 'clips', '08-window-motion'); frames = sorted(glob.glob(os.path.join(src, 'f*.png'))); keys = json.load(open(os.path.join(src, 'keys.json')))
tmp = os.path.join(W, 'clipframes'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
NM = {'press p': 'P 暂停 / 继续', 'down d': '按住 D：接管、右转（打断回放）', 'up d': '松开 D'}; KF_ = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 22)
for n, fp in enumerate(frames):
    img = Image.open(fp).convert('RGB'); recent = [k for f, k in keys if 0 <= n - f < 20]
    if recent:
        dd = ImageDraw.Draw(img); t = '按键 · ' + NM.get(recent[-1], recent[-1]); w = dd.textlength(t, font=KF_); x0_, y0_ = 20, 490; x1_, y1_ = x0_ + w + 28, y0_ + 38
        dd.rectangle((x0_, y0_, x1_, y1_), fill=(8, 12, 14), outline=(125, 145, 148), width=2); dd.text((x0_ + 14, y0_ + 5), t, font=KF_, fill=(233, 239, 237))
    img.save(os.path.join(tmp, 'f%03d.png' % n))
os.makedirs(os.path.join(W, 'clips'), exist_ok=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(tmp, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', os.path.join(W, 'clips', '08-window-motion.mp4')], check=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(tmp, 'f%03d.png'), '-vf', 'scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', os.path.join(W, 'clips', '08-window-motion.gif')], check=True)
n_ = len(frames); pick = sorted(set(min(n_ - 1, max(0, round(n_ * f))) for f in (0, .12, .24, .36, .48, .6, .72, .84, .92, .99)))
sw_, sh_ = 960, 270; im = Image.new('RGB', (2 * sw_ + 3 * 8, top + 30 + ((len(pick) + 1) // 2) * (sh_ + 34) + 8), BG); d = ImageDraw.Draw(im)
d.text((8, 16), '短片 %.1f s（左驾驶座 / 右追尾，读数隐藏）：实测回放 ×0.5，到 1.2 s 与 3.2 s 实拍各停 0.8 s（P），最后按住 D 手动接管' % (n_ * .04), font=F[34], fill=T1)
for i, n in enumerate(pick):
    x = 8 + (i % 2) * (sw_ + 8); y = top + 30 + (i // 2) * (sh_ + 34)
    im.paste(Image.open(os.path.join(tmp, 'f%03d.png' % n)).convert('RGB').resize((sw_, sh_), Image.LANCZOS), (x, y)); d.text((x + 4, y + sh_ + 4), '%.2f s' % (n * .04), font=F[18], fill=T2)
im.save(os.path.join(W, 'window-05-短片逐帧.png')); print('05', im.size, n_, 'frames')
shutil.rmtree(tmp)
