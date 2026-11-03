# ART-UI-09-ROUTE-RISK (Claude): the three 720p player images (copied from rr_shots.js keyframes and checked pixel-equal to the
# reduced-motion frames), the seven 720p frames of the sample, and two review sheets: the two comparisons side by side, and every
# state. Captions sit above each image, never on the player images themselves.
# Usage: python compose_risk.py <work dir>
import sys, os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]
S = os.path.join(W, 'shots'); K = os.path.join(S, 'keyframes', '720'); R = os.path.join(S, 'reduced', '720')
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, T2, AM = (6, 8, 10), (233, 239, 237), (167, 182, 184), (255, 181, 71)
px = lambda p: np.asarray(Image.open(p).convert('RGB'))
names = [n[:-4] for n in sorted(os.listdir(K))]
assert len(names) == 7
for n in names:
    assert px(os.path.join(K, n + '.png')).shape == (720, 1280, 3) and np.array_equal(px(os.path.join(K, n + '.png')), px(os.path.join(R, n + '.png'))), n
PLAYER = {'r01-patrol-relief': '远望站-边境补给-去启明港-720.png', 'r02-wild-relief': '远望站-边境补给-去石脊矿港-720.png', 'r03-patrol-medical': '远望站-医疗专送-去启明港-720.png'}
for d in ('player', 'frames'):
    os.makedirs(os.path.join(W, d), exist_ok=True)
for n, f in PLAYER.items():
    shutil.copyfile(os.path.join(K, n + '.png'), os.path.join(W, 'player', f))
for n in names:
    shutil.copyfile(os.path.join(K, n + '.png'), os.path.join(W, 'frames', n + '.png'))
# ---------- the two comparisons ----------
sc = .75; tw, th = int(1280 * sc), int(720 * sc)
ROWS = [('同一批货（边境补给 12 U），两个目的地各自的实际航线', [('远望站 → 启明港：沿线有巡逻', 'r01-patrol-relief'), ('远望站 → 石脊矿港：航线经过无人区', 'r02-wild-relief')]),
        ('同一航线（远望站 → 启明港），两种货', [('边境补给：申报货值 720 CR', 'r01-patrol-relief'), ('医疗专送：申报货值 2,600 CR', 'r03-patrol-medical')])]
im = Image.new('RGB', (24 + 2 * (tw + 24), 76 + len(ROWS) * (th + 92)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '接单前选择风险 · 远望站委托页 · 720p 无标注玩家图；数字出处见 risk-fields.md', fill=T1, font=F(-28))
for i, (title, cells) in enumerate(ROWS):
    y = 76 + i * (th + 92); dr.text((24, y + 4), title, fill=T1, font=F(-24))
    for c, (cap, n) in enumerate(cells):
        x = 24 + c * (tw + 24); dr.text((x, y + 40), cap, fill=AM, font=F(20))
        im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 72))
im.save(os.path.join(W, 'risk-01-对比.png')); print('COMPARE', im.size)
# ---------- every state ----------
CAP = {'r01-patrol-relief': '航线远望站 → 启明港，选中边境补给：Ⅰ 常规', 'r02-wild-relief': 'F1 改航线到石脊矿港：委托页重新报价',
       'r03-patrol-medical': '同一航线选医疗专送：Ⅱ 警戒，含津贴 135', 'r04-wild-relief-accepted': '接单：条款锁定',
       'r05-greenhouse-own-route': '温室循环泵补给自带航线到麦穗站', 'r06-bulk-short': '工程物资：余舱还缺 4 U', 'r07-other-port-order': '其他港口的委托：展开后说明去哪接'}
cols, sc = 4, .5; tw, th = int(1280 * sc), int(720 * sc); rows = (len(names) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 56)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '接单前选择风险 · 样板全部状态（720p）', fill=T1, font=F(-30))
for i, n in enumerate(names):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 56)
    im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(20))
im.save(os.path.join(W, 'risk-02-状态.png')); print('STATES', im.size)
