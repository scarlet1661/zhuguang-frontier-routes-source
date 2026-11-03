# ART-FLIGHT-03 (Claude): comparison boards, a measured brightness check and two short loops from work/renders + work/data/plume.json.
#   fp-01-追尾.png / fp-02-侧后.png   the six states under one camera and one exposure, labelled with each side's actual output
#   fp-03-亮度.png                    measured plume brightness per side (disc at 2 m aft of each fan, background-free) against actual output
#   clips/fp-chase.gif, fp-rearside.gif  the six states in order, 1.2 s each (review loops, captioned)
#   fp-check.json                     brightness follows output: equal outputs read within 12 %, the higher output reads brighter, off reads off
# Usage: python fp_sheets.py <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]; D = json.load(open(os.path.join(W, 'data', 'plume.json'), encoding='utf-8'))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, INK, MUTED, LINE = (26, 26, 25), (240, 239, 236), (140, 139, 132), (56, 56, 53)
SIDE = {'port': ('左推', (57, 135, 229)), 'stbd': ('右推', (217, 89, 38))}
R = D['renders']; STATES = [s[0] for s in D['states']]; NAME = {s[0]: s[1] for s in D['states']}
run, info = {}, {}
def check(k, ok, v=None): run[k] = bool(ok); info[k] = v
pct = lambda o: '%d%%' % round(100 * o)


def lum(path, xy, r):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float) / 255; a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    Y = a @ np.array([0.2126, 0.7152, 0.0722]); h, w = Y.shape; yy, xx = np.mgrid[0:h, 0:w]; m = (xx - xy[0]) ** 2 + (yy - xy[1]) ** 2 <= r * r
    return float(Y[m].mean())


# ---------------------------------------------------------------- measured plume brightness (minus the coast frame: hull, fan idle, sky)
MEAS = {}
for cam in D['cameras']:
    sc = D['screens'][cam]; base = os.path.join(W, 'renders', '%s-coast.png' % cam)
    for st in STATES:
        p = os.path.join(W, 'renders', '%s-%s.png' % (cam, st))
        MEAS[(cam, st)] = {side: max(0.0, lum(p, sc[side]['mid'][:2], 22) - lum(base, sc[side]['mid'][:2], 22)) for side in SIDE}
# each side against its own full-thrust frame: the far plume in the rear-side view is smaller on screen, which is geometry, not output
REF = {(cam, s): MEAS[(cam, 'boost')][s] for cam in D['cameras'] for s in SIDE}
for cam in D['cameras']:
    for r in [x for x in R if x['camera'] == cam]:
        m = MEAS[(cam, r['state'])]; o = {'port': r['port'], 'stbd': r['stbd']}; rel = {s: m[s] / REF[(cam, s)] for s in SIDE}
        for s in SIDE:
            if o[s] == 0: check('%s %s %s off reads off' % (cam, r['state'], s), rel[s] < 0.04, rel[s])
        if o['port'] > 0 and o['stbd'] > 0:
            if abs(o['port'] - o['stbd']) < 1e-9: check('%s %s equal outputs read equal' % (cam, r['state']), abs(rel['port'] / rel['stbd'] - 1) < 0.12, rel)
            else:
                hi, lo = ('port', 'stbd') if o['port'] > o['stbd'] else ('stbd', 'port'); check('%s %s higher output reads brighter' % (cam, r['state']), rel[hi] > rel[lo] * 1.1, rel)
        info['%s %s relative' % (cam, r['state'])] = rel
    for s in SIDE:
        check('%s %s limited 69 %% sits between off and full' % (cam, s), 0.04 < MEAS[(cam, 'lim_trim')][s] / REF[(cam, s)] < 0.97, MEAS[(cam, 'lim_trim')][s] / REF[(cam, s)])
