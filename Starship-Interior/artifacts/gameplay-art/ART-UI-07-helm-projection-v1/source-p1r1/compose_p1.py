# ART-UI-07-HELM-PROJECTION P1 (Claude, MAIN302): review images and the clip from approach_shots.js output.
#   approach-01-偏离中心线-前后对照.png   seat and chase: off the centreline -> turning back -> on it (1080p, scaled)
#   approach-02-进近过快-前后对照.png     seat and chase: too fast (no X) / X early / stopped / C (1080p, scaled)
#   approach-03-驾驶仪读数.png            the instrument cropped at 1:1 for every seat keyframe (what the pilot reads)
#   approach-04-720p对照.png              720p pixels (1:1) beside 1080p scaled to the same size
#   approach-05-减少动态效果终态.png       16 ms after X, C, V and an alert: normal motion vs reduced motion
#   clips/06-approach-correction.mp4 / .gif, approach-06-短样逐帧.png   the keyboard-interrupted clip (25 fps)
#   approach-07-实机原图对照.png          the real client frame as captured beside the same instant in P1
#   approach-08-驾驶座方向读法.png        P1r1: the nose, the hangar mouth (between the approach beacons), the beacons and the guide point marked
#   approach-09-追尾减速读法.png          P1r1: the chase frames as captured (hull and station kept) with the plate at 1:1 - the closing speed falling
# Usage: python compose_p1.py <work dir> <ffmpeg exe>
import sys, os, glob, json, subprocess
from PIL import Image, ImageDraw, ImageFont
W, FF = sys.argv[1], sys.argv[2]; S = os.path.join(W, 'shots')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (20, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 24)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)
NOTE = {'a1': ('修正前 · 实测 1.2 s', '横偏 左 8.5 m 琥珀，远望站在机头右 30°；空心菱形是中心线上 90 m 对位点（待取样）'),
        'a2': ('修正后 · 实测 3.2 s', '横偏 1.0 m 变青，远望站回到机头左 2.6°，驾驶座能看到机库口；近处航标在右侧'),
        'a3': ('按 C 当帧 · 实测 3.2 s', '导航接管中，保留 70 m/s；C 键帽隐藏，X 仍可用'),
        'b1': ('修正前 · 实测 3.56 s', '145 m、77.6 m/s，制动需 150.5 m：航速、制动段、建议转琥珀；▲11 仍在加速'),
        'b2': ('按 X 当帧 · 实测 3.56 s', '只改控制方式，航速仍 77.6 m/s；停船点固定在泊位后约 5 m'),
        'b3': ('X 后 0.6 s · 实测 4.16 s', '65.6 m/s、103 m；▼12，接近速度在降；停船点不动，建议仍在'),
        'b4': ('按 C 当帧 · 实测 4.16 s', '导航接管中，保留 65.6 m/s（▼12）；建议和 C 键帽消失；最后 30 m 为示意')}


def label(d, x, y, head, note):
    d.text((x + 2, y + 8), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 10), note, font=F[20], fill=T2)


def kf(r, k):
    return Image.open(os.path.join(S, 'keyframes', r, k + '.png')).convert('RGB')


