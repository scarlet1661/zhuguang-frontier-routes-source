# ART-UI-07-HELM (Claude): review images and the clip files from helm_shots.js output.
#   helm-01-关键帧-1080p.png    the 18 helm keyframes at 1080p (scaled to fit)
#   helm-02-关键帧-720p.png     four of them as real 720p pixels at 1:1
#   clips/04-helm-modes.mp4 / .gif, helm-03-短样逐帧.png    mode change, owner switch, alert in and out (25 fps)
# Usage: python compose_helm.py <helm work dir> <ffmpeg exe>
import sys, os, glob, subprocess
from PIL import Image, ImageDraw, ImageFont
W, FF = sys.argv[1], sys.argv[2]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)
KF = [('h01-berth-cargo', '停靠 · 装卸中', '读数板只剩停靠/目的地/启航，启航挂进度环'), ('h02-berth-reason', '按 C', '"还要卸 4 U。"'), ('h03-berth-ready', '可以启航', '车已归位'),
      ('h04-depart-seat', '自动离站 · 驾驶座', '主仪表四栏；距离；可离座'), ('h05-climb-seat', '离港爬升', '至进近点 约 N 秒'), ('h06-quantum-seat', '量子航行 · 驾驶座', '航速换成 km/s'),
      ('h07-quantum-outside', '量子航行 · 船外', 'V 后归读数板，主仪表不再画'), ('h08-orbital-outside', '轨道进近', 'ETA 继续倒数'), ('h09-arrive-outside', '进港', '无 ETA，改显示距离'),
      ('h10-manual-guide', 'C 接管 · 手动', '第四栏换引导点与方位；C 自动停靠 / X 制动'), ('h11-braking', '制动', 'X 键帽收起'), ('h12-autodock', 'C 自动停靠', '自动停靠中不出动作键'),
      ('h13-relay-deliver', '远望站停靠 · 按 C', '"已到目的地，请先卸货结算。"'), ('h14-save-failed-seat', '保存失败 · 驾驶座', '告警条在主仪表上方'), ('h15-save-failed-outside', '保存失败 · 船外', '同一告警在读数板上方'),
      ('h16-stop-over-cold', '防撞停车 + 冷却故障', '按 Read() 优先级只显示防撞停车'), ('h17-ramp', '舷梯收拢', '琥珀三角，推进锁定'), ('h18-bypass-limit', '旁路限速', '航速下注"上限 100 m/s"')]


def label(d, x, y, head, note):
    d.text((x + 2, y + 8), head, font=FB, fill=AM); d.text((x + 12 + d.textlength(head, font=FB), y + 10), note, font=F[20], fill=T2)


cw, ch, gap, lab, top = 864, 486, 14, 44, 70; rows = (len(KF) + 2) // 3
im = Image.new('RGB', (3 * cw + 4 * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '航行台接驾驶投影 · 18 个关键帧（1080p，缩放）：停靠门槛 → 自动航程 → 手动接管 → 告警', font=F[34], fill=T1)
for i, (k, head, note) in enumerate(KF):
    x = gap + (i % 3) * (cw + gap); y = top + (i // 3) * (lab + ch + gap); label(d, x, y, head, note)
    im.paste(Image.open(os.path.join(S, 'keyframes', '1080', k + '.png')).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'helm-01-关键帧-1080p.png')); print('HELM 01', im.size)
FOUR = ['h06-quantum-seat', 'h10-manual-guide', 'h14-save-failed-seat', 'h01-berth-cargo']; cw, ch = 1280, 720
im = Image.new('RGB', (2 * cw + 3 * gap, top + 2 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im); d.text((gap, 16), '同状态 720p 原始像素（1:1）', font=F[34], fill=T1)
for i, k in enumerate(FOUR):
    head, note = next((h, n) for kk, h, n in KF if kk == k); x = gap + (i % 2) * (cw + gap); y = top + (i // 2) * (lab + ch + gap); label(d, x, y, head, note)
    im.paste(Image.open(os.path.join(S, 'keyframes', '720', k + '.png')).convert('RGB'), (x, y + lab))
im.save(os.path.join(W, 'helm-02-关键帧-720p.png')); print('HELM 02', im.size)
src = os.path.join(S, 'clips', '04-helm-modes'); os.makedirs(os.path.join(W, 'clips'), exist_ok=True); frames = sorted(glob.glob(os.path.join(src, 'f*.png')))
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', os.path.join(W, 'clips', '04-helm-modes.mp4')], check=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-vf', 'scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', os.path.join(W, 'clips', '04-helm-modes.gif')], check=True)
pick = [frames[i] for i in (10, 15, 24, 37, 40, 62, 66, 87)]; sw, sh = 480, 270
im = Image.new('RGB', (8 * sw + 9 * 8, top + lab + sh + 40), BG); d = ImageDraw.Draw(im); d.text((8, 16), '短样：航行台模式切换、换视角、告警出现与清除（4.2 s，帧下是样板时钟）', font=F[34], fill=T1)
label(d, 8, top, '量子充能 → 量子航行 → V → 保存失败 → C 重试', '模式文字 120 ms，换视角 150 ms，告警 140 ms 淡入、清除即消失')
for i, f in enumerate(pick):
    x = 8 + i * (sw + 8); im.paste(Image.open(f).convert('RGB').resize((sw, sh), Image.LANCZOS), (x, top + lab)); d.text((x + 4, top + lab + sh + 6), '%.2f s' % (int(os.path.basename(f)[1:4]) * .04), font=F[20], fill=T2)
im.save(os.path.join(W, 'helm-03-短样逐帧.png')); print('HELM 03', im.size, len(frames), 'frames')
