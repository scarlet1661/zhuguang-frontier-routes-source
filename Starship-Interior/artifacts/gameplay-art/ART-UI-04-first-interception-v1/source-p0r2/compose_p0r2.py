# ART-UI-04-FIRST-INTERCEPTION p0r2 (Claude): proves the sample shows the frames themselves, checks one prompt per frame from the pixels
# (no notice left in the top band of e1-e4, one notice in e5), copies the player images (e1 seated, e4 chase; 720p and 1080p) and draws
# the review sheets: the r5 Shipping frame above, p0r2 below, the rectangles taken out outlined on the sheet only.
# Usage: python compose_p0r2.py <work dir> <游戏 root>
import sys, os, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
P = json.load(open(os.path.join(W, 'p0r2.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM = (6, 8, 10), (233, 239, 237), (255, 181, 71)
px = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
ORDER = ['e1-contact', 'e2-escaping', 'e2b-reopened', 'e4-clear', 'e5-resumed']
def panels(a, y0, y1, x0, x1, thr=10, minrun=40):
    r = a[y0:y1, x0:x1].max(axis=2) > thr
    rows = [y0 + i for i, v in enumerate(r.sum(axis=1)) if v >= minrun]; cols = [x0 + i for i, v in enumerate(r.sum(axis=0)) if v >= 8]
    return [min(cols), min(rows), max(cols) + 1, max(rows) + 1] if rows and cols else None
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
CAP = {'e1-contact': '发现来船（未改）', 'e2-escaping': '脱离中：去掉残留距离', 'e2b-reopened': '读档后：去掉通知与限速，框回原位', 'e4-clear': '已脱离：去掉读档通知', 'e5-resumed': '按 C 导航接管（上：29-03 底图）'}
for t, T in P['tiers'].items():
    k = int(t) / 720; S = lambda v: int(round(v * k))
    for i in ORDER:
        f = px(os.path.join(W, *T['frames'][i]['file'].split('/'))); shot = px(os.path.join(W, 'shots', t, i + '.png'))
        assert np.array_equal(f, shot), 'the card is the frame: %s %s' % (t, i)
        if i == 'e5-resumed':                     # 29-03 everywhere but the notice, which is 29-02's own pixels
            nb = T['flight']['notice']; f3 = px(os.path.join(LAB, *(T['flight']['program'] + '/flight-29-03-off.png').split('/'))); f2 = px(os.path.join(LAB, *(T['flight']['program'] + '/flight-29-02-off.png').split('/')))
            m = np.ones(f.shape[:2], bool); m[nb[1]:nb[3], nb[0]:nb[2]] = False
            assert np.array_equal(f[m], f3[m]) and np.array_equal(f[nb[1]:nb[3], nb[0]:nb[2]], f2[nb[1]:nb[3], nb[0]:nb[2]]), t
        else: top = panels(f, S(10), S(110), S(430), S(860)); assert top is None, 'no notice left: %s %s %s' % (t, i, top)
    assert not (px(os.path.join(W, *T['frames']['e2-escaping']['file'].split('/')))[T['label'][1]:T['label'][3], T['label'][0]:T['label'][2]].max(axis=2) > 60).any(), 'no ghost range'
    shutil.copyfile(os.path.join(W, *T['frames']['e1-contact']['file'].split('/')), os.path.join(W, 'player', '驾驶座-发现来船-%s.png' % t))
    shutil.copyfile(os.path.join(W, *T['frames']['e4-clear']['file'].split('/')), os.path.join(W, 'player', '追尾-已脱离按C-%s.png' % t))
    # the sheet: r5 above, p0r2 below
    sc = 384 / (1280 * k); tw, th = 384, 216
    im = Image.new('RGB', (130 + len(ORDER) * (tw + 14), 104 + 2 * (th + 16)), BG); dr = ImageDraw.Draw(im)
    dr.text((24, 14), '首次拦截 p0r2 · %sp · 上：MAIN317 r5 实机　下：p0r2（框出的是去掉的部分，只在本拼板上画）' % t, fill=T1, font=F(-22))
    dr.text((24, 74 + th // 2), '实机', fill=AM, font=F(-22)); dr.text((24, 90 + th + th // 2), 'p0r2', fill=AM, font=F(-22))
    src = {'e1-contact': 'contact', 'e2-escaping': 'escaping', 'e2b-reopened': 'reopened', 'e4-clear': 'clear'}
    for c, i in enumerate(ORDER):
        x = 130 + c * (tw + 14); dr.text((x, 52), CAP[i], fill=AM, font=F(16))
        real = os.path.join(LAB, *T['bases'][src[i]]['file'].split('/')) if i in src else os.path.join(LAB, *(T['flight']['program'] + '/flight-29-03-off.png').split('/'))
        im.paste(Image.open(real).convert('RGB').resize((tw, th), Image.LANCZOS), (x, 80))
        mine = Image.open(os.path.join(W, *T['frames'][i]['file'].split('/'))).convert('RGB').resize((tw, th), Image.LANCZOS); md = ImageDraw.Draw(mine)
        for p in T['patches']:
            if p['frame'] == i: md.rectangle([round(v * sc) for v in p['rect']], outline=AM, width=2)
        if i == 'e5-resumed': md.rectangle([round(v * sc) for v in T['flight']['notice']], outline=(94, 211, 197), width=2)
        im.paste(mine, (x, 96 + th))
    im.save(os.path.join(W, 'p0r2-对照-%sp.png' % t)); print('SHEET', t, im.size)
print('COMPOSE_P0R2 ok')
