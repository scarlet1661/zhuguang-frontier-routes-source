# ART-UI-07-RETURN-ORDER (Claude, MAIN309 + MAIN310): review sheets, the click-through clip and the pixel check, from return_shots.js.
# - return-01-三个时刻.png   the MAIN309 moments: ① cart returning vs parked, ② taken but not loaded, ③ a save refused, retried in place
# - return-02-离港三时刻.png  MAIN310: ④ last cart aboard, ⑤ cart parked, ⑥ departed (④ ⑥ are rule cards until Departure310 is on screen)
# - return-03-全程.png       the 23 clip steps, input and result under each
# - clips/11-return-order.mp4  the clip, 1.6 s a step, the input and its result on top
# - pixel-check.json  every keyframe and end state: outside the sample's outlines and markers the picture equals the client PNG exactly
# Usage: python compose_return.py <游戏 root> <work dir> <ffmpeg exe>
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W, FFMPEG = sys.argv[1:4]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); S = os.path.join(W, 'shots')
D = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8')); OV = json.load(open(os.path.join(S, 'overlay.json'), encoding='utf-8'))
steps = json.load(open(os.path.join(S, 'clip', 'steps.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, T2, AM = (6, 8, 10), (233, 239, 237), (167, 182, 184), (255, 181, 71)
clip = {s['e']: os.path.join(S, 'clip', s['file']) for s in steps}       # the last picture of each state in the clip (720p card)
def sheet(rows, title, out, scale=.6):
    ims = [[(Image.open(clip[e]).convert('RGB'), cap) for e, cap in r] for r in rows]
    cw = max(sum(int(i.width * scale) + 24 for i, _ in r) for r in ims) + 24
    rh = [max(int(i.height * scale) for i, _ in r) + 70 for r in ims]
    im = Image.new('RGB', (cw, 80 + sum(rh) + 20), BG); dr = ImageDraw.Draw(im); dr.text((24, 18), title, fill=T1, font=F(-34))
    y = 80
    for r, h in zip(ims, rh):
        x = 24
        for i, cap in r:
            t = i.resize((int(i.width * scale), int(i.height * scale)), Image.LANCZOS); im.paste(t, (x, y + 44)); dr.text((x, y + 6), cap, fill=AM, font=F(-26)); x += t.width + 24
        y += h
    im.save(os.path.join(W, out)); return im.size
print(sheet([[('final-return', '① 货已入库 · 搬运车还在回程：两键灰'), ('parked', '归位后：查看新订单亮起，启航变白')],
             [('accepted', '② 已接单：按钮换成一键装货，在船仍 4 U'), ('reopened', '重开后仍是已接单'), ('loading', '装货保存成功后：货位 1 转运中')],
             [('refresh-failed', '③ 刷新订单未保存：原位重试'), ('load-failed', '装货未保存：原位重试'), ('depart-failed', '启航未保存（待实拍）：留在泊位')]],
            '远望交付后接返程单 · 三个容易误读的时刻（Return309 实拍 720p，标注为样板所加）', 'return-01-三个时刻.png'))
print(sheet([[('last-return', '④ 最后一车已上船（待实拍）'), ('ready', '⑤ 搬运车归位：启航 C 亮起'), ('departed', '⑥ 成功离港（待实拍）：此刻作业台才让出前窗')],
             [('depart-failed', '启航写盘失败（待实拍）：货位与重试按钮留在作业台'), ('work-in-flight', '途中按 F3（待实拍）'), ('arrived', '到启明 · 已停靠（实拍）')]],
            '离港三时刻 · MAIN310（④ ⑥ 与写盘失败按现装源码规则，画面待 Departure310）', 'return-02-离港三时刻.png'))
# ---------- all steps ----------
cols, sc = 4, .36
tw, th = int(1692 * sc), int(720 * sc)
rows = (len(steps) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 76)), BG); dr = ImageDraw.Draw(im); dr.text((24, 18), '全程 23 步（720p 样板，空格 = 等待，灰键按下不响应）', fill=T1, font=F(-32))
for i, s in enumerate(steps):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 76)
    t = Image.open(os.path.join(S, 'clip', s['file'])).convert('RGB'); t = t.resize((tw, int(t.height * tw / t.width)), Image.LANCZOS); im.paste(t, (x, y + 52))
    dr.text((x, y), '%02d  %s' % (i, s['input'] or '起点'), fill=AM, font=F(-20)); dr.text((x, y + 26), (s['log'] or '卸货中（BR-002）')[:46], fill=T2, font=F(18))
