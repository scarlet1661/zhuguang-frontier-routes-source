# before | after sheets of the tensioner sample renders (native pixels, header strip outside the frames) + 2x crops around the sample case,
# and pixel-difference stats outside the sample region (the rest of the frame must be unchanged up to render noise).
# Usage: python s10_sheets.py <render dir> <out views dir> <out stats json>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R, O, J = sys.argv[1:4]; os.makedirs(O, exist_ok=True); F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
NAME = {'F12': '通道原机位 F12', 'oblique': '正常步行距离斜视（眼高 1.66 m，距扣 1.56 m）'}
CROP = {('F12', 720): (900, 330, 1110, 600), ('F12', 1080): (1350, 495, 1665, 900), ('oblique', 720): (560, 260, 720, 480), ('oblique', 1080): (840, 390, 1080, 720)}
stats = {}
for cam in ('F12', 'oblique'):
    for h in (720, 1080):
        a = Image.open(os.path.join(R, '%s_before_%d.png' % (cam, h))).convert('RGB'); b = Image.open(os.path.join(R, '%s_after_%d.png' % (cam, h))).convert('RGB'); W, H = a.size
        S = Image.new('RGB', (W * 2 + 16, H + 44), (24, 24, 24)); S.paste(a, (0, 44)); S.paste(b, (W + 16, 44)); d = ImageDraw.Draw(S)
        d.text((12, 9), '现装 · CPU 重建（MAIN384 绑带）· %s · %dp' % (NAME[cam], h), font=F, fill=(230, 230, 230))
        d.text((W + 28, 9), '样件 · 模型预览（CPU，同机位同光照同曝光）· 收紧扣私有样件', font=F, fill=(255, 200, 90)); S.save(os.path.join(O, '%s_before-after_%d.png' % (cam, h)))
        x0, y0, x1, y1 = CROP[(cam, h)]; ca, cb = a.crop((x0, y0, x1, y1)), b.crop((x0, y0, x1, y1)); w, hh = (x1 - x0) * 2, (y1 - y0) * 2
        C = Image.new('RGB', (w * 2 + 12, hh + 34), (24, 24, 24)); C.paste(ca.resize((w, hh), Image.NEAREST), (0, 34)); C.paste(cb.resize((w, hh), Image.NEAREST), (w + 12, 34))
        ImageDraw.Draw(C).text((8, 6), '%s %dp 局部 2×（%d,%d–%d,%d）左现装 / 右样件 · CPU' % ({'F12': 'F12', 'oblique': '斜视'}[cam], h, x0, y0, x1, y1), font=FS, fill=(230, 230, 230))
        C.save(os.path.join(O, '%s_crop2x_%d.png' % (cam, h)))
        A, Bq = np.asarray(a, float), np.asarray(b, float); dd = np.abs(A - Bq).max(2); m = np.zeros(dd.shape, bool); m[y0:y1, x0:x1] = True
        ys, xs = np.nonzero(dd > 12)
        stats['%s_%d' % (cam, h)] = dict(changedPxOver12=int((dd > 12).sum()), changedInsideCrop=int(((dd > 12) & m).sum()), changedOutsideCrop=int(((dd > 12) & ~m).sum()),
                                         meanAbsDiffOutsideCrop=round(float(dd[~m].mean()), 3), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)
json.dump(stats, open(J, 'w'), indent=1); print(json.dumps(stats, indent=1))
