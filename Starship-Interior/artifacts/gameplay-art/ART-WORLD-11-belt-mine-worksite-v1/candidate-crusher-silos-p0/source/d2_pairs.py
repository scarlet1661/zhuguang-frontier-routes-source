import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); M = {}
for cam, title in (('berth-wide', '泊位回望'), ('approach-near', '734 m 进港')):
    b = Image.open(os.path.join(D, 'crusher_%s_before_720.png' % cam)).convert('RGB'); a = Image.open(os.path.join(D, 'crusher_%s_after_720.png' % cam)).convert('RGB')
    lb = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722]; la = np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
    M[cam] = {'pixelsChangedOver6': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if m.any() else None}; print(cam, M[cam])
    s = Image.new('RGB', (1280 * 2 + 12, 760), (24, 27, 32)); d = ImageDraw.Draw(s); s.paste(b, (0, 40)); s.paste(a, (1292, 40))
    d.text((10, 8), '%s 720p · 前：现装破碎机（直仓身）' % title, font=F, fill=(235, 235, 235)); d.text((1302, 8), '%s 720p · 后：两侧缓冲仓卸料锥 + 短出口 + 斜撑落座 · CPU 设计光' % title, font=F, fill=(235, 235, 235)); s.save(os.path.join(D, 'crusher_%s_pair_720.png' % cam), optimize=True)
    if M[cam]['box']:
        x0, y0, x1, y1 = M[cam]['box']; pad = 20; box = (max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, 1280), min(y1 + pad, 720)); sc = 3 if cam == 'berth-wide' else 4
        cb, ca = b.crop(box), a.crop(box); w_, h_ = cb.width * sc, cb.height * sc; c = Image.new('RGB', (w_ * 2 + 12, h_), (24, 27, 32)); c.paste(cb.resize((w_, h_), Image.LANCZOS), (0, 0)); c.paste(ca.resize((w_, h_), Image.LANCZOS), (w_ + 12, 0)); c.save(os.path.join(D, 'crusher_%s_crop_%dx.png' % (cam, sc))); M[cam]['crop'] = {'box': list(box), 'scale': sc}
json.dump(M, open(os.path.join(D, 'frame-metrics.json'), 'w'), indent=1)
