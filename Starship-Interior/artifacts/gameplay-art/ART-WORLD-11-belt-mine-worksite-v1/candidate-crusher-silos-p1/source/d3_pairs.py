# MAIN635 (E631-05) berth same-camera CPU pair: before = P0 (candidate-crusher-silos-p0), after = P1 (front braces moved); adapted from the MAIN631
# d2_pairs.py. Writes the full pair, a 1x and a 3x crop of the silo region, and per-silo metrics of the moved brace (rows it spans, brightness of the
# brace against what it now covers).
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); cam = 'berth-wide'
b = Image.open(os.path.join(D, 'crusher_%s_before_720.png' % cam)).convert('RGB'); a = Image.open(os.path.join(D, 'crusher_%s_after_720.png' % cam)).convert('RGB')
lb = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722]; la = np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
M = {'camera': cam, 'pixelsChangedOver6': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'silos': {}}
G = np.asarray(Image.open(sys.argv[2]).convert('RGB'), float) @ [0.2126, 0.7152, 0.0722] if len(sys.argv) > 2 else None   # shipped 720p berth capture of the installed P0 (same camera): how lit the cone is where the brace now crosses
for nm, x0, x1 in (('+21 (left in frame)', 0, 180), ('-21 (right in frame, behind the gantry tower)', 180, 400)):
    w = np.zeros_like(m); w[:, x0:x1] = True; dk = w & (lb - la > 6); lt = w & (la - lb > 6); r = sorted(set(np.where(dk)[0].tolist()))
    M['silos'][nm] = {'newBracePixels': int(dk.sum()), 'rowsSpanned': len(r), 'rowRange': [r[0], r[-1]], 'braceLuminance': round(float(la[dk].mean()), 1), 'coveredSurfaceLuminance': round(float(lb[dk].mean()), 1),
                      'contrast': round(float((lb[dk].mean() - la[dk].mean()) / lb[dk].mean()), 3), 'oldBracePixelsGone': int(lt.sum())}
    if G is not None: M['silos'][nm]['shippedCaptureUnderTheNewBrace'] = {'meanLuminance': round(float(G[dk].mean()), 1), 'shareLitAbove15': round(float((G[dk] > 15).mean()), 2), 'note': 'P0 capture: where the old P0 brace stood the value is the old brace itself'}
s = Image.new('RGB', (1280 * 2 + 12, 760), (24, 27, 32)); d = ImageDraw.Draw(s); s.paste(b, (0, 40)); s.paste(a, (1292, 40))
d.text((10, 8), '泊位回望 720p · 前：P0（前侧斜撑贴着仓身外缘）', font=F, fill=(235, 235, 235)); d.text((1302, 8), '泊位回望 720p · 后：P1（前侧斜撑转到锥面前方斜跨） · CPU 设计光', font=F, fill=(235, 235, 235)); s.save(os.path.join(D, 'crusher_%s_pair_720.png' % cam), optimize=True)
x0, y0, x1, y1 = M['box']; pad = 24; box = (max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, 1280), min(y1 + pad, 720)); M['crops'] = {'box': list(box)}
for sc in (1, 3):
    cb, ca = b.crop(box), a.crop(box); w_, h_ = cb.width * sc, cb.height * sc; c = Image.new('RGB', (w_ * 2 + 12, h_), (24, 27, 32)); c.paste(cb.resize((w_, h_), Image.LANCZOS), (0, 0)); c.paste(ca.resize((w_, h_), Image.LANCZOS), (w_ + 12, 0)); c.save(os.path.join(D, 'crusher_%s_crop_%dx.png' % (cam, sc)))
json.dump(M, open(os.path.join(D, 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(json.dumps(M, ensure_ascii=False))
