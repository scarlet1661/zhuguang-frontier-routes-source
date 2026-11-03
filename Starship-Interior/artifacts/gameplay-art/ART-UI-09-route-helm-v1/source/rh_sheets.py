# ART-UI-09-ROUTE-HELM (Claude): sheets around the player views (the views themselves stay unannotated):
#   helm-01-四刻.png  the four moments at 720p, captioned;
#   helm-02-仪表.png  the helm card of the four moments at 1080p, side by side with today's real card (28-02);
#   helm-03-方案.png  the 方案 sheet MAIN317 asks for: each changed element boxed, teal = implemented, amber = design candidate.
# Usage: python rh_sheets.py <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
G = json.load(open(os.path.join(W, 'geometry.json'), encoding='utf-8')); S = json.load(open(os.path.join(W, 'scene.json'), encoding='utf-8'))
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, T2, AM, TE = (6, 8, 10), (233, 239, 237), (167, 182, 184), (255, 181, 71), (94, 211, 197)
M = G['moments']
CAP = {'m1': '巡逻航段 · 46 秒：航道灯通向前方的琥珀灯环', 'm2': '进入无人区 · 44 秒：灯环掠过，前方无灯', 'm3': '无人区中 · 35 秒：窗外没有航道灯',
       'm4': '离开无人区 · 26 秒：灯环掠过，航道灯恢复'}
pl = lambda m, r: Image.open(os.path.join(W, 'player', '%s-%s.png' % (m['id'], r))).convert('RGB')
# ---------- 01 ----------
sc = .75; tw, th = int(1280 * sc), int(720 * sc)
im = Image.new('RGB', (24 + 2 * (tw + 20), 80 + 2 * (th + 52)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 20), '选路后的驾驶投影 · 启明港 → 远望站 · 穿越无人区（方案，设计候选）· 720p 玩家视图', fill=T1, font=F(-26))
for i, m in enumerate(M):
    x, y = 24 + (i % 2) * (tw + 20), 80 + (i // 2) * (th + 52)
    dr.text((x, y), CAP[m['id']], fill=AM if m['zone'] == 'wild' else TE, font=F(20)); im.paste(pl(m, '720').resize((tw, th), Image.LANCZOS), (x, y + 30))
im.save(os.path.join(W, 'helm-01-四刻.png')); print('SHEET01', im.size)
# ---------- 02 ----------
g = G['sizes']['1080']; box = (405, 885, 960, 1045); cw, ch = box[2] - box[0], box[3] - box[1]
real = Image.open(os.path.join(LAB, *g['run'].split('/'), 'flight-28-02-on.png')).convert('RGB').crop(box)
im = Image.new('RGB', (24 + 5 * (cw + 16), 70 + ch + 40), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '航行台读数 · 1080p 原尺寸（左一为今天实机 44 秒原图）', fill=T1, font=F(-24))
for i, (lab, cimg, col) in enumerate([('今天实机 · 全程', real, T2)] + [(m['name'], pl(m, '1080').crop(box), AM if m['zone'] == 'wild' else TE) for m in M]):
    x = 24 + i * (cw + 16); dr.text((x, 62), lab, fill=col, font=F(20)); im.paste(cimg, (x, 96))
im.save(os.path.join(W, 'helm-02-仪表.png')); print('SHEET02', im.size)
# ---------- 03 方案 ----------
g = G['sizes']['720']; s = g['scale']
def lights_box(m):
    P = np.asarray(pl(m, '720')).astype(int); B = np.asarray(Image.open(os.path.join(LAB, *g['run'].split('/'), m['base'] + '.png')).convert('RGB')).astype(int)
    lit = np.abs(P - B).max(axis=2) > 6; lit[g['window']['skyBottom']:] = False
    if not lit.any(): return None
    ys, xs = np.nonzero(lit); return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
TOP = 180
im = Image.new('RGB', (24 + 2 * (1280 + 24), TOP + 2 * (720 + 210)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 16), '方案 · 选路后的驾驶投影（MAIN317：备选航路实施前只在设计比较图中出现；航段边界属契约第 2 步，尚未实现）', fill=T1, font=F(-24))
dr.rectangle((24, 62, 44, 82), outline=TE, width=3); dr.text((52, 58), '已实现：MAIN314 实拍原图（窗外、支柱、HUD、仪表卡其余部分）与读数 46 / 44 秒', fill=TE, font=F(20))
dr.rectangle((24, 96, 44, 116), outline=AM, width=3); dr.text((52, 92), '设计候选：窗外航道灯与区界灯、航段标签、分段进度条、读数 35 / 26 秒（同一航班实拍字形拼成）', fill=AM, font=F(20))
NOTE = {'m1': ['窗外 青色航道灯（两侧导轨）通向 700 m 外的琥珀灯环；环后无灯', '标签 巡逻航段 · 进度条无人区一段为暗琥珀（尚未到达）', '读数 46 秒 实拍原样'],
        'm2': ['窗外 琥珀灯环在 70 m 处掠过（24 盏，半径 34 m）；环内无灯', '标签 无人区（琥珀）· 填充恰到无人区起点', '读数 44 秒 实拍原样'],
        'm3': ['窗外 实拍原样：无航道灯', '标签 无人区 · 填充在琥珀段中部', '读数 35 秒：左位「3」取同航班 29-01 右位字形平移一格，右位「5」取 29-06'],
        'm4': ['窗外 出口灯环在 70 m 处掠过；环内航道灯恢复，向前汇聚', '标签 巡逻航段 · 琥珀段已填满', '读数 26 秒：「2」取 29-03 左位，「6」取 28-01 右位']}
for i, m in enumerate(M):
    x0, y0 = 24 + (i % 2) * (1280 + 24), TOP + (i // 2) * (720 + 210)
    dr.text((x0, y0 - 30), m['name'], fill=AM if m['zone'] == 'wild' else TE, font=F(-22)); im.paste(pl(m, '720'), (x0, y0))
    lb = lights_box(m)
    if lb: dr.rectangle((x0 + lb[0] - 3, y0 + lb[1] - 3, x0 + lb[2] + 3, y0 + lb[3] + 3), outline=AM, width=2)
    L, B, Dg = g['label'], g['bar'], g['digits']
    dr.rectangle((x0 + L['erase'][0] - 2, y0 + L['erase'][1] - 2, x0 + L['erase'][2] + 2, y0 + L['erase'][3] + 2), outline=AM, width=2)
    dr.rectangle((x0 + int(B['left']) - 4, y0 + B['rows'][0] - 4, x0 + int(B['right']) + 5, y0 + B['rows'][1] + 3), outline=AM, width=2)
    dr.rectangle((x0 + Dg['erase'][0] - 2, y0 + Dg['erase'][1] - 2, x0 + Dg['erase'][2] + 2, y0 + Dg['erase'][3] + 2), outline=TE if m['readout'] == 'real' else AM, width=2)
    for j, line in enumerate(NOTE[m['id']]):
        dr.text((x0, y0 + 730 + 28 * j), line, fill=(TE if '实拍原样' in line else AM), font=F(19))
im.save(os.path.join(W, 'helm-03-方案.png')); print('SHEET03', im.size)