im.save(os.path.join(W, 'return-03-全程.png')); print(im.size)
# ---------- the clip ----------
cd = os.path.join(W, 'clipframes'); os.makedirs(cd, exist_ok=True); lst = []
for i, s in enumerate(steps):
    a = Image.open(os.path.join(S, 'clip', s['file'])).convert('RGB'); w = a.width + (a.width & 1)
    f = Image.new('RGB', (w, a.height + 64), BG); f.paste(a, (0, 64)); dr = ImageDraw.Draw(f)
    if s['input']:
        dr.rounded_rectangle((16, 12, 16 + 22 * len(s['input']) + 40, 52), 8, outline=AM, width=2); dr.text((30, 16), s['input'], fill=AM, font=F(-24))
    dr.text((60 + 22 * len(s['input']) + 20, 18), s['log'] or '起点：BR-002 已在远望交付，卸货中', fill=T1, font=F(24))
    p = os.path.join(cd, 'c%02d.png' % i); f.save(p); lst.append("file '%s'\nduration 1.6\n" % p.replace('\\', '/'))
lst.append("file '%s'\n" % os.path.join(cd, 'c%02d.png' % (len(steps) - 1)).replace('\\', '/'))
open(os.path.join(cd, 'list.txt'), 'w', encoding='utf-8').write(''.join(lst))
os.makedirs(os.path.join(W, 'clips'), exist_ok=True); mp4 = os.path.join(W, 'clips', '11-return-order.mp4')
subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(cd, 'list.txt'), '-vf', 'fps=25,format=yuv420p', '-c:v', 'libx264',
                '-crf', '18', '-threads', '1', '-movflags', '+faststart', mp4], check=True)
# ---------- pixel check ----------
res = {'shots': 0, 'maxDiffOutsideOverlay': 0, 'maskedFraction': 0.0, 'perShot': {}}
for rel, o in OV.items():
    if not (rel.startswith('keyframes/') or rel.startswith('reduced/')): continue
    t = str(o['tier']); Wd, H = (1920, 1080) if t == '1080' else (1280, 720); u = int(t) / 1080
    shot = np.asarray(Image.open(os.path.join(S, *rel.split('/'))).convert('RGB')).astype(int)[:H, :Wd]
    org = np.asarray(Image.open(os.path.join(LAB, *D['frames'][o['e']]['res'][t]['png'].split('/'))).convert('RGB')).astype(int)
    m = np.zeros((H, Wd), bool); pad, sw, r = 4 * u, 3 * u, 15 * u
    for c in o['calls']:
        x0, y0, x1, y1 = c['box']; a = pad + sw / 2 + 2; b = pad - sw / 2 - 2
        X0, Y0, X1, Y1 = int(np.floor(x0 - a)), int(np.floor(y0 - a)), int(np.ceil(x1 + a)), int(np.ceil(y1 + a))
        ring = np.zeros_like(m); ring[max(0, Y0):Y1, max(0, X0):X1] = True
        ring[int(np.ceil(y0 - b)):int(np.floor(y1 + b)), int(np.ceil(x0 - b)):int(np.floor(x1 + b))] = False   # inside the ring stays checked
        m |= ring                                                                                              # rings of close boxes overlap
        cx, cy = max(r + 1, x0 - pad), max(r + 1, y0 - pad)
        m[max(0, int(cy - r - 2)):int(cy + r + 3), max(0, int(cx - r - 2)):int(cx + r + 3)] = True
    d = np.abs(shot - org).max(-1); d[m] = 0
    res['perShot'][rel] = {'maxDiff': int(d.max()), 'masked': round(float(m.mean()), 4)}
    res['shots'] += 1; res['maxDiffOutsideOverlay'] = max(res['maxDiffOutsideOverlay'], int(d.max())); res['maskedFraction'] = max(res['maskedFraction'], round(float(m.mean()), 4))
res['passed'] = res['shots'] == 56 and res['maxDiffOutsideOverlay'] == 0
json.dump(res, open(os.path.join(S, 'pixel-check.json'), 'w', encoding='utf-8'), indent=1)
print('PIXEL', res['shots'], 'max', res['maxDiffOutsideOverlay'], 'masked<=', res['maskedFraction'], 'passed', res['passed'])
