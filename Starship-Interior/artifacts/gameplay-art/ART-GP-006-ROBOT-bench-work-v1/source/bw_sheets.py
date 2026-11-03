# ART-GP-006-ROBOT-bench-work (Claude): review boards from work/data/bench-work.json and work/renders - not player images, so labels are allowed.
#   kf-01-正常.png    side row + rear row of the normal sample, each frame labelled with its phase, frame number, W / M and the probe gap
#   kf-02-接管.png    the same for the captain's takeover mid-extension
#   kf-03-接触特写.png the two close-ups (hold at the contact; the takeover's turn-back point)
#   kf-04-间距.png    probe-to-housing distance per frame for both samples (log scale), with the event frames marked
# Usage: python bw_sheets.py <游戏 root> <work dir>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]; D = json.load(open(os.path.join(W, 'data', 'bench-work.json'), encoding='utf-8'))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, INK, MUTED, LINE = (26, 26, 25), (240, 239, 236), (140, 139, 132), (56, 56, 53)
SERIES = {'normal': (57, 135, 229), 'takeover': (217, 89, 38)}
CLIPNAME = {'normal': '正常完工', 'takeover': '舰长中途接管', 'takeover_hold': '保持段接管'}
MARK = {'k1-settled': '到岗', 'k2-waiting': '等待授权', 'k3-extending': '伸臂', 'k4-contact': '接触保持', 'k5-stowed': '收妥 · 车轮可动', 'k6-leaving': '离岗',
        't1-interrupt': '接管', 't2-turn': '刹停', 't3-retracting': '收回中', 't4-stowed': '收妥 · 车轮可动', 't5-leaving': '离岗'}
R = D['renders']


def board(kind, title, out):
    rows = [r for r in R if r['clip'] == kind and r['view'] in ('side', 'rear')]; labels = []
    for r in rows:
        if r['label'] not in labels: labels.append(r['label'])
    tw, th = 480, 270; pad = 14; top = 96; cap = 58; n = len(labels)
    im = Image.new('RGB', (pad + n * (tw + pad), top + 2 * (th + cap) + pad + 40), BG); dr = ImageDraw.Draw(im)
    ev = D['clips'][kind]['events']; s = D['clips'][kind]
    dr.text((pad, 14), title, fill=INK, font=F(30, 'Medium'))
    sub = '到岗 %d · 授权 %d · %s · 收妥 %d · 车轮最早可动 %d（30 fps）　探头到机壳最小 %.2f cm（第 %d 帧）　三档模型穿插 %s' % (
        ev['settled'], ev['workStart'], ('接触 %d · 完工 %d' % (ev['contact'], ev['workEnd'])) if kind == 'normal' else ('接管 %d' % ev['interrupt']), ev['stowed'], ev['movable'],
        s['minProbeCm'], s['minProbeFrame'], '/'.join(str(v) for v in s['overlaps'].values()))
    dr.text((pad, 56), sub, fill=MUTED, font=F(19))
    for j, lab in enumerate(labels):
        for i, view in enumerate(('side', 'rear')):
            r = next(x for x in rows if x['label'] == lab and x['view'] == view)
            x0 = pad + j * (tw + pad); y0 = top + i * (th + cap)
            im.paste(Image.open(os.path.join(W, 'renders', r['file'])).convert('RGB').resize((tw, th), Image.LANCZOS), (x0, y0))
            dr.text((x0, y0 + th + 6), '%s · %s · 第 %d 帧' % (MARK[r['label']], '侧面' if view == 'side' else '斜后方', r['frame']), fill=INK, font=F(19, 'Medium'))
            dr.text((x0, y0 + th + 31), 'W %.2f · M %.2f · 探头间距 %s' % (r['W'], r['M'], ('%.2f cm' % r['probeCm']) if r['probeCm'] < 1e8 else '> 40 cm'), fill=MUTED, font=F(17))
    im.save(out)


