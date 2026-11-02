# ART-UI-07-POST-DELIVERY E313-01 (Claude): review sheet and clip from business_shots.js (720p player images), and the old / new
# comparison asked by MAIN314 (staging-p0 original, this increment, the MAIN314 Shipping frame) as a separate annotated sheet. The
# captions sit above each image, never on the player images themselves.
# Usage: python compose_business.py <work dir> <ffmpeg exe> <staging-p0 dir> <Starship-Unreal-Lab dir> <Flight314 review.json>
import sys, os, json, subprocess
from PIL import Image, ImageDraw, ImageFont
W, FFMPEG, P0, LABDIR, REVIEW = sys.argv[1:6]
S = os.path.join(W, 'shots'); K = os.path.join(S, 'keyframes', '720')
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, T2, AM = (6, 8, 10), (233, 239, 237), (167, 182, 184), (255, 181, 71)
CAP = {'k01-ledger-settled': '结算到账：账本「最近结算」，泵芯和货损在这里', 'k02-orders-settled': '委托：已结算净收入 625', 'k03-orders-refreshed': '查看新订单：余额不变',
       'k04-orders-bulk-short': '工程物资：余舱还缺 4 U', 'k05-refit-hold-from-order': '扩容报价：确认 / 取消 / 返回委托', 'k06-orders-bulk-after-hold': '扩容后返回委托：能接了',
       'k07-refit-browse': '升级：选中隔热，看它的差异和价格', 'k08-refit-insulation-quote': '隔热报价：确认安装 / 取消报价', 'k09-refit-insulation-installed': '装好：1 / 2，下一档 1,400',
       'k10-refit-save-failed': '写盘失败：改装未保存，重试安装', 'k11-refit-reliability-quote': '可靠性报价：常规故障率 40% → 25%', 'k12-ledger-after-refit': '账本：改装投入 −700',
       'k13-orders-cold-bulk': '整批冷链：可接，余额不变', 'k14-refit-while-unloading': '卸货中：按钮不可按，旁边写原因'}
names = [n[:-4] for n in sorted(os.listdir(K))]
cols, sc = 4, .5; tw, th = int(1280 * sc), int(720 * sc); rows = (len(names) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 56)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '交货后的经营选择 E313-01 · 远望站 · 无标注玩家图（720p）；说明与出处见 README 和 business-fields.md', fill=T1, font=F(-30))
for i, n in enumerate(names):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 56)
    im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(20))
im.save(os.path.join(W, 'post-01-两种选择.png')); print(im.size)
steps = json.load(open(os.path.join(S, 'clip', 'steps.json'), encoding='utf-8'))
cd = os.path.join(W, 'clipframes'); os.makedirs(cd, exist_ok=True); lst = []
for i, s in enumerate(steps):
    a = Image.open(os.path.join(S, 'clip', s['file'])).convert('RGB'); f = Image.new('RGB', (a.width, a.height + 56), BG); f.paste(a, (0, 56))
    ImageDraw.Draw(f).text((16, 14), s['label'], fill=AM, font=F(-24))
    p = os.path.join(cd, 'c%02d.png' % i); f.save(p); lst.append("file '%s'\nduration 2.0\n" % p.replace('\\', '/'))
lst.append("file '%s'\n" % os.path.join(cd, 'c%02d.png' % (len(steps) - 1)).replace('\\', '/'))
open(os.path.join(cd, 'list.txt'), 'w', encoding='utf-8').write(''.join(lst))
os.makedirs(os.path.join(W, 'clips'), exist_ok=True); mp4 = os.path.join(W, 'clips', '13-post-delivery.mp4')
subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(cd, 'list.txt'), '-vf', 'fps=25,format=yuv420p', '-c:v', 'libx264',
                '-crf', '18', '-threads', '1', '-movflags', '+faststart', mp4], check=True)
print('CLIP', mp4, len(steps))
# ---------- old / new / Shipping (separate annotated sheet; not a player image) ----------
review = json.load(open(REVIEW, encoding='utf-8'))
real = lambda r, ev: os.path.join(LABDIR, *review['views'][r]['directory'].split('\\'), review['views'][r]['frames'][ev]['file'])
ROWS = [('隔热报价', 'k08-refit-insulation-armed', 'k08-refit-insulation-quote', ('720', 'quote')),
        ('可靠性报价', 'k11-refit-reliability-armed', 'k11-refit-reliability-quote', ('1080', 'quote')),
        ('写盘失败', 'k10-refit-save-failed', 'k10-refit-save-failed', ('720', 'failed')),
        ('装好', 'k09-refit-insulation-installed', 'k09-refit-insulation-installed', ('720', 'installed')),
        ('结算后账本', 'k01-ledger-settled', 'k01-ledger-settled', ('720', 'ledger'))]
HEAD = ['原稿 staging-p0（2d77b58e）', '本增量 E313-01（无标注玩家图）', 'MAIN314 实拍（Flight314）']
im = Image.new('RGB', (24 + 3 * (tw + 20) + 150, 70 + len(ROWS) * (th + 20)), BG); dr = ImageDraw.Draw(im)
for c, h in enumerate(HEAD):
    dr.text((174 + c * (tw + 20), 24), h, fill=T1, font=F(-24))
for i, (label, old, new, (r, ev)) in enumerate(ROWS):
    y = 70 + i * (th + 20); dr.text((24, y + th // 2 - 14), label, fill=AM, font=F(-24))
    for c, src in enumerate((os.path.join(P0, 'keyframes', '720', old + '.png'), os.path.join(K, new + '.png'), real(r, ev))):
        im.paste(Image.open(src).convert('RGB').resize((tw, th), Image.LANCZOS), (174 + c * (tw + 20), y))
    if r == '1080':
        dr.text((174 + 2 * (tw + 20) + 8, y + th - 30), '1080p 档改的是可靠性', fill=AM, font=F(18))
im.save(os.path.join(W, 'post-02-新旧对照.png')); print('COMPARE', im.size)
