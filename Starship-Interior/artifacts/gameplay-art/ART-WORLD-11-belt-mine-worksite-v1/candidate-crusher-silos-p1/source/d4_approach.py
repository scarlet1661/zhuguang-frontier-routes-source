# MAIN635 (E631-05) 734 m approach same-camera CPU pair, P0 before / P1 after: full pair and changed pixels (the conveyor truss must stay as it is).
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); cam = 'approach-near'
b = Image.open(os.path.join(D, 'crusher_%s_before_720.png' % cam)).convert('RGB'); a = Image.open(os.path.join(D, 'crusher_%s_after_720.png' % cam)).convert('RGB')
lb = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722]; la = np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
M = {'camera': cam, 'pixelsChangedOver6': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if m.any() else None, 'meanAbsLuminanceDifference': round(float(np.abs(la - lb).mean()), 4)}
s = Image.new('RGB', (1280 * 2 + 12, 760), (24, 27, 32)); d = ImageDraw.Draw(s); s.paste(b, (0, 40)); s.paste(a, (1292, 40))
d.text((10, 8), '734 m 进港 720p · 前：P0', font=F, fill=(235, 235, 235)); d.text((1302, 8), '734 m 进港 720p · 后：P1（只动两根前侧斜撑） · CPU 设计光', font=F, fill=(235, 235, 235)); s.save(os.path.join(D, 'crusher_%s_pair_720.png' % cam), optimize=True)
json.dump(M, open(os.path.join(D, 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(json.dumps(M))