board('normal', '四轮轮机员 · 工程检修台 · 正常完工（到岗 → 观察 → 等授权 → 伸臂 → 保持探测 → 收臂 → 离岗）', os.path.join(W, 'kf-01-正常.png'))
board('takeover', '四轮轮机员 · 工程检修台 · 舰长中途接管（伸臂途中从当前姿势收回，收妥才动轮）', os.path.join(W, 'kf-02-接管.png'))
cl = [r for r in R if r['view'] == 'close']; tw, th = 900, 506; pad = 14
im = Image.new('RGB', (pad + len(cl) * (tw + pad), 80 + th + 70), BG); dr = ImageDraw.Draw(im)
dr.text((pad, 14), '接触点特写（侧面，探头沿 +X 接近 Contact_control_module，停在机壳外 0.2 cm）', fill=INK, font=F(26, 'Medium'))
for j, r in enumerate(cl):
    x0 = pad + j * (tw + pad); im.paste(Image.open(os.path.join(W, 'renders', r['file'])).convert('RGB').resize((tw, th), Image.LANCZOS), (x0, 70))
    dr.text((x0, 70 + th + 8), '%s · 第 %d 帧 · %s · 探头间距 %.2f cm' % (CLIPNAME[r['clip']], r['frame'], r['phase'], r['probeCm']), fill=INK, font=F(20, 'Medium'))
im.save(os.path.join(W, 'kf-03-接触特写.png'))
# ---------------------------------------------------------------- distance chart (log y: 0.1 .. 50 cm)
Wd, Ht, L, Rm, T, B = 1600, 720, 96, 40, 96, 90
im = Image.new('RGB', (Wd, Ht), BG); dr = ImageDraw.Draw(im)
nmax = max(len(D['samples'][k]) for k in ('normal', 'takeover')); X = lambda f: L + (Wd - L - Rm) * f / (nmax - 1)
lo, hi = math.log10(0.1), math.log10(50.0); Y = lambda d: T + (Ht - T - B) * (1 - (math.log10(min(max(d, 0.1), 50.0)) - lo) / (hi - lo))
dr.text((L, 18), '探头到机壳的距离（每帧，对数刻度；> 40 cm 不再测量，画在顶线）', fill=INK, font=F(26, 'Medium'))
for v in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50):
    y = Y(v); dr.line([(L, y), (Wd - Rm, y)], fill=LINE, width=1); dr.text((L - 12, y), ('%g' % v) + ' cm', fill=MUTED, font=F(16), anchor='rm')
for f in range(0, nmax, 60): dr.text((X(f), Ht - B + 14), str(f), fill=MUTED, font=F(16), anchor='mt')
dr.text(((L + Wd - Rm) / 2, Ht - B + 40), '帧（30 fps）', fill=MUTED, font=F(16), anchor='mt')
y02 = Y(0.2); dr.line([(L, y02), (Wd - Rm, y02)], fill=(110, 110, 104), width=2)
for kind, col in SERIES.items():
    pts = [(X(s['f']), Y(s['probe'] if s['probe'] < 1e8 else 50.0)) for s in D['samples'][kind]]; dr.line(pts, fill=col, width=3)
    ev = D['clips'][kind]['events']; mk = [('开工', ev['workStart']), ('收妥', ev['stowed']), ('可离岗', ev['movable'])] + ([('接管', ev['interrupt'])] if ev['interrupt'] else [('接触', ev['contact'])])
    for i, (name, f) in enumerate(mk):
        x = X(f); dr.line([(x, T), (x, Ht - B)], fill=col, width=1)
        dr.text((x + 4, T + 4 + (0 if kind == 'normal' else 22) + (i % 2) * 44), '%s %d' % (name, f), fill=col, font=F(16, 'Medium'))
lx = Wd - Rm - 330
for i, (kind, col) in enumerate(SERIES.items()):
    dr.line([(lx, 60 + i * 0), (lx + 28, 60)], fill=col, width=3) if i == 0 else dr.line([(lx + 170, 60), (lx + 198, 60)], fill=col, width=3)
    dr.text((lx + 36 + i * 170, 60), CLIPNAME[kind], fill=INK, font=F(17), anchor='lm')
im.save(os.path.join(W, 'kf-04-间距.png'))
print('BW_SHEETS ok')
