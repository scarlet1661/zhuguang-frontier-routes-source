# ART-UI-09-RISK-LEDGER (Claude): the three 720p player images (copied from lg_shots.js keyframes and checked pixel-equal to the
# reduced-motion frames), the four 720p frames, and two review sheets: the chain from arrival to the reopened save, and the MAIN317
# Shipping frame beside the sample. Captions sit above each image, never on the player images themselves.
# Usage: python compose_ledger.py <work dir> <Starship-Unreal-Lab dir>
import sys, os, json, shutil, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, LABDIR = sys.argv[1:3]
S = os.path.join(W, 'shots'); K = os.path.join(S, 'keyframes', '720'); R = os.path.join(S, 'reduced', '720')
D = json.load(open(os.path.join(W, 'ledger.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM = (6, 8, 10), (233, 239, 237), (255, 181, 71)
px = lambda p: np.asarray(Image.open(p).convert('RGB'))
names = [n[:-4] for n in sorted(os.listdir(K))]
assert names == ['d0-arrived', 'd1-delivered', 'd2-bill-history', 'd3-reopened']
for n in names:
    assert px(os.path.join(K, n + '.png')).shape == (720, 1280, 3) and np.array_equal(px(os.path.join(K, n + '.png')), px(os.path.join(R, n + '.png'))), n
assert np.array_equal(px(os.path.join(K, 'd1-delivered.png')), px(os.path.join(K, 'd3-reopened.png'))), 'the reopened save looks exactly like the delivered one'
PLAYER = {'d0-arrived': '远望站-账本-到港未交付-720.png', 'd1-delivered': '远望站-账本-交付后-720.png', 'd2-bill-history': '远望站-账本-结算单与流水-720.png'}
for d in ('player', 'frames'):
    os.makedirs(os.path.join(W, d), exist_ok=True)
for n, f in PLAYER.items():
    shutil.copyfile(os.path.join(K, n + '.png'), os.path.join(W, 'player', f))
for n in names:
    shutil.copyfile(os.path.join(K, n + '.png'), os.path.join(W, 'frames', n + '.png'))
# ---------- the chain ----------
CAP = {'d0-arrived': '脱离后到港，未交付：本期没有委托收入，余额 6,060', 'd1-delivered': '交付并卸货：最近结算，余额 8,150',
       'd2-bill-history': '展开结算单与流水：津贴 560 在报酬里一次，BR-007 只一行', 'd3-reopened': '存档退出再进入：与交付后完全相同'}
sc = .5; tw, th = int(1280 * sc), int(720 * sc)
im = Image.new('RGB', (24 + 2 * (tw + 20), 80 + 2 * (th + 56)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '脱离后交货 · 远望站账本 · 720p 无标注玩家图；出处见 ledger-fields.md', fill=T1, font=F(-28))
for i, n in enumerate(names):
    x, y = 24 + (i % 2) * (tw + 20), 80 + (i // 2) * (th + 56)
    im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(20))
im.save(os.path.join(W, 'ledger-01-链路.png')); print('CHAIN', im.size)
# ---------- the Shipping frame beside the sample ----------
shot = os.path.join(LABDIR, *D['shot'].split('/'))
assert hashlib.sha256(open(shot, 'rb').read()).hexdigest() == D['shotSha256']
sc = .75; tw, th = int(1280 * sc), int(720 * sc)
COLS = [('MAIN317 实拍（交付后，现装）', shot), ('本样板：交付后', os.path.join(K, 'd1-delivered.png')), ('本样板：展开结算单与流水', os.path.join(K, 'd2-bill-history.png'))]
im = Image.new('RGB', (24 + 3 * (tw + 24), 120 + th + 24), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '实拍与样板对照：数字相同；样板去掉通知，结算单多一行「含风险津贴」', fill=T1, font=F(-26))
for c, (cap, p) in enumerate(COLS):
    x = 24 + c * (tw + 24); dr.text((x, 72), cap, fill=AM, font=F(22))
    im.paste(Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS), (x, 112))
im.save(os.path.join(W, 'ledger-02-实拍对照.png')); print('SHIPPING', im.size)
