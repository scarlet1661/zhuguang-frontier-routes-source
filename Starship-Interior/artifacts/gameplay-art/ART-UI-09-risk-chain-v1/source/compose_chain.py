# ART-UI-09-RISK-CHAIN (Claude): frames, player images and review sheets of the chain. Proves the reuse pixel by pixel: the six flight
# screenshots equal the frozen frames they show, and the three ledger states equal risk-ledger staging-p0's frames. The three player
# images are one per moment (签约, 遇敌, 账本). Captions sit above each image, never on the player images themselves.
# Usage: python compose_chain.py <work dir> <游戏 root>
import sys, os, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); LEDGER = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-09-risk-ledger-v1', 'staging-p0')
S = os.path.join(W, 'shots'); K = os.path.join(S, 'keyframes', '720'); R = os.path.join(S, 'reduced', '720')
D = json.load(open(os.path.join(W, 'chain.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM = (6, 8, 10), (233, 239, 237), (255, 181, 71)
px = lambda p: np.asarray(Image.open(p).convert('RGB'))
names = [n[:-4] for n in sorted(os.listdir(K))]
assert len(names) == 11 and names[0] == 'c01-offer-precision' and names[-1] == 'c11-bill-history'
for n in names:
    assert px(os.path.join(K, n + '.png')).shape == (720, 1280, 3) and np.array_equal(px(os.path.join(K, n + '.png')), px(os.path.join(R, n + '.png'))), n
src = {f['id']: os.path.join(W, *f['file'].split('/')) for f in D['flight']}
for n, p in src.items():
    assert np.array_equal(px(os.path.join(K, n + '.png')), px(p)), 'the flight frame on the card is the frozen frame: ' + n
for n, l in (('c09-arrived', 'd0-arrived'), ('c10-delivered', 'd1-delivered'), ('c11-bill-history', 'd2-bill-history')):
    assert np.array_equal(px(os.path.join(K, n + '.png')), px(os.path.join(LEDGER, 'frames', l + '.png'))), 'the ledger in the chain is risk-ledger staging-p0: ' + n
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
for n in names:   # the page states are new screenshots; the flight frames are already in frames/ (copied by chain_prep.py)
    if n not in src: shutil.copyfile(os.path.join(K, n + '.png'), os.path.join(W, 'frames', n + '.png'))
PLAYER = {'c01-offer-precision': '1-启明港-签约精密仪器-720.png', 'c04-e1-spotted': '2-驾驶座-发现来船-720.png', 'c11-bill-history': '3-远望站-结算单与流水-720.png'}
for n, f in PLAYER.items():
    shutil.copyfile(os.path.join(W, 'frames', n + '.png'), os.path.join(W, 'player', f))
CAP = {'c01-offer-precision': '① 启明港：精密仪器转运 Ⅲ 高危，含津贴 560', 'c02-accepted': '① 接取委托：已接单，一键装货', 'c03-approach': '② 远望站进近航段（实拍）',
       'c04-e1-spotted': '② 发现来船：点「脱离」', 'c05-e2-escaping': '② 脱离中（可存档重开）', 'c06-e3-escaped': '② 已脱离', 'c07-e4-await-c': '② 按 C 恢复原航线',
       'c08-e5-resumed': '② 导航接管，正常航行', 'c09-arrived': '③ 到港未交付：账本还没有这一单', 'c10-delivered': '③ 交付并卸货：+2,090，一次', 'c11-bill-history': '③ 报酬 2,160 里含津贴 560；流水一行'}
cols, sc = 4, .4; tw, th = int(1280 * sc), int(720 * sc); rows = (len(names) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 52)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '签约风险 → 遇敌脱离 → 交货账本 · MAIN317 实机这一趟 · 720p 无标注画面', fill=T1, font=F(-28))
for i, n in enumerate(names):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 52)
    im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 28)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(18))
im.save(os.path.join(W, 'chain-01-一趟.png')); print('TRIP', im.size)
# the run's own frames above, the chain's states below
run = lambda f: os.path.join(LAB, *D['run'].split('/'), f)
PAIRS = [('签约', 'intercept-offer.png', 'c01-offer-precision'), ('发现来船', 'intercept-contact.png', 'c04-e1-spotted'), ('脱离中', 'intercept-escaping.png', 'c05-e2-escaping'),
         ('解除，待 C', 'intercept-clear.png', 'c07-e4-await-c'), ('交货后', 'intercept-delivered.png', 'c10-delivered')]
sc = .36; tw, th = int(1280 * sc), int(720 * sc)
im = Image.new('RGB', (130 + len(PAIRS) * (tw + 16), 96 + 2 * (th + 16)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 14), 'MAIN317 实机（上）与短链样板（下）：同一趟的五个时刻', fill=T1, font=F(-24))
dr.text((24, 60 + th // 2), '实机', fill=AM, font=F(-22)); dr.text((24, 76 + th + th // 2), '样板', fill=AM, font=F(-22))
for c, (cap, real, mine) in enumerate(PAIRS):
    x = 130 + c * (tw + 16); dr.text((x, 50), cap, fill=AM, font=F(18))
    im.paste(Image.open(run(real)).convert('RGB').resize((tw, th), Image.LANCZOS), (x, 76))
    im.paste(Image.open(os.path.join(K, mine + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, 92 + th))
im.save(os.path.join(W, 'chain-02-实拍对照.png')); print('RUN', im.size)
