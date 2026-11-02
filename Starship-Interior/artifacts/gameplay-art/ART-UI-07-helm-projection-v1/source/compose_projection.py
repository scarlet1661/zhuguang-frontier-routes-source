# ART-UI-07-HELM-PROJECTION (Claude): review images and the clip files from projection_shots.js output.
#   projection-01-驾驶座-1080p.png        seat keyframes (1080p, scaled)
#   projection-02-追尾-1080p.png          chase keyframes (1080p, scaled)
#   projection-03-720p对照.png            the same states as real 720p pixels (1:1) beside 1080p scaled to the same size
#   projection-04-减少动态效果终态.png     16 ms after X, C, V and an alert: normal motion vs reduced motion
#   clips/05-helm-projection.mp4 / .gif, projection-05-短样逐帧.png    the keyboard-interrupted clip (25 fps)
# Usage: python compose_projection.py <work dir> <ffmpeg exe>
import sys, os, glob, json, subprocess
from PIL import Image, ImageDraw, ImageFont
W, FF = sys.argv[1], sys.argv[2]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)
KF = {'p01-seat-auto': ('导航进港', '12 m/s · 距港 296 m（原生 autoApproach）；可离座 · X 制动'),
      'p02-seat-braking': ('X 交回手动 · 制动中', '模式字 120 ms 换成"制动"；细刻度流速随航速放慢'),
      'p03-seat-idle': ('X 后 600 ms · 待命', '0 m/s · 293 m（原生 manualAfter600ms）；刻度停住；C 导航接管'),
      'p04-seat-resumed': ('C 重新接管 · 加速', '"进港"，刻度重新流动'),
      'p05-seat-paused': ('暂停', '动态读数一律 —，地点保留；无一次性动效'),
      'p06-seat-terminal': ('打开终端', '终端暂缓；同暂停的呈现规则'),
      'p12-seat-save-failed': ('HUD 告警 · 保存失败', '只有必须立刻处理的才上 HUD；C 重试'),
      'p14-seat-near': ('同一趟 · 130 m', '远望站按 296/d 放大到 2.3 倍，星空不动'),
      'p07-chase-auto': ('追尾 · 导航进港', 'ExteriorReadout：远望站 · 进港 / 12 m/s · 距港 296 m'),
      'p08-chase-braking': ('追尾 · 制动', '同一投影，读数板取代主仪表'),
      'p09-chase-idle': ('追尾 · 待命', '0 m/s · 距港 293 m'),
      'p10-chase-resumed': ('追尾 · C 重新接管', '进港，加速'),
      'p11-chase-paused': ('追尾 · 暂停', 'Readout 为 —，距港栏按条件不出现'),
      'p13-chase-collision-stop': ('追尾 · HUD 告警', '防撞停车，船减速到停')}


def label(d, x, y, head, note):
    d.text((x + 2, y + 8), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 10), note, font=F[20], fill=T2)


