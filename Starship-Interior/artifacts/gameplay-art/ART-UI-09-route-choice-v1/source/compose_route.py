# ART-UI-09-ROUTE-CHOICE (Claude): player views (720p and 1080p, unannotated, checked pixel-equal to the reduced-motion frames), the
# frames of every state, a state sheet, and the design comparison sheet MAIN317 asks for: the same screens with each cell marked
# 已实现 or 设计候选 and the whole sheet titled 方案. The marks live only on that sheet.
# Usage: python compose_route.py <work dir>
import sys, os, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]
S = os.path.join(W, 'shots'); D = json.load(open(os.path.join(W, 'routes.json'), encoding='utf-8'))
cells = json.load(open(os.path.join(S, 'route-cells.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM, TE = (6, 8, 10), (233, 239, 237), (255, 181, 71), (94, 211, 197)
px = lambda p: np.asarray(Image.open(p).convert('RGB'))
names = [n[:-4] for n in sorted(os.listdir(os.path.join(S, 'keyframes', '720')))]
assert len(names) == 5
for r, size in (('720', (720, 1280, 3)), ('1080', (1080, 1920, 3))):
    os.makedirs(os.path.join(W, 'frames', r), exist_ok=True)
    for n in names:
        k, d = os.path.join(S, 'keyframes', r, n + '.png'), os.path.join(S, 'reduced', r, n + '.png')
        assert px(k).shape == size and np.array_equal(px(k), px(d)), (r, n); shutil.copyfile(k, os.path.join(W, 'frames', r, n + '.png'))
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
for n, label in (('s01-precision-patrol', '精密仪器'), ('s04-relief-patrol', '边境补给')):
    for r in ('720', '1080'):
        shutil.copyfile(os.path.join(W, 'frames', r, n + '.png'), os.path.join(W, 'player', '启明港-%s-选航路-%s.png' % (label, r)))
CAP = {'s01-precision-patrol': '精密仪器：两条路都是 Ⅲ、2,090；只差耗时', 's02-precision-wild': '精密仪器：选穿越无人区', 's03-precision-accepted': '接取委托：航路随条款锁定',
       's04-relief-patrol': '边境补给（对照）：巡逻 Ⅰ 1,130', 's05-relief-wild': '边境补给：穿越 Ⅲ 1,550，快 10 秒'}
sc = .5; tw, th = int(1280 * sc), int(720 * sc); cols = 3; rows = 2
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 56)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '同一票货选航路 · 启明港 → 远望站 · 720p 玩家视图（方案，设计候选）', fill=T1, font=F(-28))
for i, n in enumerate(names):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 56)
    im.paste(Image.open(os.path.join(S, 'keyframes', '720', n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(20))
im.save(os.path.join(W, 'route-01-状态.png')); print('STATES', im.size)
# ---------- 方案: each cell marked ----------
LAB = {'time': '耗时', 'risk': '风险', 'net': '预计净收'}
im = Image.new('RGB', (24 + 2 * (1280 + 24), 150 + 720 + 260), BG); dr = ImageDraw.Draw(im)
dr.text((24, 16), '方案 · 同一票货两条航路（MAIN317：备选航路实施前只在设计比较图中出现，不是现装客户端的动作）', fill=T1, font=F(-26))
dr.rectangle((24, 64, 44, 84), outline=TE, width=3); dr.text((52, 60), '已实现：今天的航线、报价或量子段', fill=TE, font=F(20))
dr.rectangle((444, 64, 464, 84), outline=AM, width=3); dr.text((472, 60), '设计候选：未实现的航路或由现行公式推出的报价', fill=AM, font=F(20))
for c, (order, label) in enumerate((('precision', '精密仪器转运 8 U'), ('relief', '边境补给 12 U（对照）'))):
    x0, y0 = 24 + c * (1280 + 24), 140; dr.text((x0, 104), label, fill=AM, font=F(-22))
    shot = Image.open(os.path.join(S, 'keyframes', '720', ('s01-precision-patrol' if order == 'precision' else 's04-relief-patrol') + '.png')).convert('RGB'); im.paste(shot, (x0, y0))
    for i, rt in enumerate(D['routes']):
        for k, box in cells[order][i].items():
            col = TE if rt['status'][k] == 'implemented' else AM
            dr.rectangle((x0 + box[0] - 3, y0 + box[1] - 3, x0 + box[2] + 3, y0 + box[3] + 3), outline=col, width=2)
    y = y0 + 720 + 16
    for rt in D['routes']:
        Q = rt['quotes'][order]
        dr.text((x0, y), rt['name'], fill=T1, font=F(-20)); y += 30
        for k in ('time', 'risk', 'net'):
            col = TE if rt['status'][k] == 'implemented' else AM
            dr.text((x0 + 16, y), '%s：%s' % (LAB[k], rt['why'][k]), fill=col, font=F(18)); y += 26
        y += 8
im.save(os.path.join(W, 'route-02-方案.png')); print('SCHEME', im.size)
