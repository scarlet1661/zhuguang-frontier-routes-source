# ART-UI-07-REFIT-VOYAGE (Claude): review sheet and clip from voyage_shots.js (720p player images; captions sit above each image, never
# on it), and the pixel check of the helm player images: every keyframe / reduced shot of a helm state must equal, channel by channel,
# the image rv_helm.py made from the Shipping original (the departed one equals the original itself).
# Usage: python compose_voyage.py <work dir> <ffmpeg exe> <Starship-Unreal-Lab dir>
import sys, os, json, subprocess, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, FFMPEG, LABDIR = sys.argv[1:4]
S = os.path.join(W, 'shots'); K = os.path.join(S, 'keyframes', '720')
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM = (6, 8, 10), (233, 239, 237), (255, 181, 71)
CAP = {'n01-orders-accepted': '已接单：一键装货', 'n02-work-loading': '装货：药品进 1 号货位', 'n03-work-ready': '已归位：启航 C',
       'n04-helm-departed': '出港：只有窗外（实拍原图）', 'n05-work-in-flight': '途中 F3：冷却正常 4.0 °C，无按钮', 'n06-helm-arrived': '到港：交付并卸货',
       'n07-work-unloading': '结算 +830 CR · 卸货中', 'n08-ledger-settled': '账本：最近结算，余额 2,983 CR',
       'f01-helm-fault': '独立样本：冷却泵异常', 'f02-work-fault': '作业台：离座检修', 'f03-helm-over8': '隔热 Mk.1：51 秒过 8 °C', 'f04-work-over8': '作业台：8.0 °C'}
names = sorted((n[:-4] for n in os.listdir(K)), key=lambda n: (n[0] != 'n', n))      # this run first, then the independent sample
assert set(names) == set(CAP), set(names) ^ set(CAP)
cols, sc = 4, .5; tw, th = int(1280 * sc), int(720 * sc); rows = (len(names) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 56)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '改装后的首趟医疗运输 · 远望 → 启明港（前两行）· 独立故障样本（第三行）· 无标注玩家图 720p', fill=T1, font=F(-30))
for i, n in enumerate(names):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 56)
    im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(20))
im.save(os.path.join(W, 'voyage-01-关键状态.png')); print(im.size)
# ---------- helm pixels ----------
H = json.load(open(os.path.join(W, 'helm.json'), encoding='utf-8'))
HELM = {'n04-helm-departed': 'departed', 'n06-helm-arrived': 'arrived', 'f01-helm-fault': 'fault', 'f03-helm-over8': 'over8'}
px = {}
for r in ('1080', '720'):
    for state, k in HELM.items():
        ref = np.asarray(Image.open(os.path.join(W, 'img', 'helm-%s-%s.png' % (k, r))).convert('RGB'), dtype=np.int16)
        for d in ('keyframes', 'reduced'):
            got = np.asarray(Image.open(os.path.join(S, d, r, state + '.png')).convert('RGB'), dtype=np.int16)
            assert got.shape == ref.shape, (state, r, got.shape)
            diff = np.abs(got - ref).max(axis=2); px['%s/%s/%s' % (d, r, state)] = {'maxChannelDiff': int(diff.max()), 'changedPixels': int((diff > 0).sum())}
    orig = H['originals'][r]['departed']; o = np.asarray(Image.open(os.path.join(LABDIR, *orig[0].split('/'))).convert('RGB'), dtype=np.int16)
    b = np.asarray(Image.open(os.path.join(W, 'img', 'helm-departed-%s.png' % r)).convert('RGB'), dtype=np.int16)
    px['departedEqualsShipping/%s' % r] = {'maxChannelDiff': int(np.abs(o - b).max()), 'original': orig[0], 'sha256': orig[1]}
ok = all(v['maxChannelDiff'] == 0 for v in px.values())
json.dump({'passed': ok, 'checks': px}, open(os.path.join(S, 'helm-pixel-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
assert ok, {k: v for k, v in px.items() if v['maxChannelDiff']}
print('HELM PIXELS identical', len(px))
# ---------- clip ----------
steps = json.load(open(os.path.join(S, 'clip', 'steps.json'), encoding='utf-8'))
cd = os.path.join(W, 'clipframes'); os.makedirs(cd, exist_ok=True); lst = []
for i, s in enumerate(steps):
    a = Image.open(os.path.join(S, 'clip', s['file'])).convert('RGB'); f = Image.new('RGB', (a.width, a.height + 56), BG); f.paste(a, (0, 56))
    ImageDraw.Draw(f).text((16, 14), s['label'], fill=AM, font=F(-24))
    p = os.path.join(cd, 'c%02d.png' % i); f.save(p); lst.append("file '%s'\nduration 2.0\n" % p.replace('\\', '/'))
lst.append("file '%s'\n" % os.path.join(cd, 'c%02d.png' % (len(steps) - 1)).replace('\\', '/'))
open(os.path.join(cd, 'list.txt'), 'w', encoding='utf-8').write(''.join(lst))
os.makedirs(os.path.join(W, 'clips'), exist_ok=True); mp4 = os.path.join(W, 'clips', '14-refit-voyage.mp4')
subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(cd, 'list.txt'), '-vf', 'fps=25,format=yuv420p', '-c:v', 'libx264',
                '-crf', '18', '-threads', '1', '-movflags', '+faststart', mp4], check=True)
print('CLIP', mp4, len(steps))