def sheet(out, title, rows, cw=864, ch=486, gap=14, lab=72, top=70):
    cols = max(len(r[1]) for r in rows); rh = lab + ch + gap
    im = Image.new('RGB', (cols * cw + (cols + 1) * gap + 120, top + len(rows) * rh + gap), BG); d = ImageDraw.Draw(im); d.text((gap, 16), title, font=F[34], fill=T1)
    for i, (rowname, keys) in enumerate(rows):
        y = top + i * rh; d.text((gap, y + lab + ch // 2 - 14), rowname, font=FB, fill=T1)
        for j, k in enumerate(keys):
            x = 120 + gap + j * (cw + gap); head, note = NOTE[k.split('-')[0]]                  # head, then the note on its own line
            d.text((x + 2, y + 6), head, font=FB, fill=AM); d.text((x + 2, y + 38), note, font=F[20], fill=T2)
            im.paste(kf('1080', k).resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(W, out)); print(out, im.size)


sheet('approach-01-偏离中心线-前后对照.png', '偏离中心线 → 转回（MAIN303 实测帧，1080p 缩放）：看机头与远望站、航标之间的偏差和横偏',
      [('驾驶座', ['a1-seat-off-axis', 'a2-seat-corrected', 'a3-seat-c-resumed']), ('追尾', ['a1-chase-off-axis', 'a2-chase-corrected', 'a3-chase-c-resumed'])])
sheet('approach-02-进近过快-前后对照.png', '进近过快 → X 减速 → C 接管（MAIN303 实测帧，1080p 缩放）：看制动段终点与泊位端',
      [('驾驶座', ['b1-seat-brake-advised', 'b2-seat-x-pressed', 'b3-seat-slowing', 'b4-seat-c-resumed']), ('追尾', ['b1-chase-brake-advised', 'b2-chase-x-pressed', 'b3-chase-slowing', 'b4-chase-c-resumed'])])
# the instrument at 1:1 (1080p): what the pilot reads in each step
keys = ['a1-seat-off-axis', 'a2-seat-corrected', 'a3-seat-c-resumed', 'b1-seat-brake-advised', 'b2-seat-x-pressed', 'b3-seat-slowing', 'b4-seat-c-resumed']; crop = (440, 800, 1480, 1050)
cw, ch, gap, lab, top = crop[2] - crop[0], crop[3] - crop[1], 14, 44, 70
im = Image.new('RGB', (2 * cw + 3 * gap, top + 4 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im); d.text((gap, 16), '驾驶仪读数（1080p 原始像素，控制台屏截取）', font=F[34], fill=T1)
for i, k in enumerate(keys):
    x = gap + (i % 2) * (cw + gap); y = top + (i // 2) * (lab + ch + gap); label(d, x, y, NOTE[k.split('-')[0]][0], ''); im.paste(kf('1080', k).crop(crop), (x, y + lab))
im.save(os.path.join(W, 'approach-03-驾驶仪读数.png')); print('03', im.size)
PAIRS = ['a1-seat-off-axis', 'b1-seat-brake-advised', 'b1-chase-brake-advised']; cw, ch = 1280, 720
im = Image.new('RGB', (2 * cw + 3 * gap, top + len(PAIRS) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '720p 原始像素（左，1:1）与 1080p 同状态（右，缩到同尺寸）', font=F[34], fill=T1)
for i, k in enumerate(PAIRS):
    y = top + i * (lab + ch + gap)
    for j, r in enumerate(('720', '1080')):
        x = gap + j * (cw + gap); label(d, x, y, NOTE[k.split('-')[0]][0] + ' · ' + ('驾驶座' if 'seat' in k else '追尾') + ' · ' + r + 'p', '')
        im.paste(kf(r, k).resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'approach-04-720p对照.png')); print('04', im.size)
RED = [('r01-x-braking', 'X'), ('r02-c-takeover', 'C'), ('r03-v-chase', 'V'), ('r04-collision', '防撞停车')]; cw, ch = 960, 540
im = Image.new('RGB', (2 * cw + 3 * gap, top + len(RED) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '"减少动态效果"终态：事件后 16 ms，左为常规动效（过渡中），右为减少动态效果（已是终态）', font=F[34], fill=T1)
for i, (k, ev) in enumerate(RED):
    y = top + i * (lab + ch + gap)
    for j, (src, head) in enumerate(((os.path.join(S, 'normal16', k + '.png'), '常规'), (os.path.join(S, 'reduced', '1080', k + '.png'), '减少动态效果'))):
        x = gap + j * (cw + gap); label(d, x, y, '%s · %s 后 16 ms' % (head, ev), ''); im.paste(Image.open(src).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
im.save(os.path.join(W, 'approach-05-减少动态效果终态.png')); print('05', im.size)
# the real client frame as captured (installed UI) beside the same instant in P1 (installed UI cleared, P1 instrument / plate drawn)
real = json.load(open(os.path.join(W, 'real', 'real.json'), encoding='utf-8')); LAB = os.path.abspath(os.path.join(W, '..', '..', '..', '..', '..'))
CMP = [('a1-seat-off-axis', 'real-offset-off_axis-seat-1080.jpg'), ('b1-seat-brake-advised', 'real-overspeed-brake_advised-seat-1080.jpg'), ('b1-chase-brake-advised', 'real-overspeed-brake_advised-chase-1080.jpg')]
cw, ch = 960, 540; im = Image.new('RGB', (2 * cw + 3 * gap, top + len(CMP) * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '实机原图（左，现装界面，Helm303/r2）与 P1 同一时刻（右，清除现装界面后画 P1 驾驶仪 / 读数板）', font=F[34], fill=T1)
for i, (k, rn) in enumerate(CMP):
    y = top + i * (lab + ch + gap); src = os.path.join(LAB, *real[rn]['source'].split('/'))
    label(d, gap, y, NOTE[k.split('-')[0]][0] + ' · 实机原图', ''); im.paste(Image.open(src).convert('RGB').resize((cw, ch), Image.LANCZOS), (gap, y + lab))
    label(d, 2 * gap + cw, y, NOTE[k.split('-')[0]][0] + ' · P1', ''); im.paste(kf('1080', k).resize((cw, ch), Image.LANCZOS), (2 * gap + cw, y + lab))
im.save(os.path.join(W, 'approach-07-实机原图对照.png')); print('07', im.size)
# P1r1: how the seat reads the direction - the nose (screen centre), the hangar mouth between the pair of approach beacons (relay/approach/1,
# pixels from paired-frames.json), and the guide point on the instrument. Review marks only: nothing of this is drawn in the sample's HUD.
CY, MAG, GRN = (95, 211, 195), (255, 120, 210), (150, 255, 160)
DIR = [('a1-seat-off-axis', 'real-offset-off_axis-seat-1080.jpg', '右 30°'), ('a2-seat-corrected', 'real-offset-corrected-seat-1080.jpg', '左 3°'),
       ('b1-seat-brake-advised', 'real-overspeed-brake_advised-seat-1080.jpg', '正前方')]
cw, ch = 1280, 720; im = Image.new('RGB', (len(DIR) * cw + (len(DIR) + 1) * gap, top + lab + ch + 60), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '驾驶座读方向：机头（屏幕中线）对机库口（一对进近航标的中点），驾驶仪上的引导点同向（1080p 缩放；绿 = 机头，粉 = 航标，青 = 机库口与引导点，均为评审标注）', font=F[34], fill=T1)
for i, (k, rn, bear) in enumerate(DIR):
    x = gap + i * (cw + gap); head = NOTE[k.split('-')[0]][0]; label(d, x, top, head, '')
    fr = kf('1080', k); dd = ImageDraw.Draw(fr); mk_ = {m['id'].split('/')[-2] + '/' + m['id'].split('/')[-1]: m['pixel'] for m in real[rn]['markers']}
    dd.line((960, 110, 960, 760), fill=GRN, width=3); dd.text((972, 112), '机头', font=FB, fill=GRN)
    for mid, px in mk_.items():
        if -40 < px[0] < 1960:
            dd.ellipse((px[0] - 18, px[1] - 18, px[0] + 18, px[1] + 18), outline=MAG, width=4); dd.text((px[0] - 40, px[1] + 22), '航标 ' + mid.replace('left', '左').replace('right', '右'), font=F[20], fill=MAG)
    if '1/left' in mk_ and '1/right' in mk_:
        mx = (mk_['1/left'][0] + mk_['1/right'][0]) / 2; my = (mk_['1/left'][1] + mk_['1/right'][1]) / 2; cx = max(30, min(1890, mx))
        dd.line((960, my, cx, my), fill=CY, width=4); dd.ellipse((cx - 12, my - 12, cx + 12, my + 12), fill=CY)
        dd.text((min(cx, 1700) - 120 if mx > 960 else cx + 16, my - 52), '机库口 %s%s' % (bear, '（画外）' if mx > 1920 else ''), font=FB, fill=CY)
    dd.rectangle((1255, 862, 1470, 1062), outline=CY, width=4); dd.text((1260, 826), '引导点 %s' % bear, font=FB, fill=CY)
    im.paste(fr.resize((cw, ch), Image.LANCZOS), (x, top + lab))
im.save(os.path.join(W, 'approach-08-驾驶座方向读法.png')); print('08', im.size)
# P1r1: the chase frames as captured - hull and station keep their real occlusion - and the plate at 1:1, the closing speed falling
CH = ['b1-chase-brake-advised', 'b2-chase-x-pressed', 'b3-chase-slowing', 'b4-chase-c-resumed']; sw, sh = 640, 360; crop = (440, 830, 1480, 1048)
cwp, chp = crop[2] - crop[0], crop[3] - crop[1]; colw = max(sw, cwp); im = Image.new('RGB', (len(CH) * colw + (len(CH) + 1) * gap, top + lab + sh + gap + chp + gap), BG); d = ImageDraw.Draw(im)
d.text((gap, 16), '追尾读减速：船壳、站体按实拍原样（只盖住现装读数板），读数板上的 ▲ / ▼ 是近 0.6 s 的航速变化（上：整帧缩放；下：读数板 1:1）', font=F[34], fill=T1)
for i, k in enumerate(CH):
    x = gap + i * (colw + gap); label(d, x, top, NOTE[k.split('-')[0]][0], '')
    fr = kf('1080', k); im.paste(fr.resize((sw, sh), Image.LANCZOS), (x, top + lab)); im.paste(fr.crop(crop), (x, top + lab + sh + gap))
im.save(os.path.join(W, 'approach-09-追尾减速读法.png')); print('09', im.size)
src = os.path.join(S, 'clips', '06-approach-correction'); os.makedirs(os.path.join(W, 'clips'), exist_ok=True); frames = sorted(glob.glob(os.path.join(src, 'f*.png')))
keys = json.load(open(os.path.join(src, 'keys.json')))
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', os.path.join(W, 'clips', '06-approach-correction.mp4')], check=True)
subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', '25', '-i', os.path.join(src, 'f%03d.png'), '-vf', 'scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', os.path.join(W, 'clips', '06-approach-correction.gif')], check=True)
kidx = [f for f, _ in keys]; pick = [0, kidx[0] + 1, kidx[0] + 12, kidx[1] + 6, kidx[2] + 4, kidx[3] + 6, kidx[4] + 6, kidx[5] + 8, kidx[7] + 4, kidx[8] + 6]
pick = [min(len(frames) - 1, n) for n in pick]; sw, sh = 480, 270; cols = 5
im = Image.new('RGB', (cols * sw + (cols + 1) * 8, top + lab + 2 * (sh + 40) + 8), BG); d = ImageDraw.Draw(im)
d.text((8, 16), '短样 %.1f s（25 fps）：实测时刻串联——过速 → X → 0.6 s 后减速帧 → V → C → V；偏航 → D → 修回帧 → C → P、P' % (len(frames) * .04), font=F[34], fill=T1)
label(d, 8, top, '键盘随时打断', '底图都是同一时刻的实拍；两个实测时刻之间读数按现装规则走、底图停在前一帧并在画面上注明；▲ / ▼ 为近 0.6 s 航速变化')
for i, n in enumerate(pick):
    x = 8 + (i % cols) * (sw + 8); y = top + lab + (i // cols) * (sh + 40)
    im.paste(Image.open(frames[n]).convert('RGB').resize((sw, sh), Image.LANCZOS), (x, y))
    pressed = [k for f, k in keys if f <= n and n - f <= 1]
    d.text((x + 4, y + sh + 6), '%.2f s%s' % (n * .04, ('  · ' + pressed[-1].replace('press ', '按 ').replace('down ', '按住 ').replace('up ', '松开 ').upper()) if pressed else ''), font=F[20], fill=T2)
im.save(os.path.join(W, 'approach-06-短样逐帧.png')); print('06', im.size, len(frames), 'frames')
