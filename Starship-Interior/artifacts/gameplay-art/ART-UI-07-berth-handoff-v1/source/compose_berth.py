# ART-UI-07-BERTH-HANDOFF (Claude, MAIN305): review images and the clip from berth_shots.js output (one BR-002 run, seat view).
#   berth-01-三个时刻.png        stopped (not docked) / docked and the delivery / the carrier really starts, then stores
#   berth-02-读法局部.png        1:1 crops of what tells them apart: tabs, console, docked plate and alert; the F3 job pane and hold plan
#   berth-03-全程关键帧.png      all thirteen keyframes in order (1080p scaled)
#   berth-04-720p对照.png        720p pixels (1:1) beside 1080p scaled to the same size
#   berth-05-减少动态效果终态.png 16 ms after each event: normal motion vs reduced motion
#   berth-06-短样逐帧.png, clips/07-berth-handoff.mp4 / .gif   the keyboard-driven clip (25 fps, keys shown in a dashed box)
#   berth-07-实机原图对照.png    the run's ten client frames (installed UI) beside the same instants in the sample
# Usage: python compose_berth.py <work dir> <ffmpeg exe> <游戏 root>
import sys, os, glob, json, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont
W, FF, ROOT = sys.argv[1:4]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 22, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)
NOTE = {'k01': ('导航进港 · 实拍', '12.8 m/s、距港 296 m；X 制动可按'),
        'k02': ('手动停稳 · 实拍 292 m', '0 m/s、待命；只有 C「自动停靠」可按，F2 暗、无键帽，按了不响应'),
        'k03': ('自动对位 · 实拍', '<1 m/s、距港 125 m 转入自动对位：模式「自动停靠」，F2 仍暗，无交付'),
        'k04': ('已停靠 · 实拍', 'Dock = 远望站：F2 亮起带键帽，通知「已停靠 · 可卸货结算」，读数板出现「交付并卸货 Enter」'),
        'k05': ('交付写盘失败 · 实拍', '留在航行台：一行原因、原位「重试交付」；758 CR、24 U 不变，没有搬运车'),
        'k06': ('交付成交 · 实拍', '切到作业台：回执 +1630 CR，搬运车出现，空车去货位 1；在船 24、还要卸 20'),
        'k07': ('首车抓货 · 实拍', '货位 1 清空、在船 16 U，载货入库；还要卸仍 20 U'),
        'k08': ('首车入库 · 实拍', '收货区 8 U，还要卸 12 U，货位 1 打勾，空车返回'),
        'k09': ('卸货中 · F2 交易 · 实拍', '可浏览；卖出原位灰态，挂进度环，无键帽，Enter 无效'),
        'k10': ('卸货中 · F2 委托', '接单原位灰态，挂进度环'), 'k11': ('卸货中 · F2 升级', '查看价格原位灰态，挂进度环'),
        'k12': ('卸货中 · F1', '停靠读数板：货舱 16 / 24 U，启航位挂进度环'),
        'k13': ('卸完归位 · 实拍', '已归位、已入库 20 U，搬运车消失，在船 4 U（自营矿料）')}


def kf(r, k):
    return Image.open(os.path.join(S, 'keyframes', r, k + '.png')).convert('RGB')


def head(d, x, y, k):
    h, n = NOTE[k[:3]]; d.text((x + 2, y + 4), h, font=FB, fill=AM); d.text((x + 2, y + 36), n, font=F[20], fill=T2)


