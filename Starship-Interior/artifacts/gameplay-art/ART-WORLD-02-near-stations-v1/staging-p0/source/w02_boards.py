# ART-WORLD-02 (Claude): identity metrics and the two MAIN260 summary boards of the meadow / relay greybox scheme.
#   data/identity.json   per DIAGNOSTIC approach view (cockpit eye on the approach line, FOV 76): silhouette coverage of each station and the
#                        intersection-over-union of the silhouettes (meadow vs relay vs haven reference) - lower IoU = easier to tell apart;
#                        with / without the PROPOSAL crown at 300 m and 120 m
#   previews/W02-1-keyframes.png     the 8 DEFAULT keyframes: per station 2 groups (approach 300 m, near berth 95 m), first | third person
#   previews/W02-2-diagnostic.png    DIAGNOSTIC summary: identity at 6 km / 1.5 km / 300 m / 120 m (haven | meadow | relay), dragged third
#                                    person, crown with / without, clearance plan + side, the piece tables
# Greybox renders (Blender Cycles CPU, 16 samples): not final materials, not Unreal / GPU.
# Usage: python w02_boards.py <source dir> <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02_spec as S
DG = os.path.join(WORK, 'diagnostic'); PV = os.path.join(WORK, 'previews')
FONT = 'C:/Windows/Fonts/msyh.ttc'; f = lambda s: ImageFont.truetype(FONT, s); BG = (14, 16, 20); FG = (232, 236, 240); DIM = (160, 168, 178); ACC = (230, 200, 140)
J = lambda *p: json.load(open(os.path.join(WORK, *p), encoding='utf-8'))
P, CLR, SH = J('data', 'pieces.json'), J('data', 'clearance.json')['stations'], J('data', 'approach-shots.json')['stations']
img = lambda d, n: Image.open(os.path.join(d, n + '.png')).convert('RGBA')
alpha = lambda n: np.asarray(img(DG, n))[..., 3] > 127
CN = {'meadow': '麦穗站', 'relay': '远望站', 'haven_ref': '启明（参照）'}


def iou(a, b):
    u = (a | b).sum(); return round(float((a & b).sum() / u), 4) if u else None


VN = {'far6km': '6 km', 'mid1500': '1.5 km', 'gate300': '300 m', 'final120': '120 m'}
ID = {'views': {}, 'definition': 'DIAGNOSTIC: alpha silhouettes of the full station render (shared hangar reference + pieces) from the same cockpit eye on the approach line; IoU = |A and B| / |A or B|'}
for v in VN:
    m = {s: alpha('%s_%s' % (s, v)) for s in ('haven_ref', 'meadow', 'relay')}
    rec = {'coveragePx': {s: int(a.sum()) for s, a in m.items()}, 'iou': {'meadow_relay': iou(m['meadow'], m['relay']), 'meadow_haven': iou(m['meadow'], m['haven_ref']),
                                                                          'relay_haven': iou(m['relay'], m['haven_ref'])}}
    if os.path.isfile(os.path.join(DG, 'meadow_%s_nocrown.png' % v)):
        n = {s: alpha('%s_%s_nocrown' % (s, v)) for s in S.STATIONS}
        rec['withoutCrown'] = {'coveragePx': {s: int(a.sum()) for s, a in n.items()}, 'iou': {'meadow_relay': iou(n['meadow'], n['relay'])}}
        rec['crownPx'] = {s: int((m[s] & ~n[s]).sum()) for s in n}
    ID['views'][v] = rec
