# ART-UI-07-MOTION (Claude): review images and clip files from motion_shots.js output.
#   motion-01-关键帧-1080p.png      the 16 keyframes at 1080p (scaled to fit)
#   motion-02-关键帧-720p.png       six of them as real 720p pixels at 1:1
#   clips/<name>.mp4 / .gif         the three short clips (25 fps, H.264 1080p; GIF 960 px for quick viewing)
#   motion-03-短样逐帧.png          eight frames from each clip with their clock time
# Usage: python compose_motion.py <motion work dir> <ffmpeg exe>
import sys, os, json, glob, subprocess
from PIL import Image, ImageDraw, ImageFont
W, FF = sys.argv[1], sys.argv[2]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 22, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)
KF = [('k01-quote', '报价展开', 'Enter 后报价块原位展开'), ('k02-qty-change', '改量（反例）', '数字原位更新，不强调'), ('k03-saving', '保存中', '主按钮"保存中…"，不可重按'),
      ('k04-save-failed', '保存失败（反例）', '划线失效，不播成交'), ('k05-receipt-emphasis', '成交回执', '写盘成功：青色亮带一次'), ('k06-receipt', '回执静止', '余额 2662，亮带结束'),
      ('k07-fetch', 'F3 · 空车取货', '目标货位琥珀虚线'), ('k08-gripped', '抓取完成', 'cargo.gripped：货位 4 8→4'), ('k09-stored', '载货入库', 'cargo.received：还要卸清零'),
      ('k10-final-return', '最后空车归位', '页签换搬运车图标'), ('k11-unlock-emphasis', '启航解锁', 'depart.available：亮带一次'), ('k12-unlocked', '可以启航', '琥珀主按钮'),
      ('k13-helm-unlocked', '航行台', '启航栏同时解锁'), ('k14-blocked', '受阻', '车停原位、保留载货'), ('k15-blocked-reason', '受阻 · 按 C', '只写一句原因'), ('k16-reduced-quote', '减少动态效果', '报价即时展开')]


def label(d, x, y, head, note):
    d.text((x + 2, y + 8), head, font=FB, fill=AM); d.text((x + 12 + d.textlength(head, font=FB), y + 10), note, font=F[20], fill=T2)


cw, ch, gap, lab, top = 640, 360, 14, 44, 70
im = Image.new('RGB', (4 * cw + 5 * gap, top + 4 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '动效第一套 · 16 个关键帧（1080p，缩放）：启明港卖出 4 U 工程配件 → 搬运车出货 → 启航解锁', font=F[34], fill=T1)
for i, (k, head, note) in enumerate(KF):
    x = gap + (i % 4) * (cw + gap); y = top + (i // 4) * (lab + ch + gap); label(d, x, y, head, note)
    im.paste(Image.open(os.path.join(S, 'keyframes', '1080', k + '.png')).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'motion-01-关键帧-1080p.png')); print('MOTION 01', im.size)
SIX = ['k01-quote', 'k04-save-failed', 'k05-receipt-emphasis', 'k08-gripped', 'k10-final-return', 'k12-unlocked']
cw, ch = 1280, 720; im = Image.new('RGB', (2 * cw + 3 * gap, top + 3 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '同状态 720p 原始像素（1:1）', font=F[34], fill=T1)
for i, k in enumerate(SIX):
    head, note = next((h, n) for kk, h, n in KF if kk == k); x = gap + (i % 2) * (cw + gap); y = top + (i // 2) * (lab + ch + gap); label(d, x, y, head, note)
    im.paste(Image.open(os.path.join(S, 'keyframes', '720', k + '.png')).convert('RGB'), (x, y + lab))
im.save(os.path.join(W, 'motion-02-关键帧-720p.png')); print('MOTION 02', im.size)
CL = [('01-bench-switch', '切台', 'F3 → F1（中途打断）→ F2 → F3 → F2（中途打断）→ F1'), ('02-deal-and-failure', '成交与失败', '报价展开 → 改量 → 确认 → 保存失败 → 重新报价 → 成交回执'),
      ('03-store-and-unlock', '入库与解锁', '载货入库 → 最后空车归位 → 启航解锁')]
os.makedirs(os.path.join(W, 'clips'), exist_ok=True)
strips = []
for name, head, note in CL:
    src = os.path.join(S, 'clips', name); frames = sorted(glob.glob(os.path.join(src, 'f*.png'))); mp4 = os.path.join(W, 'clips', name + '.mp4'); gif = os.path.join(W, 'clips', name + '.gif')
    subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', mp4], check=True)
    subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-vf',
                    'scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', gif], check=True)
    print('CLIP', name, len(frames), 'frames', os.path.getsize(mp4), os.path.getsize(gif))
    pick = [frames[round(i * (len(frames) - 1) / 7)] for i in range(8)]; strips.append((head, note, pick))
sw, sh = 480, 270; im = Image.new('RGB', (8 * sw + 9 * 8, top + 3 * (lab + sh + 34) + 8), BG); d = ImageDraw.Draw(im)
d.text((8, 16), '三个短样逐帧（每段等距取 8 帧，帧下是样板时钟）', font=F[34], fill=T1)
for r, (head, note, pick) in enumerate(strips):
    y = top + r * (lab + sh + 34); label(d, 8, y, head, note)
    for i, f in enumerate(pick):
        x = 8 + i * (sw + 8); im.paste(Image.open(f).convert('RGB').resize((sw, sh), Image.LANCZOS), (x, y + lab))
        d.text((x + 4, y + lab + sh + 4), '%.2f s' % (int(os.path.basename(f)[1:4]) * .04), font=F[20], fill=T2)
im.save(os.path.join(W, 'motion-03-短样逐帧.png')); print('MOTION 03', im.size)