def sheet(out, title, rows, cw=864, ch=486, gap=14, lab=70, top=70, left=150):
    cols = max(len(r[1]) for r in rows); rh = lab + ch + gap
    im = Image.new('RGB', (left + cols * (cw + gap) + gap, top + len(rows) * rh + gap), BG); d = ImageDraw.Draw(im); d.text((gap, 16), title, font=F[34], fill=T1)
    for i, (rowname, keys) in enumerate(rows):
        y = top + i * rh
        for li, ln in enumerate(rowname.split('\n')):
            d.text((gap, y + lab + ch // 2 - 30 + li * 32), ln, font=FB, fill=T1)
        for j, k in enumerate(keys):
            x = left + gap + j * (cw + gap); head(d, x, y, k); im.paste(kf('1080', k).resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(W, out)); print(out, im.size)


sheet('berth-01-三个时刻.png', '三个时刻：船已停稳（未停靠）→ 游戏已确认停靠、可交付 → 搬运车真正开始卸货（同一趟 BR-002，1080p 缩放）',
      [('船已停稳\n未停靠', ['k02-stopped', 'k03-auto-align']), ('已确认停靠\n可交付', ['k04-berthed', 'k05-delivery-refused']),
       ('搬运车\n开始卸货', ['k06-delivered-fetch', 'k07-first-carry', 'k08-first-received'])])
gap, lab, top = 14, 70, 70
CROPS = [('k02-stopped', [(30, 20, 640, 92), (440, 806, 1500, 1060)]), ('k03-auto-align', [(30, 20, 640, 92), (440, 806, 1500, 1060)]),
         ('k04-berthed', [(30, 20, 640, 92), (780, 24, 1140, 96), (440, 806, 1500, 1060)]), ('k05-delivery-refused', [(30, 20, 640, 92), (440, 690, 1500, 1060)])]
colw = 1070; im = Image.new('RGB', (gap + 4 * (colw + gap), top + lab + 600 + gap + lab + 944 + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '读法局部（1080p 原始像素）：上排页签、通知、驾驶仪与停靠读数板；下排作业栏与货舱图（交付成交 → 首车抓货 → 首车入库）', font=F[34], fill=T1)
for i, (k, cs) in enumerate(CROPS):
    x = gap + i * (colw + gap); head(d, x, top, k); y = top + lab; fr = kf('1080', k)
    for c in cs:
        part = fr.crop(c); im.paste(part, (x, y)); y += part.size[1] + 8
y0 = top + lab + 600 + gap
# the hold plan, and under it the top of the job pane (state, still to unload, bays)
for i, k in enumerate(['k06-delivered-fetch', 'k07-first-carry', 'k08-first-received', 'k13-parked']):
    x = gap + i * (colw + gap); head(d, x, y0, k); fr = kf('1080', k)
    im.paste(fr.crop((380, 300, 1300, 880)), (x, y0 + lab)); im.paste(fr.crop((1328, 104, 1888, 440)), (x, y0 + lab + 590))
im.save(os.path.join(W, 'berth-02-读法局部.png')); print('02', im.size)
ALL = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(S, 'keyframes', '1080', '*.png')))
sheet('berth-03-全程关键帧.png', '全程关键帧（同一趟 BR-002，Berth305/r2；标「实拍」的为同一时刻的客户端原图，已清除现装界面）',
      [('', ALL[i:i + 4]) for i in range(0, len(ALL), 4)], cw=640, ch=360, left=0)
PAIRS = ['k02-stopped', 'k05-delivery-refused', 'k07-first-carry']; cw, ch = 1280, 720
im = Image.new('RGB', (2 * cw + 3 * gap, top + len(PAIRS) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '720p 原始像素（左，1:1）与 1080p 同状态（右，缩到同尺寸）；720p 回执金额与 CR 同行', font=F[34], fill=T1)
for i, k in enumerate(PAIRS):
    y = top + i * (lab + ch + gap)
    for j, r in enumerate(('720', '1080')):
        x = gap + j * (cw + gap); d.text((x + 2, y + 18), NOTE[k[:3]][0] + ' · ' + r + 'p', font=FB, fill=AM); im.paste(kf(r, k).resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'berth-04-720p对照.png')); print('04', im.size)
RED = [('r01-docked', '停靠写盘成功'), ('r02-delivery-refused', '交付写盘失败'), ('r03-delivery-accepted', '交付成交'), ('r04-first-grip', '首车抓货'), ('r05-first-store', '首车入库')]; cw, ch = 960, 540
im = Image.new('RGB', (2 * cw + 3 * gap, top + len(RED) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '"减少动态效果"终态：事件后 16 ms，左为常规动效（过渡中），右为减少动态效果（已是终态）', font=F[34], fill=T1)
for i, (k, ev) in enumerate(RED):
    y = top + i * (lab + ch + gap)
    for j, (src, h) in enumerate(((os.path.join(S, 'normal16', k + '.png'), '常规'), (os.path.join(S, 'reduced', '1080', k + '.png'), '减少动态效果'))):
        x = gap + j * (cw + gap); d.text((x + 2, y + 18), '%s · %s 后 16 ms' % (h, ev), font=FB, fill=AM); im.paste(Image.open(src).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'berth-05-减少动态效果终态.png')); print('05', im.size)
# the clip: the key just pressed sits in a dashed box at the bottom left for 0.8 s (review overlay, not part of the sample)
src = os.path.join(S, 'clips', '07-berth-handoff'); frames = sorted(glob.glob(os.path.join(src, 'f*.png'))); keys = json.load(open(os.path.join(src, 'keys.json')))
tmp = os.path.join(W, 'clipframes'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
NAME = {'press x': 'X 制动', 'press c': 'C 自动停靠', 'press F3': 'F3 作业', 'press Enter': 'Enter', 'press F2': 'F2 靠港', 'press 2': '2 委托'}
KF_ = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 30)
for n, fpath in enumerate(frames):
    im = Image.open(fpath).convert('RGB'); recent = [k for f, k in keys if 0 <= n - f < 20]
    if recent:
        d = ImageDraw.Draw(im); t = '按键 · ' + NAME.get(recent[-1], recent[-1]); w = d.textlength(t, font=KF_)
        x0, y0, x1, y1 = 32, 1000, 32 + w + 36, 1052; d.rectangle((x0, y0, x1, y1), fill=(8, 12, 14))
        for xx in range(int(x0), int(x1), 14):
            d.line((xx, y0, min(xx + 8, x1), y0), fill=(125, 145, 148), width=2); d.line((xx, y1, min(xx + 8, x1), y1), fill=(125, 145, 148), width=2)
        for yy in range(y0, y1, 14):
            d.line((x0, yy, x0, min(yy + 8, y1)), fill=(125, 145, 148), width=2); d.line((x1, yy, x1, min(yy + 8, y1)), fill=(125, 145, 148), width=2)
        d.text((x0 + 18, y0 + 7), t, font=KF_, fill=(233, 239, 237))
    im.save(os.path.join(tmp, 'f%03d.png' % n))
os.makedirs(os.path.join(W, 'clips'), exist_ok=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(tmp, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', os.path.join(W, 'clips', '07-berth-handoff.mp4')], check=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(tmp, 'f%03d.png'), '-vf', 'scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', os.path.join(W, 'clips', '07-berth-handoff.gif')], check=True)
# approach, braking, stopped, F2 (nothing), the navigator, auto-align, docked, refused, retried -> work bench, grip, store, F2, orders
kidx = [f for f, _ in keys]; x_, f2_, c_, en1, en2, f2b, en3, two = kidx[:8]
pick = [0, x_ + 8, f2_ - 2, c_ + 30, c_ + 46, en1 - 4, en1 + 16, en2 + 10, en2 + 72, f2b - 6, f2b + 8, two + 6]
pick = sorted(min(len(frames) - 1, max(0, n)) for n in pick); sw, sh = 400, 225; cols = 6
im = Image.new('RGB', (cols * sw + (cols + 1) * 8, top + 40 + 2 * (sh + 40) + 8), BG); d = ImageDraw.Draw(im)
d.text((8, 16), '短样 %.1f s：进港 → X 停稳 → C 自动停靠 → 已停靠 → 交付失败与重试 → 作业台 → 首车抓货 → 首车入库 → F2 浏览' % (len(frames) * .04), font=F[34], fill=T1)
d.text((10, top), '键盘随时打断；同一趟 BR-002 的实拍时刻用原图，其间按现装规则走、窗外示意；长程飞行与取货按 ×4 播放并在画面上标出', font=F[20], fill=T2)
for i, n in enumerate(pick):
    x = 8 + (i % cols) * (sw + 8); y = top + 40 + (i // cols) * (sh + 40)
    im.paste(Image.open(os.path.join(tmp, 'f%03d.png' % n)).convert('RGB').resize((sw, sh), Image.LANCZOS), (x, y)); d.text((x + 4, y + sh + 6), '%.2f s' % (n * .04), font=F[20], fill=T2)
im.save(os.path.join(W, 'berth-06-短样逐帧.png')); print('06', im.size, len(frames), 'frames')
shutil.rmtree(tmp)
# the run's ten client frames (installed UI) beside the same instants in the sample
fr = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Berth305', 'r2', 'handoff-frames.json'), encoding='utf-8'))['1080']
MAP = [('approach', 'k01-approach'), ('stopped', 'k02-stopped'), ('docking', 'k03-auto-align'), ('berthed', 'k04-berthed'), ('write-failed', 'k05-delivery-refused'),
       ('fetch', 'k06-delivered-fetch'), ('first-carry', 'k07-first-carry'), ('first-received', 'k08-first-received'), ('browse', 'k09-f2-trade-unloading'), ('parked', 'k13-parked')]
cw, ch = 640, 360; cols = 4; rows = (len(MAP) + 1) // 2
im = Image.new('RGB', (cols * (cw + gap) + gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '同一趟 BR-002 的客户端原图（Wayfarer-Preview-305-r2，现装界面）与样板同一时刻（每对左为原图，右为样板）', font=F[34], fill=T1)
for i, (ev, k) in enumerate(MAP):
    r_, c_ = i // 2, (i % 2) * 2; y = top + r_ * (lab + ch + gap); src_p = os.path.join(ROOT, 'Starship-Unreal-Lab', *fr['directory'].split('/'), fr['frames'][ev]['file'])
    for j, (img, h) in enumerate(((Image.open(src_p), '原图 · ' + ev), (kf('1080', k), '样板 · ' + NOTE[k[:3]][0]))):
        x = gap + (c_ + j) * (cw + gap); d.text((x + 2, y + 24), h, font=FB, fill=AM); im.paste(img.convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'berth-07-实机原图对照.png')); print('07', im.size)