# ---------------------------------------------------------------- boards
def board(cam, title, out):
    rows = [next(x for x in R if x['camera'] == cam and x['state'] == st) for st in STATES]; tw, th = 640, 360; pad = 14; top = 92; cap = 62
    im = Image.new('RGB', (pad + 3 * (tw + pad), top + 2 * (th + cap) + pad), BG); dr = ImageDraw.Draw(im)
    dr.text((pad, 14), title, fill=INK, font=F(28, 'Medium'))
    dr.text((pad, 54), '同一机位、同一曝光（AgX，曝光 0）、同一序列帧；每侧亮度与长度只随该侧实际出力变化。GP008 thrust ×%.2f，染色 (%.2f, %.2f, %.2f)。' % (D['scale'], *D['tint']), fill=MUTED, font=F(18))
    for i, r in enumerate(rows):
        x0 = pad + (i % 3) * (tw + pad); y0 = top + (i // 3) * (th + cap)
        im.paste(Image.open(os.path.join(W, 'renders', r['file'])).convert('RGB').resize((tw, th), Image.LANCZOS), (x0, y0))
        dr.text((x0, y0 + th + 6), NAME[r['state']], fill=INK, font=F(21, 'Medium'))
        st = lambda side, o, run_: '%s %s' % (SIDE[side][0], ('隔离' if not run_ else pct(o)))
        dr.text((x0, y0 + th + 34), '%s　·　%s%s' % (st('port', r['port'], r['portRunning']), st('stbd', r['stbd'], r['stbdRunning']), '　·　左喷口破口' if r['damaged'] else ''), fill=MUTED, font=F(18))
    im.save(out)


board('chase', '红隼双推进尾焰 · 追尾（正后方）', os.path.join(W, 'fp-01-追尾.png'))
board('rearside', '红隼双推进尾焰 · 侧后（左后方）', os.path.join(W, 'fp-02-侧后.png'))
# ---------------------------------------------------------------- brightness chart: measured (bars) against actual output (ticks)
Wd, Ht, L, Rm, T, Bm = 1600, 640, 90, 30, 110, 90
im = Image.new('RGB', (Wd, Ht), BG); dr = ImageDraw.Draw(im)
dr.text((L, 18), '每侧尾焰实测亮度（相对该侧加推）与实际出力', fill=INK, font=F(26, 'Medium'))
dr.text((L, 56), '柱 = 渲染图上喷口后方 2 m 处的平均亮度减去滑行帧，除以同侧加推帧；短横线 = 该侧实际出力。左：追尾；右：侧后。', fill=MUTED, font=F(17))
Y = lambda v: T + (Ht - T - Bm) * (1 - min(1.2, v) / 1.2)
for v in (0, 0.25, 0.5, 0.75, 1.0):
    y = Y(v); dr.line([(L, y), (Wd - Rm, y)], fill=LINE, width=1); dr.text((L - 10, y), '%d%%' % round(100 * v), fill=MUTED, font=F(15), anchor='rm')
cams = list(D['cameras']); gw = (Wd - L - Rm) / (len(cams) * len(STATES) + 1); bw = gw * 0.34
for ci, cam in enumerate(cams):
    for si, st in enumerate(STATES):
        r = next(x for x in R if x['camera'] == cam and x['state'] == st); gx = L + gw * (ci * len(STATES) + si + 0.5 + ci * 0.5)
        for k, side in enumerate(SIDE):
            v = MEAS[(cam, st)][side] / REF[(cam, side)]; x0 = gx + k * (bw + 3); col = SIDE[side][1]
            if v > 0.005: dr.rounded_rectangle([x0, Y(v), x0 + bw, Y(0)], radius=3, fill=col)
            o = r[side]; dr.line([(x0 - 3, Y(o)), (x0 + bw + 3, Y(o))], fill=INK, width=2)
        dr.text((gx + bw, Ht - Bm + 10), NAME[st].replace(' · ', '\n'), fill=MUTED, font=F(14), anchor='ma', align='center')
    dr.text((L + gw * (ci * len(STATES) + ci * 0.5 + 3), T - 18), '追尾' if cam == 'chase' else '侧后', fill=INK, font=F(18, 'Medium'), anchor='mm')
for k, side in enumerate(SIDE):
    dr.rounded_rectangle([Wd - Rm - 260 + k * 130, 22, Wd - Rm - 244 + k * 130, 38], radius=3, fill=SIDE[side][1]); dr.text((Wd - Rm - 236 + k * 130, 30), SIDE[side][0], fill=INK, font=F(16), anchor='lm')
im.save(os.path.join(W, 'fp-03-亮度.png'))
# ---------------------------------------------------------------- short loops (one per camera)
os.makedirs(os.path.join(W, 'clips'), exist_ok=True)
for cam in cams:
    frames = []
    for st in STATES:
        r = next(x for x in R if x['camera'] == cam and x['state'] == st); im = Image.open(os.path.join(W, 'renders', r['file'])).convert('RGB').resize((960, 540), Image.LANCZOS)
        cv = Image.new('RGB', (960, 584), BG); cv.paste(im, (0, 0)); dr = ImageDraw.Draw(cv)
        dr.text((12, 552), '%s　左推 %s · 右推 %s' % (NAME[st], '隔离' if not r['portRunning'] else pct(r['port']), pct(r['stbd'])), fill=INK, font=F(20, 'Medium'))
        frames.append(cv.convert('P', palette=Image.ADAPTIVE, colors=255))
    frames[0].save(os.path.join(W, 'clips', 'fp-%s.gif' % cam), save_all=True, append_images=frames[1:], duration=1200, loop=0)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info, 'measured': {'%s %s' % k: v for k, v in MEAS.items()}}
json.dump(res, open(os.path.join(W, 'fp-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FP_SHEETS checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