json.dump(ID, open(os.path.join(WORK, 'data', 'identity.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def fit(d, text, size, width):
    while size > 11 and d.textlength(text, font=f(size)) > width:
        size -= 1
    return f(size)


def header(w, title, sub):
    im = Image.new('RGB', (w, 92), BG); d = ImageDraw.Draw(im)
    d.text((24, 14), title, font=fit(d, title, 28, w - 48), fill=FG); d.text((24, 58), sub, font=fit(d, sub, 16, w - 48), fill=DIM); return im


def band(w, text, size=20):
    im = Image.new('RGB', (w, 44), (24, 27, 33)); d = ImageDraw.Draw(im); d.text((18, 9), text, font=fit(d, text, size, w - 36), fill=ACC); return im


def tile(d, n, w, h, inset=False, tag=None):
    im = img(d, n); bg = Image.new('RGBA', im.size, (9, 10, 13, 255)); bg.alpha_composite(im); t = bg.convert('RGB').resize((w, h), Image.LANCZOS)
    if inset:                                                         # 4x centre inset for the far views (the station is a few pixels)
        W, H = im.size; c = bg.convert('RGB').crop((W // 2 - W // 16, H // 2 - H // 16, W // 2 + W // 16, H // 2 + H // 16)).resize((w // 3, h // 3), Image.NEAREST)
        t.paste(c, (w - w // 3 - 6, h - h // 3 - 6)); ImageDraw.Draw(t).rectangle((w - w // 3 - 6, h - h // 3 - 6, w - 6, h - 6), outline=ACC, width=2)
    if tag:
        dr = ImageDraw.Draw(t); ft = fit(dr, tag, 15, w - 20); dr.rectangle((0, 0, dr.textlength(tag, font=ft) + 14, 26), fill=(8, 10, 14)); dr.text((7, 4), tag, font=ft, fill=FG)
    return t


def stack(parts):
    w = max(p.width for p in parts); out = Image.new('RGB', (w, sum(p.height for p in parts)), BG); y = 0
    for p in parts:
        out.paste(p, (0, y)); y += p.height
    return out


def row(tiles, w, h, label=None, lw=0):
    r = Image.new('RGB', (lw + len(tiles) * w, h), BG)
    if label:
        d = ImageDraw.Draw(r)
        for i, l in enumerate(label):
            d.text((14, 16 + 24 * i), l, font=f(20 if i == 0 else 14), fill=FG if i == 0 else DIM)
    for i, t in enumerate(tiles):
        r.paste(t, (lw + i * w, 0))
    return r


# ---------------------------------------------------------------- board 1: the 8 default keyframes
TW, TH = 960, 540; rows = []
for st in S.STATIONS:
    for g in SH[st]['groups']:
        ext_in = g['default']['thirdPerson']['insideReserves']; note = '；默认第三人称机位在原机库保护包络内' if 'original-assembly-preserve' in ext_in else ''
        rows.append(band(2 * TW, '%s · %s · 船位 (%.0f, %.0f, %.0f) m%s' % (CN[st], g['note'], *g['ship']['positionSiteM'], note)))
        rows.append(row([tile(PV, '%s_%s_cp' % (st, g['id']), TW, TH, tag='第一人称 · 默认座舱（眼点 7.25 / 0 / 1.87 m，FOV 76）'),
                         tile(PV, '%s_%s_ext' % (st, g['id']), TW, TH, tag='第三人称 · 默认环绕（yaw −0.68、仰角 0.36、31 m、FOV 52）')], TW, TH))
stack([header(2 * TW, 'ART-WORLD-02 P0 · 麦穗站 / 远望站：8 张默认机位关键帧（每站 2 组，每组第一 / 第三人称成对）',
              '船位与姿态为合成的评审输入（向站飞行、水平），不是航路；K-01 为现装导入参考（舷梯为静态展开状态，不代表机构）。灰盒 CPU 渲染，非 Unreal / GPU'),
       *rows]).save(os.path.join(PV, 'W02-1-keyframes.png'), optimize=True)
# ---------------------------------------------------------------- board 2: diagnostic summary
W2 = 1920; parts = [header(W2, 'ART-WORLD-02 P0 · 诊断汇总（诊断镜头，非默认机位）', '进近识别、拖拽第三人称、可选进近冠、泊位净空与分件表；数字见 data/*.json。灰盒 CPU 渲染，非 Unreal / GPU')]
parts.append(band(W2, '1  进近识别：进近线上同一座舱视点（FOV 76）三站轮廓；IoU 越低越好区分（远处两列右下角为 4 倍中心放大）'))
tw, th = (W2 - 160) // 4, int((W2 - 160) // 4 * 9 / 16)
for s in ('haven_ref', 'meadow', 'relay'):
    parts.append(row([tile(DG, '%s_%s' % (s, v), tw, th, inset=v in ('far6km', 'mid1500'), tag=VN[v]) for v in VN], tw, th, label=[CN[s]], lw=160))
iv = ID['views']; t = Image.new('RGB', (W2, 40), BG); dd = ImageDraw.Draw(t)
dd.text((24, 8), '麦穗/远望 IoU：' + '，'.join('%s %.2f' % (VN[v], iv[v]['iou']['meadow_relay']) for v in VN) + '；麦穗/启明：' + '，'.join('%.2f' % iv[v]['iou']['meadow_haven'] for v in VN) +
        '；远望/启明：' + '，'.join('%.2f' % iv[v]['iou']['relay_haven'] for v in VN), font=f(16), fill=FG); parts.append(t)
parts.append(band(W2, '2  拖拽第三人称（玩家把默认环绕转半圈，看向前方；仅诊断）'))
tw2, th2 = W2 // 4, int(W2 // 4 * 9 / 16)
parts.append(row([tile(DG, '%s_%s_dragged' % (st, g['id']), tw2, th2, tag='%s · %s' % (CN[st], g['id'])) for st in S.STATIONS for g in SH[st]['groups']], tw2, th2))
civ = CLR['meadow']['crownInView']
parts.append(band(W2, '3  可选进近冠（提案）：300 m 处无冠 / 有冠；离泊位 ≥ %.0f m 完整在座舱视野内；300 m IoU %.2f → %.2f' %
                  (civ['fullyInViewFromY_m'], iv['gate300']['withoutCrown']['iou']['meadow_relay'], iv['gate300']['iou']['meadow_relay'])))
parts.append(row([tile(DG, n, tw2, th2, tag=tg) for n, tg in (('meadow_gate300_nocrown', '麦穗 · 无冠'), ('meadow_gate300', '麦穗 · 温室拱冠'), ('relay_gate300_nocrown', '远望 · 无冠'),
                                                              ('relay_gate300', '远望 · 天线门架'))], tw2, th2))
parts.append(band(W2, '4  泊位净空：红 = 原机库保护包络，绿 = 外出走廊 / 反向旧通道（作者保留体，非手动飞行净空），橙 = K-01 门点 300 m 直线进泊位扫掠，浮标 ±40 m × 100 / 200 / 300 m'))
parts.append(row([tile(DG, '%s_%s' % (st, v), tw2, th2, tag='%s · %s' % (CN[st], {'plan': '俯视', 'side': '侧视'}[v])) for st in S.STATIONS for v in ('plan', 'side')], tw2, th2))
lines = []
for st in S.STATIONS:
    pcs = CLR[st]['pieces']; mn = lambda k: min(c['minDistance_m'][k] for c in pcs if not c['piece'].endswith(('ApproachCrown', 'BerthSigns')))
    cr = next(c for c in pcs if c['piece'].endswith('ApproachCrown'))['minDistance_m']
    lines.append('%s：三类保留体三角相交 %d；主体分件离外出走廊 ≥ %.1f m、反向旧通道 ≥ %.1f m、直线扫掠 ≥ %.1f m、最近浮标 ≥ %.1f m；站牌离走廊 1.65 m；冠离外出走廊 %.2f m、离机库包络 %.2f m'
                 % (CN[st], sum(sum(c['reserveTriangleHits'].values()) for c in pcs), mn('automatic-outbound-corridor'), mn('legacy-opposite-approach-preserve'), mn('approachSweep'),
                    mn('nearestBuoy'), cr['automatic-outbound-corridor'], cr['original-assembly-preserve']))
t = Image.new('RGB', (W2, 30 * len(lines) + 16), BG); dd = ImageDraw.Draw(t)
for i, l in enumerate(lines):
    dd.text((24, 8 + 30 * i), l, font=fit(dd, l, 16, W2 - 48), fill=FG)
parts.append(t)
parts.append(band(W2, '5  分件（沿 r4 概念现有尺寸；* = 提案件）'))
t = Image.new('RGB', (W2, 30 + 24 * max(len(P['stations'][s]) for s in S.STATIONS) + 40), BG); dd = ImageDraw.Draw(t)
for j, st in enumerate(S.STATIONS):
    x0 = 24 + j * W2 // 2; y = 8; dd.text((x0, y), '%s  SM_W02_%s_*   尺寸 m（x × y × z）· 三角 · 复用族 · 识别' % (CN[st], st.capitalize()), font=f(15), fill=FG); y += 28
    for p in P['stations'][st]:
        s_ = '%-20s %5.0f × %4.0f × %4.0f  %5d  %-15s %s' % (p['id'] + (' *' if p['proposal'] else ''), *p['sizeM'], p['triangles'], p['kit'] or '—', p['identity'])
        dd.text((x0, y), s_, font=fit(dd, s_, 14, W2 // 2 - 40), fill=ACC if p['proposal'] else DIM); y += 24
    dd.text((x0, y + 6), '合计 %d 三角' % sum(p['triangles'] for p in P['stations'][st]), font=f(14), fill=FG)
parts.append(t)
stack(parts).save(os.path.join(PV, 'W02-2-diagnostic.png'), optimize=True)
print('W02_BOARDS', sorted(n for n in os.listdir(PV) if n.startswith('W02-')), {v: ID['views'][v]['iou']['meadow_relay'] for v in VN}, flush=True)