def grid(keys, title, out, cols=3, cw=864, ch=486, gap=14, lab=44, top=70):
    rows = (len(keys) + cols - 1) // cols
    im = Image.new('RGB', (cols * cw + (cols + 1) * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im); d.text((gap, 16), title, font=F[34], fill=T1)
    for i, k in enumerate(keys):
        x = gap + (i % cols) * (cw + gap); y = top + (i // cols) * (lab + ch + gap); label(d, x, y, *KF[k])
        im.paste(Image.open(os.path.join(S, 'keyframes', '1080', k + '.png')).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(W, out)); print(out, im.size)


SEAT = ['p01-seat-auto', 'p02-seat-braking', 'p03-seat-idle', 'p04-seat-resumed', 'p05-seat-paused', 'p06-seat-terminal', 'p12-seat-save-failed', 'p14-seat-near']
CHASE = ['p07-chase-auto', 'p08-chase-braking', 'p09-chase-idle', 'p10-chase-resumed', 'p11-chase-paused', 'p13-chase-collision-stop']
grid(SEAT, '驾驶座 · 启明 → 远望同一趟进港：导航进近 → X 交回手动并减速 → C 重新接管（1080p，缩放）', 'projection-01-驾驶座-1080p.png')
grid(CHASE, '追尾 · 同一趟进港，读数板按 FWayfarerUIPresentation::ExteriorReadout（1080p，缩放）', 'projection-02-追尾-1080p.png')
PAIRS = ['p01-seat-auto', 'p03-seat-idle', 'p05-seat-paused', 'p09-chase-idle']; cw, ch, gap, lab, top = 1280, 720, 14, 44, 70
im = Image.new('RGB', (2 * cw + 3 * gap, top + len(PAIRS) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '720p 原始像素（左，1:1）与 1080p 同状态（右，缩到同尺寸）', font=F[34], fill=T1)
for i, k in enumerate(PAIRS):
    y = top + i * (lab + ch + gap)
    for j, r in enumerate(('720', '1080')):
        x = gap + j * (cw + gap); label(d, x, y, KF[k][0] + ' · ' + r + 'p', '' if j else KF[k][1])
        im.paste(Image.open(os.path.join(S, 'keyframes', r, k + '.png')).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'projection-03-720p对照.png')); print('03', im.size)
RED = [('r01-x-braking', 'X'), ('r02-c-resumed', 'C'), ('r03-v-chase', 'V'), ('r04-save-failed', '保存失败')]; cw, ch = 960, 540
im = Image.new('RGB', (2 * cw + 3 * gap, top + len(RED) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '"减少动态效果"终态：事件后 16 ms，左为常规动效（过渡中），右为减少动态效果（已是终态）', font=F[34], fill=T1)
for i, (k, ev) in enumerate(RED):
    y = top + i * (lab + ch + gap)
    for j, (src, head) in enumerate(((os.path.join(S, 'normal16', k + '.png'), '常规'), (os.path.join(S, 'reduced', '1080', k + '.png'), '减少动态效果'))):
        x = gap + j * (cw + gap); label(d, x, y, '%s · %s 后 16 ms' % (head, ev), '')
        im.paste(Image.open(src).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'projection-04-减少动态效果终态.png')); print('04', im.size)
src = os.path.join(S, 'clips', '05-helm-projection'); os.makedirs(os.path.join(W, 'clips'), exist_ok=True); frames = sorted(glob.glob(os.path.join(src, 'f*.png')))
keys = dict(json.load(open(os.path.join(src, 'keys.json'))))
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', os.path.join(W, 'clips', '05-helm-projection.mp4')], check=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-vf', 'scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', os.path.join(W, 'clips', '05-helm-projection.gif')], check=True)
pick = [0, 11, 19, 30, 46, 71, 96, 98, 116, 131]; sw, sh = 480, 270; cols = 5
im = Image.new('RGB', (cols * sw + (cols + 1) * 8, top + lab + 2 * (sh + 40) + 8), BG); d = ImageDraw.Draw(im)
d.text((8, 16), '短样 6.0 s（25 fps，样板时钟）：X → 制动中按 C → X 停稳 → C → V 再 80 ms 内 V → P → P', font=F[34], fill=T1)
label(d, 8, top, '键盘随时打断', '模式字从当前不透明度重起；换视角从当前位置折返；暂停与恢复不播一次性动效')
for i, n in enumerate(pick):
    x = 8 + (i % cols) * (sw + 8); y = top + lab + (i // cols) * (sh + 40)
    im.paste(Image.open(frames[n]).convert('RGB').resize((sw, sh), Image.LANCZOS), (x, y))
    pressed = [k for f, k in keys.items() if int(f) <= n and n - int(f) <= 1]
    d.text((x + 4, y + sh + 6), '%.2f s%s' % (n * .04, ('  · 按 ' + pressed[-1].upper()) if pressed else ''), font=F[20], fill=T2)
im.save(os.path.join(W, 'projection-05-短样逐帧.png')); print('05', im.size, len(frames), 'frames')
