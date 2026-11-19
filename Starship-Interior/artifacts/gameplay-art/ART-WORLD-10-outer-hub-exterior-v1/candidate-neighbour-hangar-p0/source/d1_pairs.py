# 北辰 neighbour hangar: pair sheets at 720p original size, captions outside the images. arrival / overview also show the installed game capture of the same
# camera (Outer564, 720p, after = installed) as the source of the camera; CPU frames are labelled as CPU.   Usage: python d1_pairs.py <render dir> <out dir>
import os, sys, json, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
RND, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Outer564\terminal\shipping\720'
M = {}
for vid, title, game in (('arrival', '正常进港（游戏机位 Outer564 arrival，260 m 外）', 'arrival-after.png'), ('berth-back', '泊位回望（游戏泊位眼点 (−32, 18, 4.5) m，朝向改为回看西侧）', None), ('overview', '全景（游戏机位 Outer564 overview）', 'overview-after.png')):
    b, a = Image.open(os.path.join(RND, 'NH_%s_before.png' % vid)).convert('RGB'), Image.open(os.path.join(RND, 'NH_%s_after.png' % vid)).convert('RGB')
    lb, la = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722], np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
    M[vid] = {'pixelsChanged': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if m.any() else None}
    panels = ([('游戏实拍（现装，Outer564 720p，%s…）—— 只作机位出处' % sha(os.path.join(CAP, game))[:12], Image.open(os.path.join(CAP, game)).convert('RGB'))] if game else []) + [('CPU 前：现装站体灰盒', b), ('CPU 后：+ 邻库灰盒（合成预览，非实拍）', a)]
    W = 1280 * len(panels) + 24 * (len(panels) - 1); sh = Image.new('RGB', (W, 720 + 92), (18, 24, 28)); d = ImageDraw.Draw(sh)
    d.text((10, 8), title + ' · 720p 原大 · 同机位同光照（WORLD-04 预览太阳）', font=F(22), fill=(240, 240, 240))
    for i, (cap, im) in enumerate(panels): x = i * (1280 + 24); sh.paste(im, (x, 86)); d.text((x + 6, 50), cap, font=F(18), fill=(255, 200, 120) if 'CPU 后' in cap else (220, 220, 220))
    sh.save(os.path.join(OUT, 'pair_%s_720.png' % vid))
json.dump(M, open(os.path.join(OUT, 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(M)
