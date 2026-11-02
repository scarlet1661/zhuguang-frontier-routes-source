# ART-UI-02-COLD-REPAIR (Claude): review sheets and the click-through clip from repair_shots.js (720p cards).
# - repair-01-两条路.png        the fork, then the key steps of each route (where to go / who handles it on top of every card)
# - repair-02-领件授权更换结算.png  the four things kept apart: fetching the spare, authorizing, the actual replacement (and its failed
#                               save, retried at the same pump), the settlement at 远望
# - clips/12-cold-repair.mp4    both routes by keys, 1.8 s a step, the key and its result on top
# Usage: python compose_repair.py <work dir> <ffmpeg exe>
import sys, os, json, subprocess
from PIL import Image, ImageDraw, ImageFont
W, FFMPEG = sys.argv[1:3]
S = os.path.join(W, 'shots'); K = os.path.join(S, 'keyframes', '720')
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, T2, AM = (6, 8, 10), (233, 239, 237), (167, 182, 184), (255, 181, 71)
key = {n.split('-', 1)[1][:-4]: os.path.join(K, n) for n in os.listdir(K)}
def sheet(rows, title, out, scale=.5, cols=4):
    tw, th = int(1280 * scale), int(720 * scale)
    lines = [r for r in rows]
    H = 80 + sum(((len(items) + cols - 1) // cols) * (th + 60) + 50 for _, items in lines)
    im = Image.new('RGB', (24 + cols * (tw + 20), H), BG); dr = ImageDraw.Draw(im); dr.text((24, 18), title, fill=T1, font=F(-32)); y = 80
    for head, items in lines:
        dr.text((24, y), head, fill=AM, font=F(-26)); y += 44
        for i, (sid, cap) in enumerate(items):
            x = 24 + (i % cols) * (tw + 20); yy = y + (i // cols) * (th + 60)
            im.paste(Image.open(key[sid]).convert('RGB').resize((tw, th), Image.LANCZOS), (x, yy + 30)); dr.text((x, yy + 2), cap, fill=T2, font=F(20))
        y += ((len(items) + cols - 1) // cols) * (th + 60) + 6
    im.save(os.path.join(W, out)); return im.size
print(sheet([('泵故障 · 分路口', [('p-00', '默认由轮机员负责；你决定交给他，还是自己去')]),
             ('自己修', [('p-01', '1 诊断后：留在系统诊断台 · 隔离'), ('p-03', '3 领件后：去冷却泵组'), ('p-04', '4 写盘失败：留在泵组，原位重试'), ('p-05', '5 换上：回系统诊断台复测'),
                       ('p-06', '6 复测通过：回驾驶座'), ('p-07', '7 入座：导航接管'), ('p-08', '8 到远望：卸货结算'), ('p-09', '9 结算 +710 CR')]),
             ('交给轮机员', [('e-01', '1 他接手：你不用走动'), ('e-03', '3 他去备件柜'), ('e-04', '4 等你授权：去船员管理'), ('e-05', '5 已授权：离开终端他才继续'),
                          ('e-06', '6 他领了泵芯去泵组'), ('e-07', '7 他换上，回诊断台复测'), ('e-08', '8 修好：导航一直在接管'), ('e-10', '10 结算 +584 CR（货损 126）')])],
            '首趟冷链医疗运输 · 泵故障两条路（每张顶部：去哪里 · 谁处理）', 'repair-01-两条路.png'))
print(sheet([('领件：泵芯到手，不扣款', [('p-02', '领件前（自己修）'), ('p-03', '领件后：已记材料仍 0 CR'), ('e-05', '领件前（轮机员）'), ('e-06', '他领件后：仍 0 CR')]),
             ('授权：只给额度，不扣款，也不领件', [('e-04', '授权前：等你授权'), ('e-05', '授权后：额度 ≤120 CR，已记 0 CR')]),
             ('实际更换：才记材料 120 CR（结算扣）；写盘失败时什么都没变', [('p-03', '更换前'), ('p-04', '写盘失败：仍在泵组，泵芯在手，0 CR'), ('p-05', '更换后：记 120 CR，余额不变'), ('e-07', '轮机员换上：记 120 CR')]),
             ('到港结算：余额这时才变', [('p-08', '到港前余额 2,308'), ('p-09', '+710（材料 -120）'), ('e-09', '到港前余额 2,308'), ('e-10', '+584（材料 -120，货损 -126）')])],
            '领件、授权、实际更换、到港结算分开记', 'repair-02-领件授权更换结算.png'))
# ---------- clip ----------
steps = json.load(open(os.path.join(S, 'clip', 'steps.json'), encoding='utf-8'))
cd = os.path.join(W, 'clipframes'); os.makedirs(cd, exist_ok=True); lst = []
for i, s in enumerate(steps):
    a = Image.open(os.path.join(S, 'clip', s['file'])).convert('RGB')
    f = Image.new('RGB', (a.width, a.height + 64), BG); f.paste(a, (0, 64)); dr = ImageDraw.Draw(f)
    tag = ('自己修' if s['route'] == 'player' else '交给轮机员')
    dr.text((16, 16), tag, fill=T2, font=F(22))
    if s['key']:
        x0 = 150; dr.rounded_rectangle((x0, 12, x0 + 22 * len(s['key']) + 40, 52), 8, outline=AM, width=2); dr.text((x0 + 14, 16), s['key'], fill=AM, font=F(-24))
        dr.text((x0 + 22 * len(s['key']) + 60, 18), s['log'], fill=T1, font=F(22))
    else:
        dr.text((150, 18), '泵故障 · 分路口', fill=T1, font=F(22))
    p = os.path.join(cd, 'c%02d.png' % i); f.save(p); lst.append("file '%s'\nduration 1.8\n" % p.replace('\\', '/'))
lst.append("file '%s'\n" % os.path.join(cd, 'c%02d.png' % (len(steps) - 1)).replace('\\', '/'))
open(os.path.join(cd, 'list.txt'), 'w', encoding='utf-8').write(''.join(lst))
os.makedirs(os.path.join(W, 'clips'), exist_ok=True); mp4 = os.path.join(W, 'clips', '12-cold-repair.mp4')
subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(cd, 'list.txt'), '-vf', 'fps=25,format=yuv420p', '-c:v', 'libx264',
                '-crf', '18', '-threads', '1', '-movflags', '+faststart', mp4], check=True)
print('CLIP', mp4, len(steps), 'steps')
# ---------- pixel check (MAIN311: the reused renders apart from the page's own text; whole-card differences kept) ----------
import numpy as np
REG = json.load(open(os.path.join(S, 'regions.json'), encoding='utf-8'))
arr = lambda p: np.asarray(Image.open(p).convert('RGBA')).astype(int)
res = {'shots': 0, 'renders1to1': 0, 'renderMaxDiff': 0, 'reducedVsKeyframe': {}, 'renderRegionMaxDiffReducedVsKeyframe': 0}
for rel, o in REG.items():
    shot = arr(os.path.join(S, *rel.split('/'))); res['shots'] += 1
    for im in o['imgs']:
        x, y, w, h = [int(round(v)) for v in im['rect']]
        if [w, h] == im['natural']:                                       # shown 1:1: must be the kit's own pixels where they are opaque
            src = arr(os.path.join(W, 'img', im['src'])); reg = shot[y:y + h, x:x + w]
            m = src[..., 3] == 255; d = int(np.abs(reg[..., :3] - src[..., :3]).max(-1)[m].max()) if m.any() else 0
            res['renders1to1'] += 1; res['renderMaxDiff'] = max(res['renderMaxDiff'], d)
    if rel.startswith('reduced/'):
        key = 'keyframes/' + rel.split('/', 1)[1]; k = arr(os.path.join(S, *key.split('/')))
        d = np.abs(shot[..., :3] - k[..., :3]).max(-1)
        rr = 0
        for im in o['imgs']:
            x, y, w, h = [int(round(v)) for v in im['rect']]; rr = max(rr, int(d[y:y + h, x:x + w].max()))
        res['renderRegionMaxDiffReducedVsKeyframe'] = max(res['renderRegionMaxDiffReducedVsKeyframe'], rr)
        res['reducedVsKeyframe'][rel] = {'differingPixels': int((d > 0).sum()), 'maxDiff': int(d.max()), 'renderRegionMaxDiff': rr}
res['passed'] = res['renderMaxDiff'] == 0 and res['renderRegionMaxDiffReducedVsKeyframe'] == 0 and res['renders1to1'] > 0
json.dump(res, open(os.path.join(S, 'pixel-check.json'), 'w', encoding='utf-8'), indent=1)
print('PIXEL shots', res['shots'], 'renders 1:1', res['renders1to1'], 'max', res['renderMaxDiff'], 'reduced-vs-key render regions max', res['renderRegionMaxDiffReducedVsKeyframe'],
      'whole-card differing max', max([v['differingPixels'] for v in res['reducedVsKeyframe'].values()] or [0]), 'passed', res['passed'])
